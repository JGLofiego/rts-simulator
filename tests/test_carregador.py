from pathlib import Path
from simulador.carregador import carregar_algoritmos
from simulador.modelo import Tarefa
from simulador.motor import Estado, Simulacao

RAIZ = Path(__file__).parent.parent

def test_pasta_do_projeto_tem_edf_e_rm():
    algoritmos, avisos = carregar_algoritmos(RAIZ / "algoritmos")
    assert {"EDF", "Rate Monotonic"} <= {a.nome for a in algoritmos}
    assert avisos == []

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

def test_nome_que_nao_e_texto_e_ignorado(tmp_path):
    base = ("from simulador.algoritmo import Algoritmo\n"
            "class A(Algoritmo):\n    nome = {}\n"
            "    def escolher(self, p, t, e): return p[0]\n")
    (tmp_path / "numero.py").write_text(base.format("5"))
    (tmp_path / "espacos.py").write_text(base.format("'  '"))
    algoritmos, avisos = carregar_algoritmos(tmp_path)
    assert algoritmos == [] and len(avisos) == 2
