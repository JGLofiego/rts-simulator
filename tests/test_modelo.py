import pytest
from fractions import Fraction
from simulador.modelo import Job, Tarefa, hiperperiodo, utilizacao

def test_padroes():
    t = Tarefa("T1", 1, 4)
    assert (t.deadline, t.primeira_chegada) == (4, 0)

@pytest.mark.parametrize("args", [
    ("", 1, 4), ("  ", 1, 4), ("T", 0, 4), ("T", 1, 0), ("T", 1, 4, 0),
    ("T", 1, 4, 5), ("T", 1, 4, 4, -1), ("T", 1.5, 4),
])
def test_valores_invalidos(args):
    with pytest.raises(ValueError):
        Tarefa(*args)

def test_execucao_maior_que_deadline_e_aceita():
    assert Tarefa("T", 5, 4).execucao == 5

def test_job():
    j = Job(Tarefa("T", 2, 10, 6, 3), 2)
    assert (j.chegada, j.deadline_absoluto, j.restante) == (13, 19, 2)
    with pytest.raises(AttributeError):
        j.restante = 0

def test_utilizacao_e_hiperperiodo():
    ts = [Tarefa("A", 1, 4), Tarefa("B", 2, 5), Tarefa("C", 3, 10)]
    assert utilizacao(ts) == Fraction(19, 20)
    assert hiperperiodo(ts) == 20
