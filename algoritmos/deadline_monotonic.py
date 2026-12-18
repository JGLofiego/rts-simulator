from simulador.algoritmo import Algoritmo


class DeadlineMonotonic(Algoritmo):
    """Deadline Monotonic: menor deadline relativo, maior prioridade fixa."""

    nome = "Deadline Monotonic"

    def escolher(self, prontos, tempo, em_execucao):
        # Em deadlines iguais, o primeiro na ordem de cadastro tem prioridade.
        return min(prontos, key=lambda job: job.tarefa.deadline)
