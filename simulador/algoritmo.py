"""Contrato que todo algoritmo de escalonamento segue."""

from abc import ABC, abstractmethod

from simulador.modelo import Job


class Algoritmo(ABC):
    """Para criar um algoritmo, herde desta classe em um arquivo de `algoritmos/`.

    A escolha deve depender só dos argumentos e de diferenças de tempo, sem
    guardar nada entre chamadas: o veredito "escalonável" depende disso.
    """

    nome: str = ""

    @abstractmethod
    def escolher(self, prontos: list[Job], tempo: int, em_execucao: Job | None) -> Job | None:
        """Devolve o job de `prontos` que executa agora, ou None para deixar a CPU ociosa.

        `prontos` nunca está vazia e segue a ordem de cadastro das tarefas.
        `em_execucao` é o job que executou na unidade anterior e não terminou.
        """
