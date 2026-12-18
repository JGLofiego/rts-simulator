# Deadline Monotonic (DM)

O DM é um algoritmo preemptivo de prioridade fixa. A tarefa com menor deadline relativo (D) recebe maior prioridade, independentemente do período (T) ou do instante de chegada do job. Em caso de empate, a prioridade segue a ordem de cadastro das tarefas.

Diferentemente do EDF, o DM não usa o deadline absoluto (chegada + D). Diferentemente do RM, não usa o período como critério principal. Quando D = T para todas as tarefas, DM e RM usam a mesma ordem de prioridades.

O carregador do simulador encontra automaticamente `algoritmos/deadline_monotonic.py` ao iniciar. Não é necessário modificar a interface ou o motor. Como as prioridades são fixas, a seleção do job só precisa ser refeita nos eventos já tratados pelo motor.

## Exemplo de comparação

Cadastre as tarefas abaixo com os deadlines relativos indicados (D não é automaticamente igual a T neste exemplo).

| Tarefa | C | T | D | O |
|---|---:|---:|---:|---:|
| T1 | 2 | 5 | 5 | 0 |
| T2 | 2 | 8 | 3 | 0 |

- RM: T1 executa primeiro; T2 perde o deadline em t=3, com uma unidade de execução restante.
- DM: T2 executa de 0 a 2; T1 executa de 2 a 4. O conjunto é escalonável.
- EDF: o conjunto também é escalonável.

## Testes

Na raiz do projeto, execute:

```bash
python -m unittest discover -s tests -p test_deadline_monotonic.py
```

Os testes verificam a distinção entre DM, RM e EDF, preempção, desempate, equivalência quando D = T e integração pelo carregador.
