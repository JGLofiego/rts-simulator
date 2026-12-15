"""Abre o simulador de escalonamento."""

import sys
from pathlib import Path

from PyQt5.QtWidgets import QApplication

from interface.janela import Janela
from simulador.carregador import carregar_algoritmos


def main() -> int:
    app = QApplication(sys.argv)
    janela = Janela(*carregar_algoritmos(Path(__file__).parent / "algoritmos"))
    janela.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
