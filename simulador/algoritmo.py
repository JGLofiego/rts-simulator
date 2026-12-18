"""Contrato que todo algoritmo de escalonamento segue."""

from abc import ABC, abstractmethod

from simulador.modelo import Job


class Algoritmo(ABC):
    """Para criar um algoritmo, herde desta classe em um arquivo de `algoritmos/`.

    A escolha é feita nos eventos, não a cada unidade de tempo. Deve depender
    só dos argumentos e de diferenças de tempo, sem guardar estado próprio.
    A prioridade não pode mudar entre eventos (como acontece no EDF e no RM).
    Essas condições também sustentam o veredito por repetição de estado.
    """

    nome: str = ""

    @abstractmethod
    def escolher(self, prontos: list[Job], tempo: int, em_execucao: Job | None) -> Job | None:
        """Devolve o job de `prontos` que executa agora, ou None para deixar a CPU ociosa.

        `prontos` nunca está vazia e segue a ordem de cadastro das tarefas.
        `em_execucao` é o job que executou no intervalo anterior e não terminou.
        """
