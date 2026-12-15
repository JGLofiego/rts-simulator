import pytest
from algoritmos.edf import EDF
from simulador.algoritmo import Algoritmo
from simulador.modelo import Tarefa
from simulador.motor import Estado, Simulacao

def rodar(dados, algoritmo=None, limite=10_000):
    ts = [Tarefa(f"T{i}", *d) for i, d in enumerate(dados, 1)]
    s = Simulacao(ts, algoritmo or EDF())
    while s.estado is Estado.EM_ANDAMENTO:
        assert s.tempo < limite
        s.passo()
    return s

def alg(funcao):
    class Teste(Algoritmo):
        nome = "Teste"
        def escolher(self, prontos, tempo, em_execucao):
            return funcao(prontos, tempo, em_execucao)
    return Teste()

@pytest.mark.parametrize("dados, fim", [
    ([(1, 4), (2, 5), (3, 10)], 20),
    ([(2, 4), (2, 4)], 4),
    ([(1, 4), (2, 6, 6, 3)], 15),   # Omax + H
    ([(2, 4), (1, 2, 2, 2)], 10),   # Omax + 2H
])
def test_escalonavel(dados, fim):
    s = rodar(dados)
    assert (s.estado, s.tempo, s.fim_previsto) == (Estado.ESCALONAVEL, fim, fim)

@pytest.mark.parametrize("dados, perda", [
    ([(1, 4), (2, 5), (3, 10, 5)], ("T3", 1, 5, 1)),
    ([(2, 4), (3, 5)], ("T1", 4, 16, 1)),
    ([(5, 4)], ("T1", 1, 4, 1)),
])
def test_nao_escalonavel(dados, perda):
    s = rodar(dados)
    assert s.estado is Estado.NAO_ESCALONAVEL
    assert [(p.tarefa.nome, p.numero, p.instante, p.restante) for p in s.perdas] == [perda]

def test_perdas_simultaneas_sao_todas_informadas():
    assert len(rodar([(4, 4), (1, 4), (1, 4)]).perdas) == 2

def test_trechos():
    s = rodar([(1, 4), (2, 5), (3, 10)])
    assert [(x.indice_tarefa, x.numero, x.inicio, x.fim) for x in s.trechos[:4]] == [
        (0, 1, 0, 1), (1, 1, 1, 3), (2, 1, 3, 4), (0, 2, 4, 5)]

def test_estado_inicial():
    s = Simulacao([Tarefa("A", 1, 4), Tarefa("B", 1, 3)], EDF())
    assert s.tempo == 0
    assert [j.tarefa.nome for j in s.prontos] == ["A", "B"]
    assert s.escolhido.tarefa.nome == "B"

def test_empate_mantem_o_job_em_execucao():
    # B executa em 0-2. Em t=2 chega A, com o mesmo deadline (6), antes no cadastro.
    s = rodar([(1, 4, 4, 2), (3, 6)])
    assert (s.trechos[0].indice_tarefa, s.trechos[0].fim) == (1, 3)

def test_passo_depois_do_fim_nao_faz_nada():
    s = rodar([(2, 4), (2, 4)])
    s.passo()
    assert s.tempo == 4

@pytest.mark.parametrize("tarefas", [[], [Tarefa("A", 1, 2), Tarefa("A", 1, 3)]])
def test_conjunto_invalido(tarefas):
    with pytest.raises(ValueError):
        Simulacao(tarefas, EDF())

def test_algoritmo_que_altera_a_lista():
    def f(prontos, *_):
        job = min(prontos, key=lambda j: j.deadline_absoluto)
        prontos.clear()
        return job
    assert rodar([(2, 4), (2, 4)], alg(f)).estado is Estado.ESCALONAVEL

def test_algoritmo_sempre_ocioso():
    s = rodar([(1, 4)], alg(lambda *_: None))
    assert (s.estado, s.tempo, s.trechos) == (Estado.NAO_ESCALONAVEL, 4, [])

@pytest.mark.parametrize("f", [lambda *_: 1 / 0, lambda *_: "x"])
def test_algoritmo_com_falha(f):
    s = rodar([(1, 4)], alg(f))
    assert s.estado is Estado.ERRO and "Teste" in s.erro

def test_historico_longo_descarta_o_comeco(monkeypatch):
    monkeypatch.setattr("simulador.motor.LIMITE_TRECHOS", 4)
    s = rodar([(1, 4), (2, 5), (3, 10)])
    assert s.estado is Estado.ESCALONAVEL and s.tempo == 20
    assert len(s.trechos) <= 4
    assert s.inicio_historico == s.trechos[0].inicio > 0
