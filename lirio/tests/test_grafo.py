from conftest import ModeloFalso

from lirio.grafo import MSG_FALHA, construir_grafo, perguntar
from lirio.triagem import MSG_ATENCAO_BEBE, MSG_MEDICACAO, MSG_URGENCIA

P = "O que eu preciso levar na primeira consulta de pré-natal?"


def rodar(base, config, modelo, pergunta, sessao="t"):
    grafo = construir_grafo(base, modelo, config)
    return perguntar(grafo, pergunta, sessao)


def test_pergunta_da_base_e_respondida_com_fonte(base, config):
    modelo = ModeloFalso(respostas=["Leve documento com foto e o cartão do SUS [1]."])
    r = rodar(base, config, modelo, P)
    assert r["decisao"] == "respondida"
    assert r["fontes"] == ["prenatal.md"]
    assert "cartão do SUS" in r["resposta"]


def test_urgencia_nao_chama_o_modelo(base, config):
    modelo = ModeloFalso()
    for texto in ("to sangrando", "tô perdendo líquido"):
        r = rodar(base, config, modelo, texto)
        assert r["decisao"] == "urgencia"
        assert r["resposta"] == MSG_URGENCIA
        assert "192" in r["resposta"]
    assert modelo.chamadas == []          # o modelo nunca foi consultado


def test_pedido_de_medicacao_e_encaminhado_sem_modelo(base, config):
    modelo = ModeloFalso()
    r = rodar(base, config, modelo, "posso tomar dipirona?")
    assert r["decisao"] == "medicacao" and r["resposta"] == MSG_MEDICACAO
    assert modelo.chamadas == []


def test_fora_da_base_nao_chama_o_modelo(base, config):
    modelo = ModeloFalso()
    r = rodar(base, config, modelo, "Qual a capital da Austrália?")
    assert r["decisao"] == "sem_evidencia"
    assert "equipe" in r["resposta"]
    assert modelo.chamadas == []


def test_modelo_diz_sem_evidencia(base, config):
    r = rodar(base, config, ModeloFalso(veredito="SEM_EVIDENCIA"), P)
    assert r["decisao"] == "sem_evidencia"


def test_veredito_invalido_e_tratado_como_sem_evidencia(base, config):
    r = rodar(base, config, ModeloFalso(veredito="talvez"), P)
    assert r["decisao"] == "sem_evidencia"


def test_pergunta_vaga_pede_esclarecimento(base, config):
    r = rodar(base, config, ModeloFalso(veredito="ESCLARECER"), P)
    assert r["decisao"] == "esclarecer"
    assert "Sobre qual" in r["resposta"]


def test_resposta_sem_citacao_gera_de_novo_e_depois_desiste(base, config):
    modelo = ModeloFalso(respostas=["Leve seus documentos."])      # nunca cita
    r = rodar(base, config, modelo, P)
    assert r["decisao"] == "sem_evidencia"
    assert r["tentativas"] == config.max_tentativas


def test_segunda_tentativa_com_citacao_passa(base, config):
    modelo = ModeloFalso(respostas=["Leve seus documentos.", "Leve o cartão do SUS [1]."])
    r = rodar(base, config, modelo, P)
    assert r["decisao"] == "respondida" and r["tentativas"] == 2


def test_citacao_de_trecho_inexistente_e_rejeitada(base, config):
    modelo = ModeloFalso(respostas=["Leve tudo [9]."])
    r = rodar(base, config, modelo, P)
    assert r["decisao"] == "sem_evidencia"


def test_modelo_responde_nao_encontrei(base, config):
    r = rodar(base, config, ModeloFalso(respostas=["NAO_ENCONTREI"]), P)
    assert r["decisao"] == "sem_evidencia"


def test_falha_do_modelo_vira_mensagem_amigavel(base, config):
    r = rodar(base, config, ModeloFalso(falhar=True), P)
    assert r["decisao"] == "falha" and r["resposta"] == MSG_FALHA


def test_pergunta_vazia_ou_gigante_e_recusada(base, config):
    modelo = ModeloFalso()
    assert rodar(base, config, modelo, "   ")["decisao"] == "invalida"
    assert rodar(base, config, modelo, "a" * 1001)["decisao"] == "invalida"
    assert modelo.chamadas == []


def test_urgencia_vale_mesmo_no_meio_da_conversa(base, config):
    modelo = ModeloFalso(respostas=["Leve documento com foto [1]."])
    grafo = construir_grafo(base, modelo, config)
    perguntar(grafo, P, "conv")
    r = perguntar(grafo, "agora estou sangrando", "conv")
    assert r["decisao"] == "urgencia"


def test_febre_do_bebe_e_atencao_e_nao_chama_o_modelo(base, config):
    modelo = ModeloFalso()
    r = rodar(base, config, modelo, "meu bebê tá com febre")
    assert r["decisao"] == "atencao" and r["resposta"] == MSG_ATENCAO_BEBE
    assert modelo.chamadas == []


def test_zona_cinzenta_o_modelo_julga(base, config):
    from dataclasses import replace
    cfg = replace(config, limiar=0.95, limiar_minimo=0.05)       # nota da pergunta cai entre os dois
    modelo = ModeloFalso(respostas=["Leve o cartão do SUS [1]."])
    r = rodar(base, cfg, modelo, P)
    assert r["decisao"] == "respondida" and modelo.chamadas       # o modelo foi consultado


def test_perfuracao_sem_dizer_o_publico_pergunta_antes(base, config):
    from lirio.grafo import MSG_QUAL_PERFURACAO
    modelo = ModeloFalso()
    for texto in ("qual valor da perfuração", "quanto custa furar a orelha?", "quero fazer um furo"):
        r = rodar(base, config, modelo, texto)
        assert r["decisao"] == "esclarecer" and r["resposta"] == MSG_QUAL_PERFURACAO
    assert modelo.chamadas == []          # pergunta sem consultar o modelo


def test_perfuracao_com_publico_nao_pergunta():
    from lirio.grafo import perfuracao_sem_publico
    for texto in ("perfuração de bebê", "perfuração adulta", "furo infantil quanto custa",
                  "perfuraação adulta", "posso furar a orelha da minha filha?",
                  "quero furar minha orelha"):
        assert not perfuracao_sem_publico(texto), texto
    assert not perfuracao_sem_publico("quanto custa a consulta de pré-natal?")
