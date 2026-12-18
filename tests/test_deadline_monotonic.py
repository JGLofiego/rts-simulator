"""Testes do algoritmo Deadline Monotonic no motor por eventos."""

import unittest
from pathlib import Path

from algoritmos.deadline_monotonic import DeadlineMonotonic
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
        if s.tempo <= instantes[-1] or len(instantes) > 1000:
            raise AssertionError("A simulação não avançou corretamente")
        instantes.append(s.tempo)
    return s, instantes


class TestDeadlineMonotonic(unittest.TestCase):
    def test_dm_prioriza_deadline_relativo_e_nao_periodo(self):
        tarefas = [Tarefa("T1", 2, 5, 5), Tarefa("T2", 2, 8, 3)]
        dm = Simulacao(tarefas, DeadlineMonotonic())
        rm = Simulacao(tarefas, RateMonotonic())
        self.assertEqual(dm.escolhido.tarefa.nome, "T2")
        self.assertEqual(rm.escolhido.tarefa.nome, "T1")

    def test_dm_escalona_conjunto_que_rm_nao_escalona(self):
        tarefas = [Tarefa("T1", 2, 5, 5), Tarefa("T2", 2, 8, 3)]
        dm, instantes = rodar(tarefas, DeadlineMonotonic())
        rm, _ = rodar(tarefas, RateMonotonic())
        edf, _ = rodar(tarefas, EDF())
        self.assertIs(dm.estado, Estado.ESCALONAVEL)
        self.assertIs(edf.estado, Estado.ESCALONAVEL)
        self.assertIs(rm.estado, Estado.NAO_ESCALONAVEL)
        self.assertEqual(instantes[:3], [0, 2, 4])
        self.assertEqual([(p.tarefa.nome, p.instante, p.restante) for p in rm.perdas],
                         [("T2", 3, 1)])

    def test_dm_e_edf_podem_escolher_jobs_diferentes(self):
        tarefas = [Tarefa("A", 5, 12, 6), Tarefa("B", 1, 8, 3, 4)]
        dm = Simulacao(tarefas, DeadlineMonotonic())
        edf = Simulacao(tarefas, EDF())
        for s in (dm, edf):
            s.passo()
            self.assertEqual(s.tempo, 4)
        # B tem D=3 e deadline absoluto 7; A tem D=6 e deadline absoluto 6.
        self.assertEqual(dm.escolhido.tarefa.nome, "B")
        self.assertEqual(edf.escolhido.tarefa.nome, "A")
        dm.passo()
        self.assertEqual(dm.tempo, 5)
        self.assertEqual(dm.escolhido.tarefa.nome, "A")
        self.assertEqual([(t.indice_tarefa, t.inicio, t.fim) for t in dm.trechos],
                         [(0, 0, 4), (1, 4, 5)])

    def test_empate_tem_prioridade_fixa_pela_ordem_de_cadastro(self):
        tarefas = [Tarefa("A", 1, 12, 5, 1), Tarefa("B", 3, 8, 5)]
        s = Simulacao(tarefas, DeadlineMonotonic())
        self.assertEqual(s.escolhido.tarefa.nome, "B")
        s.passo()
        self.assertEqual(s.tempo, 1)
        self.assertEqual(s.escolhido.tarefa.nome, "A")

    def test_dm_e_rm_equivalentes_quando_deadlines_iguais_aos_periodos(self):
        tarefas = [Tarefa("T1", 1, 4), Tarefa("T2", 2, 5), Tarefa("T3", 1, 10)]
        dm, instantes_dm = rodar(tarefas, DeadlineMonotonic())
        rm, instantes_rm = rodar(tarefas, RateMonotonic())
        self.assertIs(dm.estado, Estado.ESCALONAVEL)
        self.assertEqual((dm.estado, dm.tempo, dm.trechos), (rm.estado, rm.tempo, rm.trechos))
        self.assertEqual(instantes_dm, instantes_rm)

    def test_carregador_encontra_dm(self):
        pasta = Path(__file__).resolve().parents[1] / "algoritmos"
        algoritmos, avisos = carregar_algoritmos(pasta)
        self.assertEqual(avisos, [])
        self.assertTrue({"EDF", "Rate Monotonic", "Deadline Monotonic"} <=
                        {a.nome for a in algoritmos})


if __name__ == "__main__":
    unittest.main()
