import pytest
from simulador.importacao import ler_arquivo, ler_tarefas

def campos(tarefas):
    return [(t.nome, t.execucao, t.periodo, t.deadline, t.primeira_chegada) for t in tarefas]

def test_le_linhas_c_t():
    assert campos(ler_tarefas("1 4\n2 5\n3 10\n")) == [
        ("T1", 1, 4, 4, 0), ("T2", 2, 5, 5, 0), ("T3", 3, 10, 10, 0)]

def test_ignora_linhas_vazias_comentarios_e_espacos_extras():
    texto = "# C T\n\n  1\t4  \r\n\n2   5 # comentário\n"
    assert campos(ler_tarefas(texto)) == [("T1", 1, 4, 4, 0), ("T2", 2, 5, 5, 0)]

@pytest.mark.parametrize("texto, linha", [
    ("1 4\n2\n", 2), ("1 4 9\n", 1), ("a 4\n", 1), ("1.5 4\n", 1), ("1 4\n0 5\n", 2), ("1 -4\n", 1),
])
def test_linha_invalida_cita_o_numero_da_linha(texto, linha):
    with pytest.raises(ValueError, match=f"[Ll]inha {linha}"):
        ler_tarefas(texto)

@pytest.mark.parametrize("texto", ["", "\n\n# só comentário\n"])
def test_arquivo_sem_tarefas(texto):
    with pytest.raises(ValueError, match="nenhuma tarefa"):
        ler_tarefas(texto)

def test_ler_arquivo(tmp_path):
    caminho = tmp_path / "tarefas.txt"
    caminho.write_bytes("\ufeff2 5\n4 7\n".encode("utf-8"))   # com BOM, como salva o Bloco de Notas
    assert campos(ler_arquivo(caminho)) == [("T1", 2, 5, 5, 0), ("T2", 4, 7, 7, 0)]

def test_ler_arquivo_inexistente_ou_binario(tmp_path):
    with pytest.raises(ValueError):
        ler_arquivo(tmp_path / "nada.txt")
    (tmp_path / "bin.txt").write_bytes(b"\xff\xfe\x00\x81")
    with pytest.raises(ValueError):
        ler_arquivo(tmp_path / "bin.txt")
