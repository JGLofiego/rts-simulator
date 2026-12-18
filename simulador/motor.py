"""Motor da simulação: avança diretamente entre eventos e dá o veredito."""

from dataclasses import dataclass
from enum import Enum, auto

from simulador.algoritmo import Algoritmo
from simulador.modelo import Job, Tarefa, hiperperiodo


# Sem limite, um hiperperíodo enorme esgotaria a memória.
LIMITE_TRECHOS = 200_000


class Estado(Enum):
    EM_ANDAMENTO = auto()
    ESCALONAVEL = auto()
    NAO_ESCALONAVEL = auto()
    ERRO = auto()


@dataclass(frozen=True)
class Perda:
    tarefa: Tarefa
    numero: int
    instante: int
    restante: int


@dataclass(slots=True)
class Trecho:
    """Execução contínua de um job, de `inicio` até `fim`."""

    indice_tarefa: int
    numero: int
    inicio: int
    fim: int


class Simulacao:
    def __init__(self, tarefas: list[Tarefa], algoritmo: Algoritmo):
        if not tarefas:
            raise ValueError("Cadastre pelo menos uma tarefa.")
        if len({t.nome for t in tarefas}) != len(tarefas):
            raise ValueError("Há tarefas com o mesmo nome.")
        self.tarefas = list(tarefas)
        self.algoritmo = algoritmo
        self.tempo = 0
        self.estado = Estado.EM_ANDAMENTO
        self.perdas: list[Perda] = []
        self.erro: str | None = None
        self.trechos: list[Trecho] = []
        self.inicio_historico = 0
        self.escolhido: Job | None = None
        self.em_execucao: Job | None = None
        # Como D <= T, cada tarefa tem no máximo um job pendente.
        self._pendentes: list[Job | None] = [None] * len(self.tarefas)
        self._hiperperiodo = hiperperiodo(self.tarefas)
        self._ultima_estreia = max(t.primeira_chegada for t in self.tarefas)
        self._estados_vistos: set = set()
        self.fim_previsto = self._ultima_estreia + self._hiperperiodo
        self._abrir_instante()

    @property
    def prontos(self) -> list[Job]:
        return [job for job in self._pendentes if job is not None]

    def passo(self) -> None:
        """Executa até o próximo evento, sem visitar os instantes intermediários."""
        if self.estado is not Estado.EM_ANDAMENTO:
            return

        try:
            proximo = self._proximo_evento()
        except Exception as e:
            self._falhar(f"{type(e).__name__}: {e}")
            return
        duracao = proximo - self.tempo
        job = self.escolhido
        if job is not None:
            indice = self._pendentes.index(job)
            job._restante -= duracao
            self._registrar(indice, job.numero, proximo)
            # Uma conclusão exatamente no deadline é válida. Removemos o job
            # antes de verificar os prazos no novo instante.
            if job.restante == 0:
                self._pendentes[indice] = None
                job = None
        self.em_execucao = job
        self.tempo = proximo
        self._abrir_instante()

    def _proximo_evento(self) -> int:
        """Menor instante futuro de chegada, conclusão, deadline ou troca de prioridade."""
        chegadas = []
        for tarefa in self.tarefas:
            offset = tarefa.primeira_chegada
            if self.tempo < offset:
                chegadas.append(offset)
            else:
                numero = (self.tempo - offset) // tarefa.periodo + 1
                chegadas.append(offset + numero * tarefa.periodo)

        proximo = min(chegadas)
        for job in self.prontos:
            proximo = min(proximo, job.deadline_absoluto)
        if self.escolhido is not None:
            proximo = min(proximo, self.tempo + self.escolhido.restante)
        # O LLF pode mudar de prioridade mesmo sem chegada ou conclusão.
        evento_algoritmo = self.algoritmo.proximo_evento(self.prontos, self.tempo, self.escolhido)
        if evento_algoritmo is not None:
            if type(evento_algoritmo) is not int or evento_algoritmo <= self.tempo:
                raise ValueError("o próximo evento do algoritmo deve ser um inteiro futuro.")
            proximo = min(proximo, evento_algoritmo)
        return proximo

    def _abrir_instante(self) -> None:
        self.escolhido = None
        self.perdas = [
            Perda(job.tarefa, job.numero, self.tempo, job.restante)
            for job in self.prontos
            if job.deadline_absoluto <= self.tempo
        ]
        if self.perdas:
            self.estado = Estado.NAO_ESCALONAVEL
        elif self._estado_se_repetiu():
            self.estado = Estado.ESCALONAVEL
        else:
            self._liberar_jobs()
            self._escolher()

    def _estado_se_repetiu(self) -> bool:
        """Compara o estado nos instantes em que o padrão de chegadas recomeça.

        Se o estado já ocorreu em um deles, tudo se repete dali em diante e
        nenhum deadline será perdido.
        """
        desde = self.tempo - self._ultima_estreia
        if desde < 0 or desde % self._hiperperiodo:
            return False
        estado = (
            tuple(job.restante if job else 0 for job in self._pendentes),
            self._pendentes.index(self.em_execucao) if self.em_execucao else None,
        )
        if estado in self._estados_vistos:
            return True
        self._estados_vistos.add(estado)
        if self.tempo == self.fim_previsto:
            self.fim_previsto += self._hiperperiodo
        return False

    def _liberar_jobs(self) -> None:
        for i, tarefa in enumerate(self.tarefas):
            desde = self.tempo - tarefa.primeira_chegada
            if desde >= 0 and desde % tarefa.periodo == 0:
                self._pendentes[i] = Job(tarefa, desde // tarefa.periodo + 1)

    def _escolher(self) -> None:
        prontos = self.prontos
        if not prontos:
            return
        try:
            # Uma cópia, para que o algoritmo não altere a lista do motor.
            escolhido = self.algoritmo.escolher(list(prontos), self.tempo, self.em_execucao)
        except Exception as e:
            self._falhar(f"{type(e).__name__}: {e}")
            return
        if escolhido is not None and not any(escolhido is job for job in prontos):
            self._falhar("a escolha não é um dos jobs prontos.")
            return
        self.escolhido = escolhido

    def _falhar(self, motivo: str) -> None:
        self.estado = Estado.ERRO
        self.erro = f"O algoritmo {self.algoritmo.nome} falhou em t = {self.tempo}: {motivo}"

    def _registrar(self, indice: int, numero: int, fim: int) -> None:
        ultimo = self.trechos[-1] if self.trechos else None
        if ultimo and (ultimo.indice_tarefa, ultimo.numero, ultimo.fim) == (indice, numero, self.tempo):
            ultimo.fim = fim
        else:
            self.trechos.append(Trecho(indice, numero, self.tempo, fim))
            if len(self.trechos) > LIMITE_TRECHOS:
                del self.trechos[: len(self.trechos) // 2]
                self.inicio_historico = self.trechos[0].inicio
