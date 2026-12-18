"""Janela principal: cadastro à esquerda, simulação à direita."""

from enum import Enum, auto
from fractions import Fraction
from math import ceil, floor
from time import perf_counter

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QAbstractItemView, QComboBox, QFileDialog, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QMainWindow,
    QPushButton, QSlider, QTableView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from interface.grafico import Grafico
from interface.tabela_tarefas import ModeloTarefas
from simulador.algoritmo import Algoritmo
from simulador.importacao import ler_arquivo
from simulador.modelo import utilizacao
from simulador.motor import Estado, Simulacao

BLOCO_DE_CALCULO = 0.030  # segundos entre um redesenho e outro em "Ver resultado"

ESTILO_VEREDITO = "padding: 10px; border-radius: 6px; border: 1px solid {1}; {0}"
NEUTRO = ESTILO_VEREDITO.format("", "palette(mid)")
VERDE = ESTILO_VEREDITO.format("background: #d9f2df; color: #0c4a1c;", "#2c8a45")
VERMELHO = ESTILO_VEREDITO.format("background: #fde0dd; color: #7a130b;", "#c4342a")


class Modo(Enum):
    CADASTRO = auto()
    PAUSADA = auto()
    ANIMANDO = auto()
    CALCULANDO = auto()
    ENCERRADA = auto()


def formatar_utilizacao(u: Fraction) -> str:
    """Porcentagem com até uma casa, sem mostrar 100% para um valor que não é 100%."""
    decimos = round(u * 1000)
    if decimos == 1000 and u != 1:
        decimos = floor(u * 1000) if u < 1 else ceil(u * 1000)
    inteiro, decimo = divmod(decimos, 10)
    return f"{inteiro},{decimo}%" if decimo else f"{inteiro}%"


