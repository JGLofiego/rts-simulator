"""Gráfico de Gantt da simulação."""

from bisect import bisect_left, bisect_right

from PyQt5.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QPainter, QPalette, QPen, QPolygonF
from PyQt5.QtWidgets import QAbstractScrollArea, QFrame

from simulador.modelo import Tarefa
from simulador.motor import Estado, Simulacao, Trecho

# Nenhuma é vermelha: vermelho é reservado para deadlines.
CORES = [QColor(c) for c in (
    "#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#8a7a6d",
)]

UNIDADE = 28
LINHA = 48
BARRA = 22
MARGEM_ESQUERDA = 72
MARGEM_TOPO = 12
ALTURA_EIXO = 24
ALTURA_LEGENDA = 24


def trechos_visiveis(trechos: list[Trecho], inicio: int, fim: int) -> list[Trecho]:
    """Trechos que cruzam [inicio, fim). Estão em ordem e não se sobrepõem."""
    primeiro = bisect_right(trechos, inicio, key=lambda t: t.fim)
    ultimo = bisect_left(trechos, fim, key=lambda t: t.inicio)
    return trechos[primeiro:ultimo]


def marcos_visiveis(tarefa: Tarefa, inicio: int, fim: int) -> tuple[list[int], list[int]]:
    """Chegadas e deadlines da tarefa em [inicio, fim]."""
    def instantes(primeiro: int) -> list[int]:
        pulados = max(0, -((primeiro - inicio) // tarefa.periodo))
        return list(range(primeiro + pulados * tarefa.periodo, fim + 1, tarefa.periodo))

    chegada = tarefa.primeira_chegada
    return instantes(chegada), instantes(chegada + tarefa.deadline)


class Grafico(QAbstractScrollArea):
    """A barra horizontal rola em unidades de tempo, e a vertical, em pixels."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._simulacao: Simulacao | None = None
        self.setFrameShape(QFrame.StyledPanel)
        self.viewport().setBackgroundRole(QPalette.Base)
        self.viewport().setAutoFillBackground(True)

    def sizeHint(self):
        return QSize(700, 320)

    def mostrar(self, simulacao: Simulacao | None) -> None:
        self._simulacao = simulacao
        self._ajustar_barras()
        self.horizontalScrollBar().setValue(self.horizontalScrollBar().maximum())
        self.viewport().update()

    def atualizar(self) -> None:
        """Redesenha e acompanha o tempo, se o usuário não rolou para trás."""
        barra = self.horizontalScrollBar()
        no_fim = barra.value() == barra.maximum()
        self._ajustar_barras()
        if no_fim:
            barra.setValue(barra.maximum())
        self.viewport().update()

    def retangulo_unidade(self, indice_tarefa: int, t: int) -> QRect:
        return QRect(self._x(t), self._base(indice_tarefa) - BARRA, UNIDADE, BARRA)

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self.atualizar()

    def _unidades_na_tela(self) -> int:
        return max(1, (self.viewport().width() - MARGEM_ESQUERDA) // UNIDADE)

    def _area_das_linhas(self) -> int:
        return self.viewport().height() - ALTURA_EIXO - ALTURA_LEGENDA

    def _ajustar_barras(self) -> None:
        s = self._simulacao
        cabem = self._unidades_na_tela()
        ultimo = max(0, s.tempo + 1 - cabem) if s else 0
        self.horizontalScrollBar().setPageStep(cabem)
        self.horizontalScrollBar().setRange(
            min(s.inicio_historico, ultimo) if s else 0, ultimo)
        altura = MARGEM_TOPO + len(s.tarefas) * LINHA if s else 0
        self.verticalScrollBar().setPageStep(max(1, self._area_das_linhas()))
        self.verticalScrollBar().setSingleStep(LINHA)
        self.verticalScrollBar().setRange(0, max(0, altura - self._area_das_linhas()))

    def _x(self, t: int) -> int:
        return MARGEM_ESQUERDA + (t - self.horizontalScrollBar().value()) * UNIDADE

    def _base(self, indice: int) -> int:
        return MARGEM_TOPO + (indice + 1) * LINHA - 8 - self.verticalScrollBar().value()

    def paintEvent(self, evento):
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.Antialiasing)
        area = self.viewport().rect()
        texto = self.palette().color(QPalette.Text)
        s = self._simulacao
        if s is None:
            p.setPen(texto)
            p.drawText(area, Qt.AlignCenter, "O gráfico aparece aqui quando a simulação começar.")
            return

        escuro = self.palette().color(QPalette.Base).lightness() < 128
        vermelho = QColor("#ff6b5e" if escuro else "#c4342a")
        inicio = self.horizontalScrollBar().value()
        fim = inicio + self._unidades_na_tela() + 1
        fundo_linhas = min(self._area_das_linhas(), self._base(len(s.tarefas) - 1) + 8)
        linhas = QRect(0, 0, area.width(), fundo_linhas)
        plano = linhas.adjusted(MARGEM_ESQUERDA - 6, 0, 0, 0)

        p.setClipRect(linhas)
        p.setPen(texto)
        for i, tarefa in enumerate(s.tarefas):
            caixa = QRect(8, self._base(i) - BARRA, MARGEM_ESQUERDA - 20, BARRA)
            nome = p.fontMetrics().elidedText(tarefa.nome, Qt.ElideRight, caixa.width())
            p.drawText(caixa, Qt.AlignLeft | Qt.AlignVCenter, nome)

        p.setClipRect(plano)
        for trecho in trechos_visiveis(s.trechos, inicio, fim):
            a, b = max(trecho.inicio, inicio), min(trecho.fim, fim)
            retangulo = self.retangulo_unidade(trecho.indice_tarefa, a)
            retangulo.setWidth((b - a) * UNIDADE)
            p.fillRect(retangulo.adjusted(1, 0, -1, 0), CORES[trecho.indice_tarefa % len(CORES)])
        for i, tarefa in enumerate(s.tarefas):
            base = self._base(i)
            p.setPen(QPen(self.palette().color(QPalette.Mid), 1))
            p.drawLine(MARGEM_ESQUERDA, base, area.width(), base)
            chegadas, deadlines = marcos_visiveis(tarefa, inicio, fim)
            for t in deadlines:
                self._seta(p, self._x(t) - 3, base - LINHA + 14, base, vermelho)
            for t in chegadas:
                self._seta(p, self._x(t) + 2, base, base - LINHA + 14, texto)

        perdeu = s.estado is Estado.NAO_ESCALONAVEL
        x = self._x(s.tempo)
        p.setPen(QPen(vermelho, 3) if perdeu else QPen(texto, 1, Qt.DashLine))
        p.drawLine(x, 0, x, fundo_linhas)
        for perda in s.perdas:
            y = self._base(s.tarefas.index(perda.tarefa)) - BARRA // 2
            p.setPen(QPen(self.palette().color(QPalette.Base), 7))
            self._xis(p, x, y)
            p.setPen(QPen(vermelho, 3))
            self._xis(p, x, y)

        p.setClipping(False)
        p.setPen(texto)
        passo = 1
        while p.fontMetrics().horizontalAdvance(str(fim)) + 10 > passo * UNIDADE:
            passo += 1
        for t in range(inicio + -inicio % passo, fim, passo):
            p.drawText(QRectF(self._x(t) - 100, fundo_linhas, 200, ALTURA_EIXO), Qt.AlignCenter, str(t))
        self._legenda(p, fundo_linhas + ALTURA_EIXO, texto, vermelho)

    def _legenda(self, p, y, texto, vermelho):
        x = MARGEM_ESQUERDA
        for rotulo, cor, sobe in (("chegada do job", texto, True), ("deadline", vermelho, False)):
            de, ate = (y + 19, y + 5) if sobe else (y + 5, y + 19)
            self._seta(p, x, de, ate, cor)
            p.setPen(texto)
            p.drawText(QRectF(x + 9, y, 300, ALTURA_LEGENDA), Qt.AlignLeft | Qt.AlignVCenter, rotulo)
            x += p.fontMetrics().horizontalAdvance(rotulo) + 34

    @staticmethod
    def _seta(p, x, de, ate, cor):
        p.setPen(QPen(cor, 1.5))
        p.setBrush(cor)
        volta = 6 if ate < de else -6
        p.drawLine(QPointF(x, de), QPointF(x, ate + volta))
        p.drawPolygon(QPolygonF([QPointF(x, ate), QPointF(x - 2.5, ate + volta), QPointF(x + 2.5, ate + volta)]))

    @staticmethod
    def _xis(p, x, y):
        p.drawLine(x - 7, y - 7, x + 7, y + 7)
        p.drawLine(x - 7, y + 7, x + 7, y - 7)
