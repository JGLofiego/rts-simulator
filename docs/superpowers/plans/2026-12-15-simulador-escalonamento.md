# Simulador de Escalonamento: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Programa de desktop que anima o escalonamento de tarefas periódicas e diz se o conjunto é escalonável pelo algoritmo escolhido (EDF de fábrica).

**Architecture:** Um motor sem interface avança uma unidade por vez e produz o veredito. Algoritmos são arquivos carregados da pasta `algoritmos/`. A interface PyQt5 só lê o estado do motor e chama `passo()`, tanto na animação quanto em "Ver resultado".

**Tech Stack:** Python 3.10+, PyQt5, pytest (só para os testes).

**Spec:** `docs/superpowers/specs/2026-12-15-simulador-escalonamento-design.md`

## Global Constraints

- Python 3.10 ou mais novo e PyQt5. Nenhuma outra dependência para executar.
- Textos da interface e nomes do domínio no código em português.
- `simulador/` e `algoritmos/` não importam PyQt5.
- Adicionar um algoritmo não exige editar nenhum arquivo existente.
- O veredito vem sempre da simulação, nunca da utilização.
- Testes: `python3 -m pytest`, a partir da raiz do projeto.

## Review Focus

1. Texto inválido na tabela (`abc`, `1.5`, vazio, nome repetido): recusado com mensagem, valor anterior mantido. Task 4.
2. Hiperperíodo enorme (períodos 9973, 9967, 9949): a janela responde e Interromper funciona. Task 6.
3. Algoritmo que altera a lista `prontos` (por exemplo, `prontos.sort()` ou `prontos.clear()`): a simulação não é corrompida. Task 2.
4. Algoritmo que sempre devolve `None`: termina como não escalonável, sem laço infinito. Task 2.
5. Reiniciar e rodar de novo, inclusive após uma perda: resultado idêntico, sem restos da execução anterior. Task 6.

## Arquivos

| Arquivo | Responsabilidade |
|---|---|
| `main.py` | Carrega algoritmos e abre a janela |
| `simulador/modelo.py` | `Tarefa`, `Job`, utilização e hiperperíodo |
| `simulador/motor.py` | `Simulacao`: regras, término e veredito |
| `simulador/algoritmo.py` | Classe base `Algoritmo` |
| `simulador/carregador.py` | Lê a pasta de algoritmos |
| `algoritmos/edf.py` | EDF |
| `interface/tabela_tarefas.py` | Modelo da tabela e validação da edição |
| `interface/grafico.py` | Gráfico de Gantt |
| `interface/janela.py` | Layout A, controles e modos |
| `tests/` | Um arquivo de teste por módulo |

---

### Task 1: Modelo de tarefas e jobs

**Files:**
- Create: `.gitignore`, `simulador/__init__.py`, `simulador/modelo.py`
- Test: `tests/test_modelo.py`

**Interfaces (Produces):**
- `Tarefa(nome: str, execucao: int, periodo: int, deadline: int | None = None, primeira_chegada: int = 0)`: dataclass congelada. `deadline=None` vira `periodo`. Violação das regras lança `ValueError` com mensagem em português.
- `Job(tarefa: Tarefa, numero: int)`: igualdade por identidade. Propriedades só de leitura `tarefa`, `numero`, `chegada`, `deadline_absoluto`, `restante`. O motor altera apenas `_restante`.
- `utilizacao(tarefas: list[Tarefa]) -> Fraction`
- `hiperperiodo(tarefas: list[Tarefa]) -> int`

- [ ] **Step 1: Criar o repositório.** `git init`. O `.gitignore` contém `.superpowers/`, `__pycache__/` e `.pytest_cache/`. Commit de `.gitignore` e `docs/` com a mensagem `docs: design e plano do simulador`.

- [ ] **Step 2: Escrever os testes**

