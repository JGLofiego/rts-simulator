"""Modelo da tabela de cadastro de tarefas."""

from dataclasses import replace

from PyQt5.QtCore import QAbstractTableModel, QModelIndex, Qt, pyqtSignal

from simulador.modelo import Tarefa

NOME, EXECUCAO, PERIODO, DEADLINE, PRIMEIRA_CHEGADA = range(5)

# (cabeçalho, dica, campo de Tarefa)
COLUNAS = [
    ("Nome", "Nome da tarefa", "nome"),
    ("C", "Tempo de execução", "execucao"),
    ("T", "Período", "periodo"),
    ("D", "Deadline relativo", "deadline"),
    ("O", "Primeira chegada", "primeira_chegada"),
]


class ModeloTarefas(QAbstractTableModel):
    alteradas = pyqtSignal()
    erro = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.travado = False
        self._tarefas: list[Tarefa] = []
        self._deadline_editado: list[bool] = []

    def tarefas(self) -> list[Tarefa]:
        return list(self._tarefas)

    def adicionar(self) -> None:
        if self.travado:
            return
        usados = {t.nome for t in self._tarefas}
        numero = 1
        while f"T{numero}" in usados:
            numero += 1
        linha = len(self._tarefas)
        self.beginInsertRows(QModelIndex(), linha, linha)
        self._tarefas.append(Tarefa(f"T{numero}", 1, 5))
        self._deadline_editado.append(False)
        self.endInsertRows()
        self.alteradas.emit()

    def substituir(self, tarefas: list[Tarefa]) -> None:
        """Troca todas as tarefas. O deadline de cada uma volta a acompanhar o período."""
        if self.travado:
            return
        self.beginResetModel()
        self._tarefas = list(tarefas)
        self._deadline_editado = [False] * len(tarefas)
        self.endResetModel()
        self.alteradas.emit()

    def remover(self, linha: int) -> None:
        if self.travado or not 0 <= linha < len(self._tarefas):
            return
        self.beginRemoveRows(QModelIndex(), linha, linha)
        del self._tarefas[linha]
        del self._deadline_editado[linha]
        self.endRemoveRows()
        self.alteradas.emit()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._tarefas)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(COLUNAS)

    def headerData(self, secao, orientacao, papel=Qt.DisplayRole):
        if orientacao != Qt.Horizontal:
            return None
        if papel == Qt.DisplayRole:
            return COLUNAS[secao][0]
        if papel == Qt.ToolTipRole:
            return COLUNAS[secao][1]
        return None

    def data(self, indice, papel=Qt.DisplayRole):
        if not indice.isValid() or papel not in (Qt.DisplayRole, Qt.EditRole):
            return None
        # Sempre texto: com um int, o Qt usaria um editor com limite de valor.
        return str(getattr(self._tarefas[indice.row()], COLUNAS[indice.column()][2]))

    def flags(self, indice):
        padrao = super().flags(indice)
        return padrao if self.travado else padrao | Qt.ItemIsEditable

    def setData(self, indice, valor, papel=Qt.EditRole):
        if self.travado or not indice.isValid() or papel != Qt.EditRole:
            return False
        linha, coluna = indice.row(), indice.column()
        texto = str(valor).strip()
        if texto == self.data(indice):
            return True
        try:
            nova = self._editar(linha, coluna, texto)
        except ValueError as e:
            self.erro.emit(str(e))
            return False
        self._tarefas[linha] = nova
        if coluna == DEADLINE:
            self._deadline_editado[linha] = True
        self.dataChanged.emit(self.index(linha, 0), self.index(linha, len(COLUNAS) - 1))
        self.alteradas.emit()
        return True

    def _editar(self, linha: int, coluna: int, texto: str) -> Tarefa:
        atual = self._tarefas[linha]
        if coluna == NOME:
            if any(t.nome == texto for i, t in enumerate(self._tarefas) if i != linha):
                raise ValueError(f"Já existe uma tarefa chamada {texto}.")
            return replace(atual, nome=texto)
        try:
            numero = int(texto)
        except ValueError:
            raise ValueError(f"{COLUNAS[coluna][1]}: digite um número inteiro.") from None
        mudancas = {COLUNAS[coluna][2]: numero}
        if coluna == PERIODO and not self._deadline_editado[linha]:
            mudancas["deadline"] = None
        return replace(atual, **mudancas)
