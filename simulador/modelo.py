"""Tarefas periódicas e os jobs que elas geram."""

from dataclasses import dataclass
from fractions import Fraction
from math import lcm


@dataclass(frozen=True)
class Tarefa:
    """Tarefa periódica. Sem deadline informado, ele é igual ao período."""

    nome: str
    execucao: int
    periodo: int
    deadline: int | None = None
    primeira_chegada: int = 0

    def __post_init__(self):
        if self.deadline is None:
            object.__setattr__(self, "deadline", self.periodo)
        if not self.nome.strip():
            raise ValueError("O nome não pode ficar vazio.")
        for rotulo, valor, minimo in (
            ("A execução (C)", self.execucao, 1),
            ("O período (T)", self.periodo, 1),
            ("O deadline (D)", self.deadline, 1),
            ("A primeira chegada (O)", self.primeira_chegada, 0),
        ):
            if not isinstance(valor, int) or valor < minimo:
                raise ValueError(f"{rotulo} deve ser um inteiro maior ou igual a {minimo}.")
        if self.deadline > self.periodo:
            raise ValueError("O deadline (D) não pode ser maior que o período (T).")


class Job:
    """Uma ativação de uma tarefa. Só o motor altera a execução restante."""

    def __init__(self, tarefa: Tarefa, numero: int):
        self._tarefa = tarefa
        self._numero = numero
        self._chegada = tarefa.primeira_chegada + (numero - 1) * tarefa.periodo
        self._restante = tarefa.execucao

    @property
    def tarefa(self) -> Tarefa:
        return self._tarefa

    @property
    def numero(self) -> int:
        return self._numero

    @property
    def chegada(self) -> int:
        return self._chegada

    @property
    def deadline_absoluto(self) -> int:
        return self._chegada + self._tarefa.deadline

    @property
    def restante(self) -> int:
        return self._restante


def utilizacao(tarefas: list[Tarefa]) -> Fraction:
    return sum((Fraction(t.execucao, t.periodo) for t in tarefas), Fraction(0))


def hiperperiodo(tarefas: list[Tarefa]) -> int:
    return lcm(*(t.periodo for t in tarefas))