```python
import pytest
from fractions import Fraction
from simulador.modelo import Job, Tarefa, hiperperiodo, utilizacao

def test_padroes():
    t = Tarefa("T1", 1, 4)
    assert (t.deadline, t.primeira_chegada) == (4, 0)

@pytest.mark.parametrize("args", [
    ("", 1, 4), ("  ", 1, 4), ("T", 0, 4), ("T", 1, 0), ("T", 1, 4, 0),
    ("T", 1, 4, 5), ("T", 1, 4, 4, -1), ("T", 1.5, 4),
])
def test_valores_invalidos(args):
    with pytest.raises(ValueError):
        Tarefa(*args)

def test_execucao_maior_que_deadline_e_aceita():
    assert Tarefa("T", 5, 4).execucao == 5

def test_job():
    j = Job(Tarefa("T", 2, 10, 6, 3), 2)
    assert (j.chegada, j.deadline_absoluto, j.restante) == (13, 19, 2)
    with pytest.raises(AttributeError):
        j.restante = 0

def test_utilizacao_e_hiperperiodo():
    ts = [Tarefa("A", 1, 4), Tarefa("B", 2, 5), Tarefa("C", 3, 10)]
    assert utilizacao(ts) == Fraction(19, 20)
    assert hiperperiodo(ts) == 20
```

- [ ] **Step 3: Rodar** `python3 -m pytest tests/test_modelo.py -v`. Esperado: falha, módulo inexistente.
- [ ] **Step 4: Implementar** `simulador/modelo.py` conforme as interfaces.
- [ ] **Step 5: Rodar de novo.** Esperado: tudo passa.
- [ ] **Step 6: Commit** `feat: modelo de tarefas e jobs`.

---

### Task 2: Motor da simulação e EDF

**Files:**
- Create: `simulador/algoritmo.py`, `simulador/motor.py`, `algoritmos/edf.py`
- Test: `tests/test_motor.py`

**Interfaces:**
- Consumes: Task 1.
- Produces, em `algoritmo.py`: `class Algoritmo(ABC)` com `nome: str = ""` e o método abstrato `escolher(self, prontos: list[Job], tempo: int, em_execucao: Job | None) -> Job | None`.
- Produces, em `edf.py`: `class EDF(Algoritmo)`, exatamente como no design.
- Produces, em `motor.py`:
  - `Estado(Enum)`: `EM_ANDAMENTO`, `ESCALONAVEL`, `NAO_ESCALONAVEL`, `ERRO`
  - `Perda(tarefa: Tarefa, numero: int, instante: int, restante: int)`
  - `Trecho(indice_tarefa: int, numero: int, inicio: int, fim: int)`: execução contínua de um job. Unidades seguidas do mesmo job estendem o último trecho. Ociosidade não gera trecho.
  - `Simulacao(tarefas: list[Tarefa], algoritmo: Algoritmo)`: `ValueError` se a lista for vazia ou tiver nomes repetidos. Atributos: `tarefas`, `tempo`, `estado`, `perdas: list[Perda]`, `erro: str | None`, `trechos: list[Trecho]`, `fim_previsto: int`, `prontos: list[Job]` (ordem de cadastro), `escolhido: Job | None`, `em_execucao: Job | None`. Método `passo() -> None`, sem efeito fora de `EM_ANDAMENTO`.

**Ordem interna.** O construtor e o fim de cada `passo()` chamam `_abrir_instante()`, para que a perda em t = 5 apareça já com `tempo == 5`:

```
_abrir_instante():
    perdas = jobs pendentes com deadline_absoluto <= tempo  -> NAO_ESCALONAVEL, retorna
    se tempo >= Omax e (tempo - Omax) % H == 0:
        s = (restante por tarefa, 0 se não há job; índice da tarefa em execução ou None)
        se s já foi visto -> ESCALONAVEL, retorna
        guarda s; se tempo == fim_previsto: fim_previsto += H
    libera os jobs que chegam em tempo
    escolhido = algoritmo.escolher(cópia de prontos, tempo, em_execucao), ou None sem prontos
passo():
    executa escolhido por 1 unidade, atualiza trechos e em_execucao; tempo += 1; _abrir_instante()
```

`fim_previsto` começa em `Omax + H`. `em_execucao` é `None` se o job terminou ou a CPU ficou ociosa. Exceção do algoritmo, ou retorno que não seja `None` nem um dos prontos (comparado por identidade), leva a `ERRO`, com `erro` citando o nome do algoritmo e o motivo.

