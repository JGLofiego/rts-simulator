"""Testes do motor por eventos e do RM, sem dependências externas."""

import unittest
from pathlib import Path

from algoritmos.edf import EDF
from algoritmos.rate_monotonic import RateMonotonic
from simulador.carregador import carregar_algoritmos
from simulador.modelo import Tarefa
from simulador.motor import Estado, Simulacao


def rodar(tarefas, algoritmo):
    s = Simulacao(tarefas, algoritmo)
    instantes = [s.tempo]
    while s.estado is Estado.EM_ANDAMENTO:
        s.passo()
        if s.tempo <= instantes[-1]:
            raise AssertionError("O relógio não avançou")
        instantes.append(s.tempo)
        if len(instantes) > 1000:
            raise AssertionError("A simulação não terminou")
    return s, instantes


class TestEventos(unittest.TestCase):
    def test_pula_intervalo_inicial_e_ociosidade(self):
        for algoritmo in (EDF(), RateMonotonic()):
            with self.subTest(algoritmo=algoritmo.nome):
                s, instantes = rodar([Tarefa("A", 3, 1000, 1000, 500)], algoritmo)
                self.assertEqual(instantes, [0, 500, 503, 1500])
                self.assertIs(s.estado, Estado.ESCALONAVEL)
                self.assertEqual([(t.inicio, t.fim) for t in s.trechos], [(500, 503)])

    def test_pula_execucao_continua(self):
        s, instantes = rodar([Tarefa("A", 20, 100)], EDF())
        self.assertEqual(instantes, [0, 20, 100])
        self.assertEqual([(t.inicio, t.fim) for t in s.trechos], [(0, 20)])

    def test_chegada_preempta_job(self):
        tarefas = [Tarefa("A", 5, 10), Tarefa("B", 1, 4, 4, 2)]
        for algoritmo in (EDF(), RateMonotonic()):
            with self.subTest(algoritmo=algoritmo.nome):
                s, instantes = rodar(tarefas, algoritmo)
                self.assertEqual(instantes[:4], [0, 2, 3, 6])
                self.assertEqual([(t.indice_tarefa, t.inicio, t.fim) for t in s.trechos[:3]],
                                 [(0, 0, 2), (1, 2, 3), (0, 3, 6)])
                self.assertIs(s.estado, Estado.ESCALONAVEL)

    def test_deadline_restrito_antes_da_conclusao(self):
        for algoritmo in (EDF(), RateMonotonic()):
            s, instantes = rodar([Tarefa("A", 5, 10, 3)], algoritmo)
            self.assertEqual(instantes, [0, 3])
            self.assertIs(s.estado, Estado.NAO_ESCALONAVEL)
            self.assertEqual((s.perdas[0].instante, s.perdas[0].restante), (3, 2))

    def test_terminar_no_deadline_e_valido(self):
        s, instantes = rodar([Tarefa("A", 4, 4)], RateMonotonic())
        self.assertEqual(instantes, [0, 4])
        self.assertIs(s.estado, Estado.ESCALONAVEL)
        self.assertEqual(s.perdas, [])

    def test_deadlines_simultaneos(self):
        s, instantes = rodar([Tarefa("A", 4, 4), Tarefa("B", 1, 4),
                             Tarefa("C", 1, 4)], EDF())
        self.assertEqual(instantes, [0, 4])
        self.assertEqual([(p.tarefa.nome, p.instante) for p in s.perdas],
                         [("B", 4), ("C", 4)])

    def test_edf_escalona_conjunto_que_rm_nao_escalona(self):
        tarefas = [Tarefa("T1", 2, 5), Tarefa("T2", 4, 7)]
        edf, _ = rodar(tarefas, EDF())
        rm, _ = rodar(tarefas, RateMonotonic())
        self.assertIs(edf.estado, Estado.ESCALONAVEL)
        self.assertIs(rm.estado, Estado.NAO_ESCALONAVEL)
        self.assertEqual([(p.tarefa.nome, p.instante, p.restante) for p in rm.perdas],
                         [("T2", 7, 1)])

    def test_rm_prioriza_menor_periodo_nao_menor_deadline(self):
        tarefas = [Tarefa("A", 1, 10, 2), Tarefa("B", 1, 5, 5)]
        self.assertEqual(Simulacao(tarefas, EDF()).escolhido.tarefa.nome, "A")
        self.assertEqual(Simulacao(tarefas, RateMonotonic()).escolhido.tarefa.nome, "B")

    def test_rm_empate_tem_prioridade_fixa(self):
        tarefas = [Tarefa("A", 1, 10, 10, 1), Tarefa("B", 3, 10)]
        s = Simulacao(tarefas, RateMonotonic())
        self.assertEqual(s.escolhido.tarefa.nome, "B")
        s.passo()
        self.assertEqual(s.tempo, 1)
        self.assertEqual(s.escolhido.tarefa.nome, "A")

    def test_carregador_encontra_os_dois_algoritmos(self):
        pasta = Path(__file__).resolve().parents[1] / "algoritmos"
        algoritmos, avisos = carregar_algoritmos(pasta)
        self.assertEqual(avisos, [])
        self.assertTrue({"EDF", "Rate Monotonic"} <= {a.nome for a in algoritmos})

    def test_repeticao_com_offsets(self):
        s, _ = rodar([Tarefa("A", 2, 4), Tarefa("B", 1, 2, 2, 2)], EDF())
        self.assertIs(s.estado, Estado.ESCALONAVEL)
        self.assertEqual(s.tempo, 10)


if __name__ == "__main__":
    unittest.main()
