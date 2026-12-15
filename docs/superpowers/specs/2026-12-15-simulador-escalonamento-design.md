# Simulador de escalonamento de tempo real: design

Itens marcados com **[proposta]** foram decididos por Claude e podem ser mudados na revisão. Os demais vieram do usuário.

## Intenção

Programa em Python, com interface gráfica, que responde: **este conjunto de tarefas é escalonável por este algoritmo?** O usuário cadastra tarefas periódicas, vê o escalonamento acontecer e recebe o veredito. Vem com EDF e deve aceitar outros algoritmos sem mudanças no simulador ou na interface.

Contexto presumido: trabalho da disciplina de Sistemas em Tempo Real. **[proposta, não confirmado]**

## Objetivos

- Cadastrar tarefas periódicas de forma simples. O simulador gera os jobs.
- Mostrar o escalonamento em execução, não só o resultado final.
- Dar um veredito correto e dizer qual job perdeu o deadline e quando.
- Adicionar um algoritmo criando um único arquivo.

## Fora do escopo

- Jobs avulsos (aperiódicos ou esporádicos).
- **[proposta]** Mais de um processador, recursos compartilhados, custo de troca de contexto, salvar e abrir cenários, comparar algoritmos lado a lado, outros algoritmos além do EDF.

## O que seria um fracasso

- Dizer "escalonável" sem ter simulado o suficiente para garantir isso.
- Precisar editar o simulador ou a interface para incluir um algoritmo.

## Restrições

- Python 3.10 ou mais novo e PyQt5. Nenhuma outra dependência. **[proposta]**
- Textos da interface e nomes do domínio no código em português. **[proposta]**

## Abordagens

| Opção | Prós e contras |
|---|---|
| **A. Desktop com PyQt5 (escolhida)** | Já instalado, tabelas prontas e animação fluida. Outro computador precisa instalar o PyQt5. |
| B. Desktop com Tkinter | Quase sem instalação. Visual datado, animação e tabelas mais trabalhosas. |
| C. Navegador com servidor Python | Visual livre. Parte em JavaScript e duas peças em sincronia. |

O usuário escolheu a A, que era a recomendada: a animação é o centro do projeto e tudo continua em Python.

## Modelo de tarefas

| Campo | Regra |
|---|---|
| Nome | Não vazio e único. Sugerido automaticamente (T1, T2...) **[proposta]** |
| Execução (C) | Inteiro, pelo menos 1 |
| Período (T) | Inteiro, pelo menos 1 |
| Deadline relativo (D) | Inteiro, de 1 até T. Padrão: T |
| Primeira chegada (O) | Inteiro, pelo menos 0. Padrão: 0 |

- D maior que T é recusado no cadastro. **[proposta]** Assim, sem perda de deadline, cada tarefa tem no máximo um job pendente.
- C maior que D é aceito: a simulação mostra a perda. **[proposta]**
- O job n (a partir de 1) chega em `O + (n-1)*T` e tem deadline absoluto `chegada + D`.

## Regras da simulação

O tempo é inteiro, com um processador. Em cada instante `t`, nesta ordem:

1. Se algum job pendente tem deadline absoluto menor ou igual a `t`, a simulação **para**: não escalonável. Havendo mais de um, informa todos. Terminar exatamente no deadline é cumprir.
2. Verifica a condição de término (abaixo).
3. Libera os jobs que chegam em `t`.
4. Se há jobs prontos, pergunta ao algoritmo qual executa. Sem prontos, a CPU fica ociosa.
5. Executa o escolhido por uma unidade, de `t` a `t+1`.

A preempção acontece porque a escolha é refeita a cada unidade.

### Quando o veredito é "escalonável"

Sejam `H` o MMC dos períodos e `Omax` a maior primeira chegada.

Nos instantes `Omax + k*H` (k = 0, 1, 2...), antes de liberar jobs, guarda-se o estado: a execução restante do job pendente de cada tarefa e qual tarefa estava em execução com job ainda pendente. Se o estado já apareceu em um desses instantes, tudo se repete a partir dali e nenhum deadline será perdido: **escalonável**.

- Com todas as primeiras chegadas em 0, isso termina em `H`.
- Com chegadas diferentes, costuma terminar em `Omax + H` ou `Omax + 2H`. Como os estados são finitos, sempre termina.
- O fim previsto mostrado na tela é `Omax + H`, estendido em `H` se o estado ainda não se repetiu.

O veredito vem sempre da simulação. A utilização, soma de C/T, é só informativa, com aviso acima de 100%.

### Resultados possíveis

- **Escalonável** pelo algoritmo, com o intervalo simulado.
- **Não escalonável**, com tarefa, número do job, instante e execução que faltava.
- **Sem veredito:** a simulação está pausada ou interrompida, ou o algoritmo falhou.

## Algoritmos

Cada algoritmo é um arquivo em `algoritmos/`, com uma classe que herda de `Algoritmo`:

```python
class EDF(Algoritmo):
    nome = "EDF"

    def escolher(self, prontos, tempo, em_execucao):
        return min(prontos, key=lambda job: (job.deadline_absoluto, job is not em_execucao))
```

- `prontos`: lista não vazia, na ordem de cadastro das tarefas.
- `tempo`: instante atual.
- `em_execucao`: job que executou na unidade anterior e não terminou, ou `None`.
- Retorna um job de `prontos`, ou `None` para deixar a CPU ociosa. **[proposta]**
- O job expõe, só para leitura: tarefa (nome, execução, período, deadline, primeira chegada), número, chegada, deadline absoluto e execução restante. Isso basta para RM, DM, LLF e variantes não preemptivas.
- No EDF, empate mantém o job em execução. Persistindo, vale a ordem de cadastro.

**Limite do contrato [proposta]:** a escolha depende só dos argumentos e de diferenças de tempo, sem guardar memória entre chamadas. A detecção de repetição precisa disso. Algoritmos com memória própria, como Round Robin com quantum, exigiriam estender o contrato.

A pasta é lida ao abrir o programa, e os algoritmos aparecem em uma lista, com EDF selecionado. Arquivo com erro ou nome repetido é ignorado com um aviso que cita o arquivo; os demais funcionam. Exceção ou retorno inválido durante a simulação a encerra sem veredito e mostra o erro.

## Tela

Layout A, escolhido pelo usuário entre três mockups (`.superpowers/brainstorm/263117-1797307755/content/layout-principal.html`).

```
+----------------------+------------------------------------------+
| Tarefas              | [Iniciar] [Passo] [Reiniciar]            |
|  Nome C  T  D  O     | [Ver resultado]   Velocidade --o--       |
|  T1   1  4  4  0     |------------------------------------------|
|  T2   2  5  5  0     | Tempo 7 de 20                            |
|  [+ Adicionar]       | T1 #    #   |                            |
|  [Remover]           | T2  ##   ## |                            |
|----------------------| T3    #     |                            |
| Algoritmo [EDF v]    |    0  2  4  6  8  10 ...                 |
| Utilização: 95%      |------------------------------------------|
|----------------------| Fila de prontos [proposta]               |
| VEREDITO             |  Job    Resta   Deadline                 |
+----------------------+------------------------------------------+
```

- **Tarefas:** edição direto na tabela. Valor inválido é recusado com mensagem curta, mantendo o anterior. D acompanha T enquanto não for editado; depois disso, um T menor que D é recusado. **[proposta]**
- **Gráfico:** uma linha e uma cor por tarefa, seta para cima na chegada, seta vermelha para baixo no deadline e linha no tempo atual. Acompanha o tempo e permite rolar para trás. A perda de deadline aparece em vermelho forte.
- **Controles:** Iniciar alterna com Pausar e Continuar. Passo avança uma unidade e pausa. Reiniciar volta ao tempo 0 e libera a edição. Velocidade de 1 a 20 unidades por segundo, padrão 2. **[proposta]**
- **Ver resultado:** simula até o fim sem animar. A tela continua respondendo, e o botão vira Interromper durante o cálculo. Interromper pausa no instante alcançado, e dá para continuar dali. **[proposta]**
- **Travas:** depois do primeiro passo, tarefas e algoritmo ficam travados até Reiniciar. Sem tarefas, os controles ficam desabilitados. **[proposta]**
- **Veredito:** neutro durante a simulação, verde ou vermelho no fim, sempre com texto além da cor.

## Estrutura

- **Simulador:** modelo, regras e veredito. Avança um passo por vez, não importa PyQt5 e pode ser testado sem tela. Animação e "Ver resultado" usam o mesmo passo.
- **Algoritmos:** contrato, carregador da pasta e EDF.
- **Interface:** só exibe o estado do simulador e envia comandos.

## Casos de aceitação

Tarefas como (C, T, D), com O = 0, por EDF:

1. (1,4,4), (2,5,5), (3,10,10): U = 95%, **escalonável**, termina em 20.
2. (1,4,4), (2,5,5), (3,10,5): U = 95%, **não escalonável**, job 1 de T3 perde em t = 5, faltando 1.
3. (2,4,4), (3,5,5): U = 110%, **não escalonável**.
4. (2,4,4), (2,4,4): U = 100%, **escalonável**, termina em 4.
5. Um conjunto com primeiras chegadas diferentes termina por repetição de estado.
6. Um arquivo novo com Rate Monotonic, usado só no teste, aparece na lista e simula sem mudar nenhum outro arquivo.

## A cargo de quem constrói

Nomes de arquivos e classes internas, cores, desenho do gráfico, textos das mensagens e tamanho dos blocos de cálculo do "Ver resultado" e armazenamento do histórico em hiperperíodos longos. O README explica como instalar, executar e criar um algoritmo.