- [ ] **Step 1: Escrever os testes.** Valores conferidos com um protótipo descartável.

```python
import pytest
from algoritmos.edf import EDF
from simulador.algoritmo import Algoritmo
from simulador.modelo import Tarefa
from simulador.motor import Estado, Simulacao

def rodar(dados, algoritmo=None, limite=10_000):
    ts = [Tarefa(f"T{i}", *d) for i, d in enumerate(dados, 1)]
    s = Simulacao(ts, algoritmo or EDF())
    while s.estado is Estado.EM_ANDAMENTO:
        assert s.tempo < limite
        s.passo()
    return s

def alg(funcao):
    class Teste(Algoritmo):
        nome = "Teste"
        def escolher(self, prontos, tempo, em_execucao):
            return funcao(prontos, tempo, em_execucao)
    return Teste()

@pytest.mark.parametrize("dados, fim", [
    ([(1, 4), (2, 5), (3, 10)], 20),
    ([(2, 4), (2, 4)], 4),
    ([(1, 4), (2, 6, 6, 3)], 15),   # Omax + H
    ([(2, 4), (1, 2, 2, 2)], 10),   # Omax + 2H
])
def test_escalonavel(dados, fim):
    s = rodar(dados)
    assert (s.estado, s.tempo, s.fim_previsto) == (Estado.ESCALONAVEL, fim, fim)

@pytest.mark.parametrize("dados, perda", [
    ([(1, 4), (2, 5), (3, 10, 5)], ("T3", 1, 5, 1)),
    ([(2, 4), (3, 5)], ("T1", 4, 16, 1)),
    ([(5, 4)], ("T1", 1, 4, 1)),
])
def test_nao_escalonavel(dados, perda):
    s = rodar(dados)
    assert s.estado is Estado.NAO_ESCALONAVEL
    assert [(p.tarefa.nome, p.numero, p.instante, p.restante) for p in s.perdas] == [perda]

def test_perdas_simultaneas_sao_todas_informadas():
    assert len(rodar([(4, 4), (1, 4), (1, 4)]).perdas) == 2

def test_trechos():
    s = rodar([(1, 4), (2, 5), (3, 10)])
    assert [(x.indice_tarefa, x.numero, x.inicio, x.fim) for x in s.trechos[:4]] == [
        (0, 1, 0, 1), (1, 1, 1, 3), (2, 1, 3, 4), (0, 2, 4, 5)]

def test_estado_inicial():
    s = Simulacao([Tarefa("A", 1, 4), Tarefa("B", 1, 3)], EDF())
    assert s.tempo == 0
    assert [j.tarefa.nome for j in s.prontos] == ["A", "B"]
    assert s.escolhido.tarefa.nome == "B"

def test_empate_mantem_o_job_em_execucao():
    # B executa em 0-2. Em t=2 chega A, com o mesmo deadline (6), antes no cadastro.
    s = rodar([(1, 4, 4, 2), (3, 6)])
    assert (s.trechos[0].indice_tarefa, s.trechos[0].fim) == (1, 3)

def test_passo_depois_do_fim_nao_faz_nada():
    s = rodar([(2, 4), (2, 4)])
    s.passo()
    assert s.tempo == 4

@pytest.mark.parametrize("tarefas", [[], [Tarefa("A", 1, 2), Tarefa("A", 1, 3)]])
def test_conjunto_invalido(tarefas):
    with pytest.raises(ValueError):
        Simulacao(tarefas, EDF())

def test_algoritmo_que_altera_a_lista():
    def f(prontos, *_):
        job = min(prontos, key=lambda j: j.deadline_absoluto)
        prontos.clear()
        return job
    assert rodar([(2, 4), (2, 4)], alg(f)).estado is Estado.ESCALONAVEL

def test_algoritmo_sempre_ocioso():
    s = rodar([(1, 4)], alg(lambda *_: None))
    assert (s.estado, s.tempo, s.trechos) == (Estado.NAO_ESCALONAVEL, 4, [])

@pytest.mark.parametrize("f", [lambda *_: 1 / 0, lambda *_: "x"])
def test_algoritmo_com_falha(f):
    s = rodar([(1, 4)], alg(f))
    assert s.estado is Estado.ERRO and "Teste" in s.erro
```

