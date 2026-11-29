import pytest
from conftest import ModeloFalso
from fastapi.testclient import TestClient

from lirio.api import criar_app
from lirio.grafo import construir_grafo

P = "O que eu preciso levar na primeira consulta de pré-natal?"


@pytest.fixture
def cliente(base, config):
    modelo = ModeloFalso(respostas=["Leve o cartão do SUS [1]."])
    app = criar_app(grafo=construir_grafo(base, modelo, config), base=base, config=config)
    return TestClient(app), modelo


def test_pagina_e_saude(cliente):
    c, _ = cliente
    assert "Lírio" in c.get("/").text
    assert c.get("/saude").json()["ok"] is True
    assert c.get("/static/logo.png").status_code == 200


def test_resposta_com_fonte_com_titulo(cliente):
    c, _ = cliente
    r = c.post("/perguntar", json={"pergunta": P, "sessao": "sessao-teste-1"}).json()
    assert r["decisao"] == "respondida"
    assert r["fontes"] == [{"arquivo": "prenatal.md", "titulo": "Preparo para o pré-natal"}]
    assert r["whatsapp"]["mostrar"] is False and r["urgencia"] is False


def test_urgencia_nao_chama_modelo_e_marca_urgencia(cliente):
    c, modelo = cliente
    r = c.post("/perguntar", json={"pergunta": "to sangrando"}).json()
    assert r["urgencia"] is True and "192" in r["resposta"]
    assert modelo.chamadas == []


def test_fora_da_base_oferece_whatsapp_com_a_pergunta(cliente):
    c, _ = cliente
    r = c.post("/perguntar", json={"pergunta": "Qual a capital da Austrália?"}).json()
    assert r["decisao"] == "sem_evidencia"
    assert r["whatsapp"]["mostrar"] is True
    assert r["whatsapp"]["link"].startswith("https://wa.me/5599999999999?text=")


def test_pergunta_gigante_e_recusada(cliente):
    c, _ = cliente
    assert c.post("/perguntar", json={"pergunta": "a" * 1001}).status_code == 422


def test_limite_por_minuto(base, config):
    from dataclasses import replace
    cfg = replace(config, limite_por_minuto=2)
    app = criar_app(grafo=construir_grafo(base, ModeloFalso(), cfg), base=base, config=cfg)
    c = TestClient(app)
    codigos = [c.post("/perguntar", json={"pergunta": "oi tudo bem"}).status_code for _ in range(3)]
    assert codigos == [200, 200, 429]


def test_resposta_sai_sem_citacao_e_sem_negrito(base, config):
    modelo = ModeloFalso(respostas=["Lave **uma vez ao dia** por 7 dias [1]."])
    c = TestClient(criar_app(grafo=construir_grafo(base, modelo, config), base=base, config=config))
    r = c.post("/perguntar", json={"pergunta": P}).json()
    assert r["resposta"] == "Lave uma vez ao dia por 7 dias."
    assert r["fontes"]            # a fonte continua sendo mostrada


def test_febre_do_bebe_e_atencao_com_whatsapp(cliente):
    c, modelo = cliente
    r = c.post("/perguntar", json={"pergunta": "meu bebê tá com febre"}).json()
    assert r["atencao"] is True and r["urgencia"] is False
    assert r["whatsapp"]["mostrar"] is True and modelo.chamadas == []


def test_alertas_oferecem_ligar_para_a_dra(cliente):
    c, _ = cliente
    for frase in ("to sangrando", "meu bebê tá com febre"):
        r = c.post("/perguntar", json={"pergunta": frase}).json()
        assert r["ligar"] == {"mostrar": True, "link": "tel:+5599999999999"}
    r = c.post("/perguntar", json={"pergunta": P}).json()
    assert r["ligar"]["mostrar"] is False


def test_hifen_especial_vira_hifen_comum():
    from lirio.api import limpar_para_exibir
    assert limpar_para_exibir("pr\u00e9\u2011natal e p\u00f3s\u2011parto [1]") == "pr\u00e9-natal e p\u00f3s-parto"


def test_corrige_pre_nal_do_modelo():
    from lirio.api import limpar_para_exibir
    assert limpar_para_exibir("A consulta de pr\u00e9\u2011nal de baixo risco [1]") == "A consulta de pr\u00e9-natal de baixo risco"
    assert limpar_para_exibir("pr\u00e9-natal") == "pr\u00e9-natal"
