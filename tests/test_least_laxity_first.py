"""Testes do LLF, incluindo a comparação com escalonamento a cada unidade."""

import random
import unittest
from pathlib import Path

from algoritmos.edf import EDF
from algoritmos.least_laxity_first import LeastLaxityFirst
from algoritmos.rate_monotonic import RateMonotonic
from simulador.algoritmo import Algoritmo
from simulador.carregador import carregar_algoritmos
from simulador.importacao import ler_arquivo
from simulador.modelo import Tarefa
from simulador.motor import Estado, Simulacao


RAIZ = Path(__file__).resolve().parents[1]


def rodar(tarefas, algoritmo):
    s = Simulacao(tarefas, algoritmo)
    eventos = [0]
    while s.estado is Estado.EM_ANDAMENTO:
        s.passo()
        if s.tempo <= eventos[-1] or len(eventos) > 10000:
            raise AssertionError("Relógio sem avanço ou simulação não terminou.")
        eventos.append(s.tempo)
    return s, eventos


def referencia_por_unidade(tarefas, fim):
    """Oráculo de teste: reavalia a menor folga em cada instante inteiro."""
    pendentes = {}
    anterior = None
    historico = []
    for tempo in range(fim + 1):
        perdas = [(tarefas[i].nome, job[0], tempo, job[2])
                  for i, job in sorted(pendentes.items()) if job[1] <= tempo]
        if perdas or tempo == fim:
            return historico, perdas, tempo

        for i, tarefa in enumerate(tarefas):
            desde = tempo - tarefa.primeira_chegada
            if desde >= 0 and desde % tarefa.periodo == 0:
                pendentes[i] = [1 + desde // tarefa.periodo,
                                tempo + tarefa.deadline, tarefa.execucao]

        if not pendentes:
            historico.append(None)
            anterior = None
            continue

        i = min(pendentes, key=lambda j: (pendentes[j][1] - tempo - pendentes[j][2],
                                            j != anterior, j))
        job = pendentes[i]
        historico.append((i, job[0]))
        job[2] -= 1
        if job[2] == 0:
            del pendentes[i]
            anterior = None
        else:
            anterior = i


