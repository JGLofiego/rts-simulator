from simulador.algoritmo import Algoritmo


class RateMonotonic(Algoritmo):
    """Rate Monotonic: menor período significa maior prioridade fixa."""

    nome = "Rate Monotonic"

    def escolher(self, prontos, tempo, em_execucao):
        # Em períodos iguais, mantém uma prioridade fixa pela ordem de cadastro.
        return min(prontos, key=lambda job: job.tarefa.periodo)