- [ ] **Step 2: Rodar** `python3 -m pytest tests/test_motor.py -v`. Esperado: falha de importação.
- [ ] **Step 3: Implementar** `algoritmo.py`, `edf.py` e `motor.py`.
- [ ] **Step 4: Rodar** `python3 -m pytest -v`. Esperado: tudo passa.
- [ ] **Step 5: Commit** `feat: motor da simulação e EDF`.

---

### Task 3: Carregador de algoritmos

**Files:**
- Create: `simulador/carregador.py`, `tests/algoritmos_exemplo/rate_monotonic.py`
- Test: `tests/test_carregador.py`

**Interfaces:**
- Consumes: `Algoritmo`, `Simulacao`.
- Produces: `carregar_algoritmos(pasta: Path) -> tuple[list[Algoritmo], list[str]]`, com instâncias e avisos.

Regras: lê `*.py` em ordem alfabética e pula os que começam com `_`. Só considera subclasses definidas no próprio arquivo (`cls.__module__`). Geram aviso com o nome do arquivo: exceção ao importar ou instanciar, nenhuma subclasse, `nome` vazio e `nome` repetido (fica o primeiro). Pasta inexistente resulta em lista vazia e um aviso.

- [ ] **Step 1: Escrever os testes.** `rate_monotonic.py` define `RateMonotonic`, com `nome = "Rate Monotonic"`, escolhendo o menor `job.tarefa.periodo` e mantendo o job em execução no empate.

```python
from pathlib import Path
from simulador.carregador import carregar_algoritmos
from simulador.modelo import Tarefa
from simulador.motor import Estado, Simulacao

RAIZ = Path(__file__).parent.parent

def test_pasta_do_projeto_tem_edf():
    algoritmos, avisos = carregar_algoritmos(RAIZ / "algoritmos")
    assert "EDF" in [a.nome for a in algoritmos] and avisos == []

def test_arquivo_novo_funciona_sem_mudar_o_resto():
    (rm,), _ = carregar_algoritmos(RAIZ / "tests" / "algoritmos_exemplo")
    s = Simulacao([Tarefa("T1", 2, 5), Tarefa("T2", 4, 7)], rm)
    while s.estado is Estado.EM_ANDAMENTO:
        s.passo()
    p = s.perdas[0]   # o EDF escalona este conjunto, o RM não
    assert (p.tarefa.nome, p.instante, p.restante) == ("T2", 7, 1)

def test_arquivos_ruins_sao_ignorados(tmp_path):
    bom = ("from simulador.algoritmo import Algoritmo\n"
           "class A(Algoritmo):\n    nome = 'Bom'\n"
           "    def escolher(self, p, t, e): return p[0]\n")
    (tmp_path / "a_bom.py").write_text(bom)
    (tmp_path / "b_repetido.py").write_text(bom)
    (tmp_path / "c_sintaxe.py").write_text("def (")
    (tmp_path / "d_vazio.py").write_text("")
    (tmp_path / "e_sem_nome.py").write_text(bom.replace("'Bom'", "''"))
    (tmp_path / "_ignorado.py").write_text("def (")
    algoritmos, avisos = carregar_algoritmos(tmp_path)
    assert [a.nome for a in algoritmos] == ["Bom"]
    assert len(avisos) == 4
    for arquivo in ("b_repetido.py", "c_sintaxe.py", "d_vazio.py", "e_sem_nome.py"):
        assert any(arquivo in aviso for aviso in avisos)

def test_pasta_inexistente(tmp_path):
    algoritmos, avisos = carregar_algoritmos(tmp_path / "nada")
    assert algoritmos == [] and len(avisos) == 1
```

- [ ] **Step 2: Rodar** `python3 -m pytest tests/test_carregador.py -v`. Esperado: falha de importação.
- [ ] **Step 3: Implementar** com `importlib.util.spec_from_file_location`.
- [ ] **Step 4: Rodar de novo.** Esperado: tudo passa.
- [ ] **Step 5: Commit** `feat: carregador de algoritmos`.

