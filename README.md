# Simulador de escalonamento de tempo real

Cadastre tarefas periódicas, veja o escalonamento acontecer em um processador e descubra se o conjunto é escalonável pelo algoritmo escolhido. Inclui EDF (Earliest Deadline First) e RM (Rate Monotonic), ambos preemptivos, e aceita outros algoritmos compatíveis.

## Instalar e executar

Precisa de Python 3.10 ou mais novo.

```bash
python3 -m pip install -r requirements.txt
python3 main.py
```

No Ubuntu, o PyQt5 também pode ser instalado com `sudo apt install python3-pyqt5`.

## Usar

1. Clique em **Adicionar** e edite os valores direto na tabela: execução (C), período (T), deadline (D) e primeira chegada (O). D acompanha T até você editá-lo e não pode ser maior que T.
2. Escolha o algoritmo.
3. Use **Iniciar** para animar, **Passo** para avançar até o próximo evento ou **Ver resultado** para ir direto ao veredito.
4. Para mudar tarefas ou algoritmo depois de começar, clique em **Reiniciar**.

### Importar tarefas de um arquivo

**Importar .txt** substitui as tarefas da tabela pelas de um arquivo de texto com uma tarefa por linha, no formato `C T`:

```
# comentários e linhas vazias são ignorados
2 5
4 7
```

O deadline fica igual ao período, a primeira chegada fica em 0 e os nomes seguem T1, T2... Se alguma linha estiver errada, nada é importado e a mensagem diz qual linha corrigir. O arquivo `exemplos/rm_vs_edf.txt` traz um conjunto que o EDF escalona e o Rate Monotonic não.

## Simulação por eventos discretos

O relógio não é incrementado de unidade em unidade. Em cada passo, o motor calcula o menor instante entre a próxima chegada de qualquer tarefa, o deadline de um job pendente e a conclusão do job em execução (se houver). A CPU executa, ou permanece ociosa, durante todo esse intervalo. No novo instante, conclusões são contabilizadas antes das perdas de prazo e das novas chegadas; a escolha do próximo job pode provocar preempção.

O EDF ordena os jobs pelo deadline absoluto; o RM atribui prioridade fixa pelo período da tarefa (menor período, maior prioridade). No empate de períodos, o RM usa a ordem de cadastro.

Exemplo para comparar: T1 com C=2, T=5, D=5 e T2 com C=4, T=7, D=7 (ambas com O=0). O EDF atende todos os deadlines; o RM perde o primeiro deadline de T2 em t=7, com uma unidade de execução restante.

## Como o veredito é decidido

- **Não escalonável:** a simulação para na primeira perda de deadline e mostra qual job falhou e quando. Terminar exatamente no deadline é cumprir.
- **Escalonável:** só aparece quando o sistema volta a um estado em que já esteve, no recomeço do padrão de chegadas. Dali em diante tudo se repete. Com todas as tarefas chegando em 0, isso acontece no fim do hiperperíodo (MMC dos períodos).

A utilização é só informativa: um conjunto com menos de 100% pode não ser escalonável quando há D menor que T.

Em simulações muito longas, o gráfico guarda só a parte mais recente. O veredito não muda.

## Adicionar um algoritmo

Crie um arquivo em `algoritmos/` e abra o programa de novo. O RM já implementado é um exemplo (`algoritmos/rate_monotonic.py`):

```python
from simulador.algoritmo import Algoritmo


class RateMonotonic(Algoritmo):
    nome = "Rate Monotonic"

    def escolher(self, prontos, tempo, em_execucao):
        return min(prontos, key=lambda job: job.tarefa.periodo)
```

`escolher` é chamado no início e nos eventos da simulação quando há jobs prontos e recebe:

- `prontos`: os jobs prontos, na ordem de cadastro. Nunca está vazia.
- `tempo`: o instante atual.
- `em_execucao`: o job que executou no intervalo anterior e não terminou, ou `None`.

Devolva um dos jobs de `prontos`, ou `None` para deixar a CPU ociosa. Cada job tem `tarefa` (`nome`, `execucao`, `periodo`, `deadline`, `primeira_chegada`), `numero`, `chegada`, `deadline_absoluto` e `restante`.

Para um algoritmo não preemptivo, devolva `em_execucao` sempre que ele não for `None`.

**Limite:** a escolha não pode depender de memória guardada entre chamadas, e a prioridade deve permanecer estável entre eventos. O veredito por repetição de estado depende dessas condições. Round Robin com quantum, por exemplo, exigiria novos eventos e ajustes no motor.

Um arquivo com erro é ignorado, e o motivo aparece na janela.

## Testes

```bash
python3 -m pip install pytest
python3 -m pytest
```

Para executar apenas os testes de eventos discretos e RM (sem PyQt5 ou pytest):

```bash
python3 -m unittest discover -s tests -p test_eventos.py
```
