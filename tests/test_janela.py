import pytest
from PyQt5.QtTest import QTest
from algoritmos.edf import EDF
from interface.janela import Janela, Modo
from simulador.algoritmo import Algoritmo

def criar(dados, algoritmos=None, avisos=()):
    j = Janela([EDF()] if algoritmos is None else algoritmos, list(avisos))
    for linha, (c, t, d) in enumerate(dados):
        j.modelo.adicionar()
        for coluna, valor in ((2, t), (3, d), (1, c)):
            assert j.modelo.setData(j.modelo.index(linha, coluna), str(valor))
    return j

def esperar(condicao, ms=5000):
    for _ in range(ms // 10):
        if condicao():
            return
        QTest.qWait(10)
    pytest.fail("tempo esgotado")

BOM = [(1, 4, 4), (2, 5, 5), (3, 10, 10)]
RUIM = [(1, 4, 4), (2, 5, 5), (3, 10, 5)]

def test_sem_tarefas_controles_desligados(app):
    j = criar([])
    assert not any(b.isEnabled() for b in
                   (j.botao_iniciar, j.botao_passo, j.botao_resultado, j.botao_reiniciar))

def test_resultado_escalonavel(app):
    j = criar(BOM)
    assert "95%" in j.rotulo_utilizacao.text()
    j.botao_resultado.click()
    esperar(lambda: j.modo is Modo.ENCERRADA)
    assert j.rotulo_veredito.text().startswith("ESCALONÁVEL por EDF")
    assert j.rotulo_tempo.text() == "Tempo 20 de 20"

def test_reiniciar_repete_o_mesmo_resultado(app):
    j = criar(RUIM)
    textos = []
    for _ in range(2):
        j.botao_resultado.click()
        esperar(lambda: j.modo is Modo.ENCERRADA)
        textos.append(j.rotulo_veredito.text())
        j.botao_reiniciar.click()
        assert j.modo is Modo.CADASTRO and j.simulacao is None and not j.modelo.travado
    assert textos[0] == textos[1]
    assert textos[0].startswith("NÃO ESCALONÁVEL por EDF")
    assert "Job 1 de T3 perdeu o deadline em t = 5, faltando 1" in textos[0]

def test_passo_trava_a_edicao_e_mostra_a_fila(app):
    j = criar(BOM)
    j.botao_passo.click()
    assert j.modo is Modo.PAUSADA and j.simulacao.tempo == 1
    assert j.modelo.travado and not j.lista_algoritmos.isEnabled()
    assert j.tabela_fila.rowCount() == 2
    assert "▶" in j.tabela_fila.item(0, 0).text() and "T2.1" in j.tabela_fila.item(0, 0).text()

def test_animar_e_pausar(app):
    j = criar(BOM)
    j.velocidade.setValue(20)
    j.botao_iniciar.click()
    assert j.botao_iniciar.text() == "Pausar"
    esperar(lambda: j.simulacao.tempo >= 3)
    j.botao_iniciar.click()
    parado = j.simulacao.tempo
    QTest.qWait(200)
    assert j.modo is Modo.PAUSADA and j.simulacao.tempo == parado

def test_hiperperiodo_enorme_pode_ser_interrompido(app):
    j = criar([(1, 9973, 9973), (1, 9967, 9967), (1, 9949, 9949)])
    j.botao_resultado.click()
    esperar(lambda: j.simulacao.tempo > 1000)
    assert j.modo is Modo.CALCULANDO and j.botao_resultado.text() == "Interromper"
    j.botao_resultado.click()
    assert j.modo is Modo.PAUSADA and "Sem veredito" in j.rotulo_veredito.text()
    parado = j.simulacao.tempo
    j.botao_passo.click()
    assert j.simulacao.tempo == parado + 1

def test_falha_do_algoritmo(app):
    class Ruim(Algoritmo):
        nome = "Ruim"
        def escolher(self, prontos, tempo, em_execucao):
            raise RuntimeError("quebrou")
    j = criar(BOM, [Ruim()])
    j.botao_iniciar.click()
    assert j.modo is Modo.ENCERRADA
    assert "SEM VEREDITO" in j.rotulo_veredito.text() and "quebrou" in j.rotulo_veredito.text()

def test_sem_algoritmos_mostra_aviso(app):
    j = criar(BOM, [], ["x.py: erro"])
    assert not j.botao_iniciar.isEnabled() and "x.py" in j.rotulo_avisos.text()
