import pytest
from interface.tabela_tarefas import ModeloTarefas

@pytest.fixture
def m(app):
    modelo = ModeloTarefas()
    modelo.erros = []
    modelo.erro.connect(modelo.erros.append)
    modelo.adicionar()
    return modelo

def editar(m, linha, coluna, texto):
    return m.setData(m.index(linha, coluna), texto)

def campos(t):
    return (t.nome, t.execucao, t.periodo, t.deadline, t.primeira_chegada)

def test_linha_nova(m):
    assert campos(m.tarefas()[0]) == ("T1", 1, 5, 5, 0)

def test_nome_livre_e_reaproveitado(m):
    m.adicionar()
    m.remover(0)
    m.adicionar()
    assert [t.nome for t in m.tarefas()] == ["T2", "T1"]

def test_deadline_acompanha_periodo_ate_ser_editado(m):
    assert editar(m, 0, 2, "10") and m.tarefas()[0].deadline == 10
    assert editar(m, 0, 3, "7")
    assert editar(m, 0, 2, "12") and m.tarefas()[0].deadline == 7
    assert not editar(m, 0, 2, "6") and m.tarefas()[0].periodo == 12

@pytest.mark.parametrize("coluna, texto", [
    (0, ""), (0, "T2"), (1, "abc"), (1, "1.5"), (1, ""), (1, "0"), (2, "-3"), (3, "9"), (4, "-1"),
])
def test_valor_invalido_mantem_o_anterior(m, coluna, texto):
    m.adicionar()
    antes = m.tarefas()
    assert not editar(m, 0, coluna, texto)
    assert m.tarefas() == antes and len(m.erros) == 1

def test_travado(m):
    m.travado = True
    m.adicionar()
    m.remover(0)
    assert not editar(m, 0, 1, "2")
    assert campos(m.tarefas()[0]) == ("T1", 1, 5, 5, 0) and len(m.tarefas()) == 1

def test_substituir_troca_todas_as_tarefas(m):
    from simulador.modelo import Tarefa
    m.adicionar()
    m.substituir([Tarefa("T1", 2, 5), Tarefa("T2", 4, 7)])
    assert [campos(t) for t in m.tarefas()] == [("T1", 2, 5, 5, 0), ("T2", 4, 7, 7, 0)]
    assert editar(m, 1, 2, "9") and m.tarefas()[1].deadline == 9   # D continua acompanhando T

def test_substituir_travado_nao_faz_nada(m):
    from simulador.modelo import Tarefa
    m.travado = True
    m.substituir([Tarefa("X", 1, 2)])
    assert [t.nome for t in m.tarefas()] == ["T1"]