class Janela(QMainWindow):
    def __init__(self, algoritmos: list[Algoritmo], avisos: list[str]):
        super().__init__()
        self.setWindowTitle("Simulador de escalonamento de tempo real")
        self.simulacao: Simulacao | None = None
        self.modo = Modo.CADASTRO
        self._avisos = list(avisos)
        self._recusa_pendente = False

        self.modelo = ModeloTarefas(self)
        self.grafico = Grafico()
        self._montar(algoritmos)

        self._relogio_animacao = QTimer(self)
        self._relogio_animacao.timeout.connect(self._avancar)
        self._relogio_calculo = QTimer(self)
        self._relogio_calculo.timeout.connect(self._calcular_bloco)

        self.modelo.alteradas.connect(self._tarefas_alteradas)
        self.modelo.erro.connect(self._mostrar_erro)
        self.tabela.selectionModel().selectionChanged.connect(lambda *_: self._atualizar_controles())
        self.botao_adicionar.clicked.connect(self._adicionar)
        self.botao_importar.clicked.connect(self._escolher_arquivo)
        self.botao_remover.clicked.connect(lambda: self.modelo.remover(self.tabela.currentIndex().row()))
        self.botao_iniciar.clicked.connect(self._alternar_animacao)
        self.botao_passo.clicked.connect(self._dar_passo)
        self.botao_reiniciar.clicked.connect(self._reiniciar)
        self.botao_resultado.clicked.connect(self._alternar_calculo)
        self.velocidade.valueChanged.connect(self._mudar_velocidade)

        self._mudar_velocidade(self.velocidade.value())
        self._tarefas_alteradas()
        self._atualizar_tudo()
        self.rotulo_avisos.setText("\n".join(self._avisos))

    # Montagem

    def _montar(self, algoritmos: list[Algoritmo]) -> None:
        self.tabela = QTableView()
        self.tabela.setModel(self.modelo)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.verticalHeader().hide()
        self.botao_adicionar = QPushButton("Adicionar")
        self.botao_remover = QPushButton("Remover")
        self.botao_importar = QPushButton("Importar .txt")
        self.botao_importar.setToolTip(
            "Substitui as tarefas pelas de um arquivo com uma tarefa por linha: C T")

        self.lista_algoritmos = QComboBox()
        for algoritmo in algoritmos:
            self.lista_algoritmos.addItem(algoritmo.nome, algoritmo)
        self.lista_algoritmos.setCurrentIndex(max(0, self.lista_algoritmos.findText("EDF")))

        self.rotulo_utilizacao = QLabel()
        self.rotulo_veredito = QLabel()
        self.rotulo_avisos = QLabel()
        self.rotulo_erro = QLabel()
        self.rotulo_erro.setStyleSheet(VERMELHO)
        self.rotulo_erro.hide()
        for rotulo in (
            self.rotulo_utilizacao, self.rotulo_veredito, self.rotulo_avisos, self.rotulo_erro,
        ):
            rotulo.setTextFormat(Qt.PlainText)
            rotulo.setWordWrap(True)

        self.botao_iniciar = QPushButton("Iniciar")
        self.botao_passo = QPushButton("Passo")
        self.botao_passo.setToolTip("Avançar até o próximo evento")
        self.botao_reiniciar = QPushButton("Reiniciar")
        self.botao_resultado = QPushButton("Ver resultado")
        self.velocidade = QSlider(Qt.Horizontal)
        self.velocidade.setRange(1, 20)
        self.velocidade.setValue(2)
        self.velocidade.setMaximumWidth(160)
        self.velocidade.setAccessibleName("Velocidade")
        self.rotulo_velocidade = QLabel()
        self.rotulo_tempo = QLabel()

        self.tabela_fila = QTableWidget(0, 3)
        self.tabela_fila.setHorizontalHeaderLabels(["Job", "Resta", "Deadline"])
        self.tabela_fila.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela_fila.verticalHeader().hide()
        self.tabela_fila.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela_fila.setSelectionMode(QAbstractItemView.NoSelection)
        self.tabela_fila.setFocusPolicy(Qt.NoFocus)

        grupo_tarefas = QGroupBox("Tarefas")
        coluna = QVBoxLayout(grupo_tarefas)
        coluna.addWidget(self.tabela)
        coluna.addWidget(self.rotulo_erro)
        coluna.addLayout(self._linha(self.botao_adicionar, self.botao_remover, self.botao_importar))

        esquerda = QWidget()
        esquerda.setFixedWidth(330)
        coluna = QVBoxLayout(esquerda)
        coluna.setContentsMargins(0, 0, 0, 0)
        coluna.addWidget(grupo_tarefas, 1)
        linha = self._linha(QLabel("Algoritmo:"))
        linha.addWidget(self.lista_algoritmos, 1)
        coluna.addLayout(linha)
        coluna.addWidget(self.rotulo_utilizacao)
        coluna.addWidget(self.rotulo_veredito)
        coluna.addWidget(self.rotulo_avisos)

        grupo_fila = QGroupBox("Fila de prontos (▶ executa agora)")
        QVBoxLayout(grupo_fila).addWidget(self.tabela_fila)

        controles = self._linha(
            self.botao_iniciar, self.botao_passo, self.botao_reiniciar, self.botao_resultado)
        controles.addStretch()
        controles.addWidget(self.rotulo_velocidade)
        controles.addWidget(self.velocidade)

        direita = QVBoxLayout()
        direita.addLayout(controles)
        direita.addWidget(self.rotulo_tempo)
        direita.addWidget(self.grafico, 3)
        direita.addWidget(grupo_fila, 1)

        centro = QWidget()
        geral = QHBoxLayout(centro)
        geral.addWidget(esquerda)
        geral.addLayout(direita, 1)
        self.setCentralWidget(centro)
        self.resize(1120, 680)

    @staticmethod
    def _linha(*widgets) -> QHBoxLayout:
        linha = QHBoxLayout()
        for widget in widgets:
            linha.addWidget(widget)
        return linha

    # Ações

    def _adicionar(self) -> None:
        self.modelo.adicionar()
        self.tabela.selectRow(self.modelo.rowCount() - 1)

    def _escolher_arquivo(self) -> None:
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Importar tarefas", "", "Arquivos de texto (*.txt);;Todos os arquivos (*)")
        if caminho:
            self.importar(caminho)

    def importar(self, caminho: str) -> bool:
        """Substitui as tarefas pelas do arquivo. Com erro, mantém as atuais e avisa."""
        try:
            tarefas = ler_arquivo(caminho)
        except ValueError as e:
            self._mostrar_erro(f"{e} Nada foi importado.", recusa=False)
            return False
        self.modelo.substituir(tarefas)
        return True

    def _tarefas_alteradas(self) -> None:
        self._limpar_erro()
        u = utilizacao(self.modelo.tarefas())
        excesso = " (acima de 100%)" if u > 1 else ""
        self.rotulo_utilizacao.setText(f"Utilização: {formatar_utilizacao(u)}{excesso}")
        self._atualizar_controles()

    def _mostrar_erro(self, mensagem: str, recusa: bool = True) -> None:
        """Mostra o erro. Se veio de uma edição recusada, segura o próximo clique de simular."""
        if recusa:
            self._recusa_pendente = True
            mensagem += " O valor anterior foi mantido."
        self.rotulo_erro.setText(mensagem)
        self.rotulo_erro.show()

    def _limpar_erro(self) -> None:
        self._recusa_pendente = False
        self.rotulo_erro.hide()

    def _mudar_velocidade(self, eventos: int) -> None:
        self.rotulo_velocidade.setText(f"Velocidade: {eventos} eventos/s")
        self._relogio_animacao.setInterval(1000 // eventos)

    def _preparar(self) -> bool:
        """Cria a simulação, se preciso. Devolve False se ela não deve começar agora.

        Clicar em um botão fecha a célula em edição. Se o valor for recusado,
        esse mesmo clique não pode simular o valor antigo: o usuário leria o
        veredito como se fosse do valor que digitou.
        """
        if self.simulacao is None:
            if self._recusa_pendente:
                self._recusa_pendente = False
                return False
            self._limpar_erro()
            self.simulacao = Simulacao(self.modelo.tarefas(), self.lista_algoritmos.currentData())
            self.grafico.mostrar(self.simulacao)
        return True

    def _alternar_animacao(self) -> None:
        if self._preparar():
            self._mudar_modo(Modo.PAUSADA if self.modo is Modo.ANIMANDO else Modo.ANIMANDO)

    def _alternar_calculo(self) -> None:
        if self._preparar():
            self._mudar_modo(Modo.PAUSADA if self.modo is Modo.CALCULANDO else Modo.CALCULANDO)

    def _dar_passo(self) -> None:
        if self._preparar():
            self.simulacao.passo()
            self._mudar_modo(Modo.PAUSADA)

    def _reiniciar(self) -> None:
        self.simulacao = None
        self.grafico.mostrar(None)
        self._mudar_modo(Modo.CADASTRO)

    def _avancar(self) -> None:
        self.simulacao.passo()
        self._mudar_modo(Modo.ANIMANDO)

    def _calcular_bloco(self) -> None:
        limite = perf_counter() + BLOCO_DE_CALCULO
        while self.simulacao.estado is Estado.EM_ANDAMENTO and perf_counter() < limite:
            self.simulacao.passo()
        self._mudar_modo(Modo.CALCULANDO)

    def _mudar_modo(self, modo: Modo) -> None:
        """Entra no modo pedido, ou em ENCERRADA se a simulação já terminou."""
        if self.simulacao and self.simulacao.estado is not Estado.EM_ANDAMENTO:
            modo = Modo.ENCERRADA
            # Ao desligar o botão em foco, o Qt focaria Reiniciar, e mais um
            # Espaço apagaria o resultado.
            self.grafico.setFocus()
        self.modo = modo
        for relogio, modo_ativo in (
            (self._relogio_animacao, Modo.ANIMANDO), (self._relogio_calculo, Modo.CALCULANDO),
        ):
            if modo is not modo_ativo:
                relogio.stop()
            elif not relogio.isActive():
                relogio.start()
        self._atualizar_tudo()

    # Exibição

    def _atualizar_tudo(self) -> None:
        self._atualizar_controles()
        self._atualizar_fila()
        self._atualizar_veredito()
        s = self.simulacao
        self.rotulo_tempo.setText(f"Tempo {s.tempo} de {s.fim_previsto}" if s else "Tempo 0")
        self.grafico.atualizar()

    def _atualizar_controles(self) -> None:
        modo = self.modo
        cadastro = modo is Modo.CADASTRO
        pronto = bool(self.modelo.rowCount()) and self.lista_algoritmos.count() > 0
        parado = modo is Modo.PAUSADA or (cadastro and pronto)
        self.modelo.travado = not cadastro
        self.lista_algoritmos.setEnabled(cadastro and self.lista_algoritmos.count() > 0)
        self.botao_adicionar.setEnabled(cadastro)
        self.botao_importar.setEnabled(cadastro)
        self.botao_remover.setEnabled(cadastro and self.tabela.selectionModel().hasSelection())
        self.botao_iniciar.setEnabled(parado or modo is Modo.ANIMANDO)
        self.botao_iniciar.setText(
            {Modo.CADASTRO: "Iniciar", Modo.ANIMANDO: "Pausar"}.get(modo, "Continuar"))
        self.botao_passo.setEnabled(parado or modo is Modo.ANIMANDO)
        self.botao_reiniciar.setEnabled(not cadastro)
        self.botao_resultado.setEnabled(parado or modo in (Modo.ANIMANDO, Modo.CALCULANDO))
        self.botao_resultado.setText("Interromper" if modo is Modo.CALCULANDO else "Ver resultado")

    def _atualizar_fila(self) -> None:
        s = self.simulacao
        prontos = s.prontos if s else []
        self.tabela_fila.setRowCount(len(prontos))
        for linha, job in enumerate(prontos):
            marca = "▶ " if job is s.escolhido else ""
            textos = (f"{marca}{job.tarefa.nome}.{job.numero}", job.restante, job.deadline_absoluto)
            for coluna, texto in enumerate(textos):
                self.tabela_fila.setItem(linha, coluna, QTableWidgetItem(str(texto)))

    def _atualizar_veredito(self) -> None:
        s = self.simulacao
        estilo, texto = NEUTRO, "Sem veredito ainda"
        if s and s.estado is Estado.ESCALONAVEL:
            estilo = VERDE
            texto = (f"ESCALONÁVEL por {s.algoritmo.nome}\n"
                     f"Simulado de 0 a {s.tempo} sem perder deadline")
        elif s and s.estado is Estado.NAO_ESCALONAVEL:
            estilo = VERMELHO
            texto = "\n".join([f"NÃO ESCALONÁVEL por {s.algoritmo.nome}"] + [
                f"Job {p.numero} de {p.tarefa.nome} perdeu o deadline em t = {p.instante}, "
                f"faltando {p.restante} de execução" for p in s.perdas])
        elif s and s.estado is Estado.ERRO:
            texto = f"SEM VEREDITO\n{s.erro}"
        self.rotulo_veredito.setStyleSheet(estilo)
        self.rotulo_veredito.setText(texto)
