"""Lê um conjunto de tarefas de um arquivo de texto.

Cada linha tem `<C> <T>`, separados por espaços ou tabulação. O deadline fica
igual ao período, a primeira chegada em 0 e os nomes seguem T1, T2...
Linhas vazias e o que vier depois de `#` são ignorados.
"""

from pathlib import Path

from simulador.modelo import Tarefa


def ler_tarefas(texto: str) -> list[Tarefa]:
    tarefas: list[Tarefa] = []
    for numero, linha in enumerate(texto.splitlines(), 1):
        campos = linha.split("#", 1)[0].split()
        if not campos:
            continue
        if len(campos) != 2:
            raise ValueError(f"Linha {numero}: escreva dois números, C e T (por exemplo, 1 4).")
        try:
            execucao, periodo = (int(campo) for campo in campos)
            tarefas.append(Tarefa(f"T{len(tarefas) + 1}", execucao, periodo))
        except ValueError as e:
            motivo = "C e T devem ser números inteiros." if "invalid literal" in str(e) else str(e)
            raise ValueError(f"Linha {numero}: {motivo}") from None
    if not tarefas:
        raise ValueError("O arquivo não tem nenhuma tarefa.")
    return tarefas


def ler_arquivo(caminho: str | Path) -> list[Tarefa]:
    try:
        texto = Path(caminho).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("O arquivo não é um texto UTF-8.") from None
    except OSError as e:
        raise ValueError(f"Não foi possível abrir o arquivo: {e.strerror or e}.") from None
    return ler_tarefas(texto)