---

### Task 4: Tabela de tarefas

**Files:**
- Create: `interface/__init__.py`, `interface/tabela_tarefas.py`, `tests/conftest.py`
- Test: `tests/test_tabela.py`

**Interfaces:**
- Consumes: `Tarefa`.
- Produces: `ModeloTarefas(QAbstractTableModel)`, colunas `Nome, C, T, D, O` (0 a 4).
  - `tarefas() -> list[Tarefa]`, `adicionar() -> None`, `remover(linha: int) -> None`
  - `travado: bool`: se verdadeiro, as células não são editáveis e `adicionar`, `remover` e `setData` não fazem nada.
  - Sinais `alteradas = pyqtSignal()` e `erro = pyqtSignal(str)`.

Regras: linha nova tem C=1, T=5, D=5, O=0 e o primeiro nome `Tn` livre. D acompanha T até D ser editado; depois, T menor que D é recusado. `EditRole` devolve texto, para o editor não limitar o valor. Cabeçalhos têm dica com o nome completo do campo.

- [ ] **Step 1: Escrever os testes.** `conftest.py` faz `os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")` antes de importar PyQt5 e cria a fixture de sessão `app` com a `QApplication`.

```python
import pytest
from interface.tabela_tarefas import ModeloTarefas

@pytest.fixture
def m(app):
    modelo = ModeloTarefas()
    modelo.erros = []
    modelo.erro.connect(modelo.erros.append)
    modelo.adicionar()
    return modelo

def editar(m, linha, coluna, texto):
    return m.setData(m.index(linha, coluna), texto)

def campos(t):
    return (t.nome, t.execucao, t.periodo, t.deadline, t.primeira_chegada)

def test_linha_nova(m):
    assert campos(m.tarefas()[0]) == ("T1", 1, 5, 5, 0)

def test_nome_livre_e_reaproveitado(m):
    m.adicionar()
    m.remover(0)
    m.adicionar()
    assert [t.nome for t in m.tarefas()] == ["T2", "T1"]

def test_deadline_acompanha_periodo_ate_ser_editado(m):
    assert editar(m, 0, 2, "10") and m.tarefas()[0].deadline == 10
    assert editar(m, 0, 3, "7")
    assert editar(m, 0, 2, "12") and m.tarefas()[0].deadline == 7
    assert not editar(m, 0, 2, "6") and m.tarefas()[0].periodo == 12

@pytest.mark.parametrize("coluna, texto", [
    (0, ""), (0, "T2"), (1, "abc"), (1, "1.5"), (1, ""), (1, "0"), (2, "-3"), (3, "9"), (4, "-1"),
])
def test_valor_invalido_mantem_o_anterior(m, coluna, texto):
    m.adicionar()
    antes = m.tarefas()
    assert not editar(m, 0, coluna, texto)
    assert m.tarefas() == antes and len(m.erros) == 1

def test_travado(m):
    m.travado = True
    m.adicionar()
    m.remover(0)
    assert not editar(m, 0, 1, "2")
    assert campos(m.tarefas()[0]) == ("T1", 1, 5, 5, 0) and len(m.tarefas()) == 1
```

- [ ] **Step 2: Rodar** `python3 -m pytest tests/test_tabela.py -v`. Esperado: falha de importação.
- [ ] **Step 3: Implementar** `ModeloTarefas`. A validação monta uma nova `Tarefa` e repassa a mensagem do `ValueError`.
- [ ] **Step 4: Rodar de novo.** Esperado: tudo passa.
- [ ] **Step 5: Commit** `feat: tabela de tarefas editável`.

---

### Task 5: Gráfico de Gantt

**Files:**
- Create: `interface/grafico.py`
- Test: `tests/test_grafico.py`

