from algoritmos.edf import EDF
from interface.grafico import CORES, Grafico, marcos_visiveis, trechos_visiveis
from simulador.modelo import Tarefa
from simulador.motor import Simulacao, Trecho

def nova(passos, *dados):
    s = Simulacao([Tarefa(f"T{i}", *d) for i, d in enumerate(dados, 1)], EDF())
    for _ in range(passos):
        s.passo()
    return s

def test_trechos_visiveis():
    ts = [Trecho(0, 1, 0, 2), Trecho(1, 1, 2, 5), Trecho(0, 2, 8, 9)]
    assert trechos_visiveis(ts, 2, 8) == [ts[1]]
    assert trechos_visiveis(ts, 4, 9) == ts[1:]

def test_marcos_visiveis():
    t = Tarefa("A", 1, 5, 3, 2)          # chegadas 2, 7, 12; deadlines 5, 10, 15
    assert marcos_visiveis(t, 0, 10) == ([2, 7], [5, 10])
    assert marcos_visiveis(t, 10**12, 10**12 + 4) == ([10**12 + 2], [10**12])

def test_pinta_a_unidade_com_a_cor_da_tarefa(app):
    g = Grafico()
    g.resize(800, 300)
    g.mostrar(nova(3, (1, 4), (2, 5)))
    imagem = g.viewport().grab().toImage()
    assert imagem.pixelColor(g.retangulo_unidade(0, 0).center()) == CORES[0]
    assert imagem.pixelColor(g.retangulo_unidade(1, 1).center()) == CORES[1]
    assert imagem.pixelColor(g.retangulo_unidade(0, 1).center()) != CORES[0]

def test_rolagem_acompanha_so_quem_esta_no_fim(app):
    g = Grafico()
    g.resize(400, 300)
    s = nova(60, (1, 4), (97, 101))
    g.mostrar(s)
    barra = g.horizontalScrollBar()
    assert barra.maximum() > 0 and barra.value() == barra.maximum()
    barra.setValue(0)
    s.passo()
    g.atualizar()
    assert barra.value() == 0

def test_desenha_vazio_e_com_perda(app):
    g = Grafico()
    g.mostrar(None)
    g.grab()
    g.mostrar(nova(5, (1, 4), (2, 5), (3, 10, 5)))
    g.grab()

def test_rolagem_comeca_no_historico_guardado(app):
    g = Grafico()
    g.resize(400, 300)
    s = nova(60, (1, 4), (97, 101))
    s.inicio_historico = 20
    g.mostrar(s)
    assert g.horizontalScrollBar().minimum() == 20
