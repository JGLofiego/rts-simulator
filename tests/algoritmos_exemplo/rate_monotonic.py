from simulador.algoritmo import Algoritmo


class RateMonotonic(Algoritmo):
    """Rate Monotonic: menor período, maior prioridade."""

    nome = "Rate Monotonic"

    def escolher(self, prontos, tempo, em_execucao):
        return min(prontos, key=lambda job: (job.tarefa.periodo, job is not em_execucao))
