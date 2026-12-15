# Simulador de escalonamento de tempo real

Cadastre tarefas periódicas, veja o escalonamento acontecer em um processador e descubra se o conjunto é escalonável pelo algoritmo escolhido. Vem com EDF e aceita outros algoritmos.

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
3. Use **Iniciar** para animar, **Passo** para avançar uma unidade ou **Ver resultado** para ir direto ao veredito.
4. Para mudar tarefas ou algoritmo depois de começar, clique em **Reiniciar**.

## Como o veredito é decidido

- **Não escalonável:** a simulação para na primeira perda de deadline e mostra qual job falhou e quando. Terminar exatamente no deadline é cumprir.
- **Escalonável:** só aparece quando o sistema volta a um estado em que já esteve, no recomeço do padrão de chegadas. Dali em diante tudo se repete. Com todas as tarefas chegando em 0, isso acontece no fim do hiperperíodo (MMC dos períodos).

A utilização é só informativa: um conjunto com menos de 100% pode não ser escalonável quando há D menor que T.

Em simulações muito longas, o gráfico guarda só a parte mais recente. O veredito não muda.

## Adicionar um algoritmo

Crie um arquivo em `algoritmos/` e abra o programa de novo. Exemplo, `algoritmos/rate_monotonic.py`:

```python
from simulador.algoritmo import Algoritmo


class RateMonotonic(Algoritmo):
    nome = "Rate Monotonic"

    def escolher(self, prontos, tempo, em_execucao):
        return min(prontos, key=lambda job: (job.tarefa.periodo, job is not em_execucao))
```

`escolher` é chamado a cada unidade de tempo e recebe:

- `prontos`: os jobs prontos, na ordem de cadastro. Nunca está vazia.
- `tempo`: o instante atual.
- `em_execucao`: o job que executou na unidade anterior e não terminou, ou `None`.

Devolva um dos jobs de `prontos`, ou `None` para deixar a CPU ociosa. Cada job tem `tarefa` (`nome`, `execucao`, `periodo`, `deadline`, `primeira_chegada`), `numero`, `chegada`, `deadline_absoluto` e `restante`.

Para um algoritmo não preemptivo, devolva `em_execucao` sempre que ele não for `None`.

**Limite:** a escolha não pode depender de memória guardada entre chamadas, porque o veredito "escalonável" conta com isso. Round Robin com quantum, por exemplo, exigiria estender o simulador.

Um arquivo com erro é ignorado, e o motivo aparece na janela.

## Testes

```bash
python3 -m pip install pytest
python3 -m pytest
```