**Interfaces:**
- Consumes: `Simulacao`, `Trecho`, `Tarefa`, `Estado`.
- Produces:
  - `CORES: list[QColor]`, com pelo menos 8 cores distintas, nenhuma vermelha. A tarefa `i` usa `CORES[i % len(CORES)]`.
  - `trechos_visiveis(trechos: list[Trecho], inicio: int, fim: int) -> list[Trecho]`: os que cruzam `[inicio, fim)`, por busca binária.
  - `marcos_visiveis(tarefa: Tarefa, inicio: int, fim: int) -> tuple[list[int], list[int]]`: chegadas e deadlines em `[inicio, fim]`, calculados só para a janela.
  - `Grafico(QAbstractScrollArea)`: `mostrar(simulacao: Simulacao | None)`, `atualizar()` e `retangulo_unidade(indice_tarefa: int, t: int) -> QRect`, em coordenadas do viewport.

Desenho: 28 px por unidade, uma linha por tarefa com o nome fixo à esquerda, seta para cima na chegada, seta vermelha para baixo no deadline, linha tracejada no tempo atual e legenda das setas. Na perda, a linha do tempo fica vermelha e grossa, e o job perdido recebe um X no deadline. A rolagem vai até o tempo simulado, não até `fim_previsto`, que pode estourar o limite da barra. Acompanha o tempo só se o usuário já estava no fim. Cores de texto e fundo vêm da paleta do sistema.

- [ ] **Step 1: Escrever os testes**

```python
from algoritmos.edf import EDF
from interface.grafico import CORES, Grafico, marcos_visiveis, trechos_visiveis
from simulador.modelo import Tarefa
from simulador.motor import Simulacao, Trecho

def nova(passos, *dados):
    s = Simulacao([Tarefa(f"T{i}", *d) for i, d in enumerate(dados, 1)], EDF())
    for _ in range(passos):
        s.passo()
    return s

def test_trechos_visiveis():
    ts = [Trecho(0, 1, 0, 2), Trecho(1, 1, 2, 5), Trecho(0, 2, 8, 9)]
    assert trechos_visiveis(ts, 2, 8) == [ts[1]]
    assert trechos_visiveis(ts, 4, 9) == ts[1:]

def test_marcos_visiveis():
    t = Tarefa("A", 1, 5, 3, 2)          # chegadas 2, 7, 12; deadlines 5, 10, 15
    assert marcos_visiveis(t, 0, 10) == ([2, 7], [5, 10])
    assert marcos_visiveis(t, 10**12, 10**12 + 4) == ([10**12 + 2], [10**12])

def test_pinta_a_unidade_com_a_cor_da_tarefa(app):
    g = Grafico()
    g.resize(800, 300)
    g.mostrar(nova(3, (1, 4), (2, 5)))
    imagem = g.viewport().grab().toImage()
    assert imagem.pixelColor(g.retangulo_unidade(0, 0).center()) == CORES[0]
    assert imagem.pixelColor(g.retangulo_unidade(1, 1).center()) == CORES[1]
    assert imagem.pixelColor(g.retangulo_unidade(0, 1).center()) != CORES[0]

def test_rolagem_acompanha_so_quem_esta_no_fim(app):
    g = Grafico()
    g.resize(400, 300)
    s = nova(60, (1, 4), (97, 101))
    g.mostrar(s)
    barra = g.horizontalScrollBar()
    assert barra.maximum() > 0 and barra.value() == barra.maximum()
    barra.setValue(0)
    s.passo()
    g.atualizar()
    assert barra.value() == 0

def test_desenha_vazio_e_com_perda(app):
    g = Grafico()
    g.mostrar(None)
    g.grab()
    g.mostrar(nova(5, (1, 4), (2, 5), (3, 10, 5)))
    g.grab()
```

Observação: `(1, 4), (97, 101)` tem U acima de 100%, mas a primeira perda só ocorre depois de t = 61, o que basta para o teste de rolagem.

- [ ] **Step 2: Rodar** `python3 -m pytest tests/test_grafico.py -v`. Esperado: falha de importação.
- [ ] **Step 3: Implementar** `interface/grafico.py`.
- [ ] **Step 4: Rodar de novo.** Esperado: tudo passa.
- [ ] **Step 5: Commit** `feat: gráfico de Gantt`.

---

### Task 6: Janela, controles e entrega

**Files:**
- Create: `interface/janela.py`, `main.py`, `README.md`, `requirements.txt` (`PyQt5>=5.15`)
- Test: `tests/test_janela.py`

