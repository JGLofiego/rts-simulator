# Least Laxity First (LLF)

O LLF é um algoritmo preemptivo de prioridade dinâmica. A escolha é feita pela
folga de cada job:

`L = deadline absoluto - tempo atual - execução restante`.

Quanto menor a folga, maior a prioridade. Em empate, mantém-se o job em execução;
se não houver um, a ordem de cadastro resolve o empate.

## Eventos discretos

Enquanto um job executa, o tempo passa e sua execução restante diminui
na mesma proporção. Sua folga fica constante. Para os jobs que aguardam,
a execução restante não muda e a folga diminui com o tempo.

No modelo de tempos inteiros do simulador, se a menor diferença de folga
entre um job em espera e o que executa for `dif`, a troca ocorrerá no instante
`tempo + dif + 1`. O `+1` é necessário porque o job atual continua em caso de
empate. A simulação usa o menor entre esse instante e os eventos de chegada,
conclusão e deadline. Não existe um laço que avance o relógio de unidade em unidade.

Se dois jobs alternarem prioridade a cada unidade, haverá eventos consecutivos.
Nesse caso, cada passo corresponde a uma mudança real de escolha.

## Exemplos

- `exemplos/llf_vs_rm.txt`: EDF e LLF escalonam; RM perde o deadline de T3 em t=6.
- `exemplos/llf_troca_prioridade.txt`: T1 tem C=7 e T=12, T2 tem C=1 e T=9.
  No instante zero, as folgas são 5 e 8. T1 executa até t=4, quando a folga
  de T2 passa a ser 4. T2 preempta T1 sem que haja chegada ou conclusão em t=4.
  O primeiro trecho é T1 de 0 a 4, seguido por T2 de 4 a 5 e T1 de 5 a 8.

O carregador encontra o LLF automaticamente. O formato de importação C T
permanece inalterado, com D=T e O=0. A edição manual de D e O continua disponível.

## Testes sem interface gráfica

```bash
python -m unittest discover -s tests -p test_eventos.py
python -m unittest discover -s tests -p test_least_laxity_first.py
```
