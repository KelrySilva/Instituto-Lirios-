from conftest import ModeloFalso
from fastapi.testclient import TestClient

from lirio.api import criar_app
from lirio.coleta import ficha_para, montar_resumo
from lirio.grafo import construir_grafo


def cliente(base, config):
    return TestClient(criar_app(grafo=construir_grafo(base, ModeloFalso(), config), base=base, config=config))


def test_ficha_de_febre_do_bebe_tem_as_perguntas():
    f = ficha_para("febre", "bebe")
    ids = [p["id"] for p in f["perguntas"]]
    assert f["titulo"] == "Bebê com febre" and {"idade", "temperatura", "tempo"} <= set(ids)


def test_sinal_desconhecido_cai_na_ficha_generica():
    assert ficha_para("qualquer", "bebe")["sinal"] == "generico"
    assert ficha_para("febre", "xyz")["sujeito"] == "mulher"


def test_resumo_so_leva_o_que_foi_respondido():
    r = montar_resumo("febre", "bebe", "meu bebê tá com febre",
                      {"idade": "20 dias", "temperatura": "38,2", "tempo": "", "naoexiste": "x"}, "5599999999999")
    assert "20 dias" in r["texto"] and "38,2" in r["texto"]
    assert "naoexiste" not in r["texto"] and "x" not in r["texto"].split("Assunto")[1].replace("Bebê", "")
    assert r["link"].startswith("https://wa.me/5599999999999?text=")


def test_resumo_corta_textos_longos():
    r = montar_resumo("febre", "bebe", "Z" * 900, {"outros": "Q" * 900}, "")
    assert r["texto"].count("Z") == 300 and r["texto"].count("Q") == 200


def test_api_febre_do_bebe_traz_coleta(base, config):
    r = cliente(base, config).post("/perguntar", json={"pergunta": "meu bebê tá com febre"}).json()
    assert r["coleta"]["titulo"] == "Bebê com febre" and r["coleta"]["sujeito"] == "bebe"


def test_api_pergunta_normal_nao_traz_coleta(base, config):
    r = cliente(base, config).post("/perguntar", json={"pergunta": "Qual a capital da Austrália?"}).json()
    assert r["coleta"] is None


def test_api_resumo(base, config):
    r = cliente(base, config).post("/resumo", json={
        "sinal": "febre", "sujeito": "bebe", "relato": "meu bebê tá com febre",
        "respostas": {"idade": "2 meses", "temperatura": "38"}}).json()
    assert "2 meses" in r["texto"] and r["link"].startswith("https://wa.me/")