**Interfaces:**
- Consumes: tudo das tasks anteriores.
- Produces: `Janela(algoritmos: list[Algoritmo], avisos: list[str])`, uma `QMainWindow` com `modelo`, `grafico`, `simulacao: Simulacao | None`, `modo: Modo`, `botao_adicionar`, `botao_remover`, `botao_iniciar`, `botao_passo`, `botao_reiniciar`, `botao_resultado`, `velocidade` (QSlider de 1 a 20, padrão 2), `lista_algoritmos` (QComboBox), `tabela_fila` (QTableWidget), `rotulo_tempo`, `rotulo_utilizacao`, `rotulo_veredito`, `rotulo_avisos`.
- `Modo(Enum)`: `CADASTRO`, `PAUSADA`, `ANIMANDO`, `CALCULANDO`, `ENCERRADA`.

| Modo | Edição e algoritmo | Iniciar | Passo | Reiniciar | Ver resultado |
|---|---|---|---|---|---|
| CADASTRO | livres | "Iniciar", exige tarefa e algoritmo | idem | desligado | "Ver resultado", idem |
| PAUSADA | travados | "Continuar" | ligado | ligado | ligado |
| ANIMANDO | travados | "Pausar" | ligado, pausa depois | ligado | ligado |
| CALCULANDO | travados | desligado | desligado | ligado | "Interromper", leva a PAUSADA |
| ENCERRADA | travados | desligado | desligado | ligado | desligado |

- Layout A do design, com a fila de prontos sob o gráfico: colunas Job (`T1.2`), Resta e Deadline, e `▶` no job escolhido.
- A `Simulacao` é criada na primeira ação a partir de CADASTRO. Reiniciar a descarta.
- Animação: `QTimer` de `1000 / velocidade` ms, e mudar a velocidade vale na hora. Cálculo: `QTimer` de 0 ms, executando `passo()` em blocos de até 30 ms e redesenhando ao fim de cada bloco.
- `rotulo_tempo`: `Tempo 7 de 20`. `rotulo_utilizacao`: `Utilização: 95%`, com `acima de 100%` se for o caso. Até uma casa decimal, com vírgula, sem arredondar para 100% um valor que não seja 100%.
- `rotulo_veredito`, com fundo neutro, verde ou vermelho: `ESCALONÁVEL por EDF` com `Simulado de 0 a 20 sem perder deadline`; `NÃO ESCALONÁVEL por EDF` com uma linha por perda, `Job 1 de T3 perdeu o deadline em t = 5, faltando 1 de execução`; `SEM VEREDITO` com o erro do algoritmo; `Sem veredito ainda` nos demais modos.
- Erros de edição e avisos do carregador aparecem em `rotulo_avisos`, sem caixa modal. Sem nenhum algoritmo carregado, os controles ficam desligados. EDF vem selecionado, se existir.

- [ ] **Step 1: Escrever os testes**

