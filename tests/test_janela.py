import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QLineEdit
from algoritmos.edf import EDF
from algoritmos.rate_monotonic import RateMonotonic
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
    assert j.simulacao.tempo > parado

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

def test_espaco_depois_do_fim_nao_apaga_o_resultado(app):
    j = criar([(2, 4, 4), (2, 4, 4)])
    j.show()
    assert QTest.qWaitForWindowActive(j)
    j.botao_passo.setFocus()
    for _ in range(6):   # a simulação termina após os eventos de conclusão
        QTest.keyClick(QApplication.focusWidget(), Qt.Key_Space)
    assert j.modo is Modo.ENCERRADA
    assert j.rotulo_veredito.text().startswith("ESCALONÁVEL")

@pytest.mark.parametrize("nome", ["botao_iniciar", "botao_passo", "botao_resultado"])
def test_edicao_recusada_ao_clicar_nao_inicia_a_simulacao(app, nome):
    j = criar(BOM)
    j.show()
    assert QTest.qWaitForWindowActive(j)
    j.tabela.edit(j.modelo.index(2, 1))
    editor = j.tabela.findChild(QLineEdit)
    editor.setFocus()
    editor.selectAll()
    QTest.keyClicks(editor, "3.5")
    QTest.mouseClick(getattr(j, nome), Qt.LeftButton)
    assert j.modo is Modo.CADASTRO and j.simulacao is None
    assert j.rotulo_erro.isVisible() and "inteiro" in j.rotulo_erro.text()
    QTest.mouseClick(getattr(j, nome), Qt.LeftButton)   # o segundo clique aceita o valor mantido
    assert j.simulacao is not None and not j.rotulo_erro.isVisible()


def test_passo_pula_intervalo_sem_eventos(app):
    j = criar([(3, 10, 10)])
    j.botao_passo.click()
    assert j.simulacao.tempo == 3
    j.botao_passo.click()
    assert j.simulacao.tempo == 10
    assert j.modo is Modo.ENCERRADA


def test_interface_permite_escolher_rm(app):
    j = criar([(2, 5, 5), (4, 7, 7)], [EDF(), RateMonotonic()])
    j.lista_algoritmos.setCurrentText("Rate Monotonic")
    j.botao_resultado.click()
    esperar(lambda: j.modo is Modo.ENCERRADA)
    assert j.rotulo_veredito.text().startswith("NÃO ESCALONÁVEL por Rate Monotonic")
    assert "t = 7" in j.rotulo_veredito.text()

def test_importar_arquivo_substitui_as_tarefas(app, tmp_path):
    arquivo = tmp_path / "conjunto.txt"
    arquivo.write_text("2 5\n4 7\n")
    j = criar(BOM)
    assert j.importar(str(arquivo))
    assert [(t.execucao, t.periodo, t.deadline, t.primeira_chegada) for t in j.modelo.tarefas()] == [
        (2, 5, 5, 0), (4, 7, 7, 0)]
    assert "97,1%" in j.rotulo_utilizacao.text() and j.botao_iniciar.isEnabled()

def test_importar_arquivo_invalido_mantem_as_tarefas(app, tmp_path):
    arquivo = tmp_path / "ruim.txt"
    arquivo.write_text("2 5\nx 7\n")
    j = criar(BOM)
    j.show()
    assert not j.importar(str(arquivo))
    assert len(j.modelo.tarefas()) == 3
    assert j.rotulo_erro.isVisible() and "linha 2" in j.rotulo_erro.text().lower()
    j.botao_resultado.click()   # o erro de importação não segura o próximo clique
    assert j.simulacao is not None

def test_importar_so_no_cadastro(app):
    j = criar(BOM)
    assert j.botao_importar.isEnabled()
    j.botao_passo.click()
    assert not j.botao_importar.isEnabled()
