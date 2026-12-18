from simulador.algoritmo import Algoritmo


class LeastLaxityFirst(Algoritmo):
    """Least Laxity First: executa o job com a menor folga."""

    nome = "Least Laxity First (LLF)"

    @staticmethod
    def folga(job, tempo):
        return job.deadline_absoluto - tempo - job.restante

    def escolher(self, prontos, tempo, em_execucao):
        # Em caso de empate, mantém o job em execução. Se não houver,
        # a ordem de cadastro define o desempate.
        return min(prontos, key=lambda job: (self.folga(job, tempo), job is not em_execucao))

    def proximo_evento(self, prontos, tempo, em_execucao):
        if em_execucao is None:
            return None

        folga_atual = self.folga(em_execucao, tempo)
        diferencas = [self.folga(job, tempo) - folga_atual
                      for job in prontos if job is not em_execucao]
        if not diferencas:
            return None

        # A folga de quem executa fica constante; a de quem espera cai.
        # Em tempo inteiro, a troca ocorre quando a folga fica menor
        # (não no empate, pois o job atual continua).
        return tempo + min(diferencas) + 1
