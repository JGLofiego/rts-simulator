"""Encontra os algoritmos de escalonamento em uma pasta."""

import importlib.util
import inspect
from pathlib import Path

from simulador.algoritmo import Algoritmo


def carregar_algoritmos(pasta: Path) -> tuple[list[Algoritmo], list[str]]:
    """Devolve os algoritmos da pasta e um aviso para cada problema encontrado."""
    if not pasta.is_dir():
        return [], [f"Pasta de algoritmos não encontrada: {pasta}"]
    algoritmos: list[Algoritmo] = []
    avisos: list[str] = []
    for arquivo in sorted(pasta.glob("*.py")):
        if arquivo.name.startswith("_"):
            continue
        try:
            encontrados = _ler_arquivo(arquivo)
        except Exception as e:
            avisos.append(f"{arquivo.name} ignorado: {type(e).__name__}: {e}")
            continue
        if not encontrados:
            avisos.append(f"{arquivo.name} ignorado: nenhum algoritmo no arquivo.")
        for algoritmo in encontrados:
            if not isinstance(algoritmo.nome, str) or not algoritmo.nome.strip():
                avisos.append(f"{arquivo.name}: {type(algoritmo).__name__} ignorado, sem um nome em texto.")
            elif algoritmo.nome in [a.nome for a in algoritmos]:
                avisos.append(f'{arquivo.name}: "{algoritmo.nome}" ignorado, nome repetido.')
            else:
                algoritmos.append(algoritmo)
    return algoritmos, avisos


def _ler_arquivo(arquivo: Path) -> list[Algoritmo]:
    especificacao = importlib.util.spec_from_file_location(f"_algoritmo_{arquivo.stem}", arquivo)
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return [
        classe()
        for classe in vars(modulo).values()
        if inspect.isclass(classe)
        and issubclass(classe, Algoritmo)
        and classe.__module__ == modulo.__name__
    ]
