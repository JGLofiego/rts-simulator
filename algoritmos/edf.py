from simulador.algoritmo import Algoritmo


class EDF(Algoritmo):
    """Earliest Deadline First: executa o job com o deadline absoluto mais próximo."""

    nome = "EDF"

    def escolher(self, prontos, tempo, em_execucao):
        # No empate, False vem antes de True: o job em execução continua.
        return min(prontos, key=lambda job: (job.deadline_absoluto, job is not em_execucao))