```python
import pytest
from PyQt5.QtTest import QTest
from algoritmos.edf import EDF
from interface.janela import Janela, Modo
from simulador.algoritmo import Algoritmo

def criar(dados, algoritmos=None, avisos=()):
    j = Janela([EDF()] if algoritmos is None else algoritmos, list(avisos))
    for linha, (c, t, d) in enumerate(dados):
        j.modelo.adicionar()
        for coluna, valor in ((2, t), (3, d), (1, c)):
            assert j.modelo.setData(j.modelo.index(linha, coluna), str(valor))
    return j

def esperar(condicao, ms=5000):
    for _ in range(ms // 10):
        if condicao():
            return
        QTest.qWait(10)
    pytest.fail("tempo esgotado")

BOM = [(1, 4, 4), (2, 5, 5), (3, 10, 10)]
RUIM = [(1, 4, 4), (2, 5, 5), (3, 10, 5)]

def test_sem_tarefas_controles_desligados(app):
    j = criar([])
    assert not any(b.isEnabled() for b in
                   (j.botao_iniciar, j.botao_passo, j.botao_resultado, j.botao_reiniciar))

def test_resultado_escalonavel(app):
    j = criar(BOM)
    assert "95%" in j.rotulo_utilizacao.text()
    j.botao_resultado.click()
    esperar(lambda: j.modo is Modo.ENCERRADA)
    assert j.rotulo_veredito.text().startswith("ESCALONÁVEL por EDF")
    assert j.rotulo_tempo.text() == "Tempo 20 de 20"

def test_reiniciar_repete_o_mesmo_resultado(app):
    j = criar(RUIM)
    textos = []
    for _ in range(2):
        j.botao_resultado.click()
        esperar(lambda: j.modo is Modo.ENCERRADA)
        textos.append(j.rotulo_veredito.text())
        j.botao_reiniciar.click()
        assert j.modo is Modo.CADASTRO and j.simulacao is None and not j.modelo.travado
    assert textos[0] == textos[1]
    assert textos[0].startswith("NÃO ESCALONÁVEL por EDF")
    assert "Job 1 de T3 perdeu o deadline em t = 5, faltando 1" in textos[0]

def test_passo_trava_a_edicao_e_mostra_a_fila(app):
    j = criar(BOM)
    j.botao_passo.click()
    assert j.modo is Modo.PAUSADA and j.simulacao.tempo == 1
    assert j.modelo.travado and not j.lista_algoritmos.isEnabled()
    assert j.tabela_fila.rowCount() == 2
    assert "▶" in j.tabela_fila.item(0, 0).text() and "T2.1" in j.tabela_fila.item(0, 0).text()

def test_animar_e_pausar(app):
    j = criar(BOM)
    j.velocidade.setValue(20)
    j.botao_iniciar.click()
    assert j.botao_iniciar.text() == "Pausar"
    esperar(lambda: j.simulacao.tempo >= 3)
    j.botao_iniciar.click()
    parado = j.simulacao.tempo
    QTest.qWait(200)
    assert j.modo is Modo.PAUSADA and j.simulacao.tempo == parado

def test_hiperperiodo_enorme_pode_ser_interrompido(app):
    j = criar([(1, 9973, 9973), (1, 9967, 9967), (1, 9949, 9949)])
    j.botao_resultado.click()
    esperar(lambda: j.simulacao.tempo > 1000)
    assert j.modo is Modo.CALCULANDO and j.botao_resultado.text() == "Interromper"
    j.botao_resultado.click()
    assert j.modo is Modo.PAUSADA and "Sem veredito" in j.rotulo_veredito.text()
    parado = j.simulacao.tempo
    j.botao_passo.click()
    assert j.simulacao.tempo == parado + 1

def test_falha_do_algoritmo(app):
    class Ruim(Algoritmo):
        nome = "Ruim"
        def escolher(self, prontos, tempo, em_execucao):
            raise RuntimeError("quebrou")
    j = criar(BOM, [Ruim()])
    j.botao_iniciar.click()
    assert j.modo is Modo.ENCERRADA
    assert "SEM VEREDITO" in j.rotulo_veredito.text() and "quebrou" in j.rotulo_veredito.text()

def test_sem_algoritmos_mostra_aviso(app):
    j = criar(BOM, [], ["x.py: erro"])
    assert not j.botao_iniciar.isEnabled() and "x.py" in j.rotulo_avisos.text()
```

- [ ] **Step 2: Rodar** `python3 -m pytest tests/test_janela.py -v`. Esperado: falha de importação.
- [ ] **Step 3: Implementar** `interface/janela.py` e `main.py`, que usa `Path(__file__).parent / "algoritmos"`.
- [ ] **Step 4: Rodar** `python3 -m pytest -v`. Esperado: tudo passa.
- [ ] **Step 5: Conferir a tela.** Gerar, com `Janela.grab()`, imagens dos casos BOM e RUIM encerrados e abrir as duas. Conferir textos sem corte, setas legíveis, perda destacada e fila visível. Depois, abrir `python3 main.py`.
- [ ] **Step 6: Escrever o `README.md`:** instalar, executar, rodar os testes, usar a tela, como o veredito é decidido e como criar um algoritmo, com o Rate Monotonic de exemplo e o limite de não guardar memória entre chamadas.
- [ ] **Step 7: Commit** `feat: interface do simulador`.