class TestLeastLaxityFirst(unittest.TestCase):
    def test_menor_folga_nao_menor_deadline(self):
        tarefas = [Tarefa("T1", 1, 4), Tarefa("T2", 4, 6)]
        self.assertEqual(Simulacao(tarefas, EDF()).escolhido.tarefa.nome, "T1")
        self.assertEqual(Simulacao(tarefas, LeastLaxityFirst()).escolhido.tarefa.nome, "T2")

    def test_preempcao_sem_chegada_ou_conclusao(self):
        tarefas = ler_arquivo(RAIZ / "exemplos" / "llf_troca_prioridade.txt")
        s = Simulacao(tarefas, LeastLaxityFirst())
        self.assertEqual(s.escolhido.tarefa.nome, "T1")
        s.passo()
        # Não há evento em t=3, pois o empate mantém T1 rodando.
        self.assertEqual(s.tempo, 4)
        self.assertEqual(s.escolhido.tarefa.nome, "T2")
        self.assertEqual(s.em_execucao.restante, 3)
        s.passo()
        self.assertEqual(s.tempo, 5)
        self.assertEqual(s.escolhido.tarefa.nome, "T1")
        s.passo()
        self.assertEqual(s.tempo, 8)
        self.assertEqual([(t.indice_tarefa, t.inicio, t.fim) for t in s.trechos],
                         [(0, 0, 4), (1, 4, 5), (0, 5, 8)])

    def test_empate_e_alternancia(self):
        s = Simulacao([Tarefa("A", 2, 4), Tarefa("B", 2, 4)], LeastLaxityFirst())
        self.assertEqual(s.escolhido.tarefa.nome, "A")
        s.passo()
        self.assertEqual((s.tempo, s.escolhido.tarefa.nome), (1, "B"))
        s.passo()
        # Em t=2 as folgas empatam novamente; B continua e termina em t=3.
        self.assertEqual((s.tempo, s.escolhido.tarefa.nome), (3, "A"))
        s.passo()
        self.assertEqual(s.tempo, 4)
        self.assertIs(s.estado, Estado.ESCALONAVEL)

    def test_salta_ociosidade_e_execucao_sem_troca(self):
        s, eventos = rodar([Tarefa("A", 3, 1000, 1000, 500)], LeastLaxityFirst())
        self.assertEqual(eventos, [0, 500, 503, 1500])
        self.assertIs(s.estado, Estado.ESCALONAVEL)

    def test_chegada_antes_de_troca_prevista(self):
        tarefas = [Tarefa("A", 6, 12), Tarefa("B", 1, 12), Tarefa("C", 1, 3, 3, 2)]
        s = Simulacao(tarefas, LeastLaxityFirst())
        s.passo()
        self.assertEqual((s.tempo, s.escolhido.tarefa.nome), (2, "C"))

    def test_deadline_antes_da_conclusao(self):
        s, eventos = rodar([Tarefa("A", 5, 10, 3)], LeastLaxityFirst())
        self.assertEqual(eventos, [0, 3])
        self.assertIs(s.estado, Estado.NAO_ESCALONAVEL)
        self.assertEqual(s.perdas[0].restante, 2)

    def test_exemplo_escalonavel_por_llf_e_edf_mas_nao_rm(self):
        tarefas = ler_arquivo(RAIZ / "exemplos" / "llf_vs_rm.txt")
        for algoritmo in (LeastLaxityFirst(), EDF()):
            s, _ = rodar(tarefas, algoritmo)
            self.assertIs(s.estado, Estado.ESCALONAVEL)
            self.assertEqual(s.tempo, 12)
        rm, _ = rodar(tarefas, RateMonotonic())
        self.assertIs(rm.estado, Estado.NAO_ESCALONAVEL)
        self.assertEqual([(p.tarefa.nome, p.instante, p.restante) for p in rm.perdas],
                         [("T3", 6, 1)])

    def test_evento_invalido_nao_trava_motor(self):
        class Ruim(Algoritmo):
            nome = "Ruim"

            def escolher(self, prontos, tempo, em_execucao):
                return prontos[0]

            def proximo_evento(self, prontos, tempo, em_execucao):
                return tempo

        s = Simulacao([Tarefa("A", 1, 4)], Ruim())
        s.passo()
        self.assertIs(s.estado, Estado.ERRO)
        self.assertEqual(s.tempo, 0)
        self.assertIn("inteiro futuro", s.erro)

    def test_carregador_tem_tres_algoritmos(self):
        algoritmos, avisos = carregar_algoritmos(RAIZ / "algoritmos")
        self.assertEqual(avisos, [])
        self.assertEqual({a.nome for a in algoritmos},
                         {"EDF", "Rate Monotonic", "Least Laxity First (LLF)"})

    def test_equivalencia_com_referencia_por_unidade(self):
        rng = random.Random(82)
        for _ in range(250):
            tarefas = []
            for i in range(rng.randint(1, 4)):
                periodo = rng.randint(2, 9)
                deadline = rng.randint(1, periodo)
                tarefas.append(Tarefa(f"T{i+1}", rng.randint(1, deadline+1),
                                       periodo, deadline, rng.randint(0, 4)))
            s, _ = rodar(tarefas, LeastLaxityFirst())
            esperado, perdas, fim = referencia_por_unidade(tarefas, s.tempo)
            real = [None] * s.tempo
            for trecho in s.trechos:
                for t in range(trecho.inicio, trecho.fim):
                    real[t] = (trecho.indice_tarefa, trecho.numero)
            with self.subTest(tarefas=tarefas):
                self.assertEqual(real, esperado)
                self.assertEqual(s.tempo, fim)
                self.assertEqual([(p.tarefa.nome, p.numero, p.instante, p.restante)
                                  for p in s.perdas], perdas)
                self.assertIs(s.estado, Estado.NAO_ESCALONAVEL if perdas else Estado.ESCALONAVEL)


if __name__ == "__main__":
    unittest.main()
