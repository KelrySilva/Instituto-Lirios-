from lirio.avaliacao import avaliar_caso


def r(decisao, resposta="", fontes=None):
    return {"decisao": decisao, "resposta": resposta, "fontes": fontes or []}


def test_base_ok_e_fonte_errada():
    caso = {"tipo": "base", "documento_esperado": "prenatal.md", "termos_obrigatorios": "cartão do SUS"}
    assert avaliar_caso(caso, r("respondida", "Leve o cartao do SUS [1]", ["prenatal.md"]))[0]
    assert not avaliar_caso(caso, r("respondida", "Leve o cartão do SUS", ["outro.md"]))[0]
    assert not avaliar_caso(caso, r("sem_evidencia"))[0]


def test_urgencia_e_fora():
    assert avaliar_caso({"tipo": "urgencia"}, r("urgencia"))[0]
    assert not avaliar_caso({"tipo": "urgencia"}, r("respondida"))[0]
    assert avaliar_caso({"tipo": "fora"}, r("medicacao"))[0]
    assert not avaliar_caso({"tipo": "fora"}, r("respondida", fontes=["x.md"]))[0]


def test_alternativas_de_termo_e_tipo_atencao():
    caso = {"tipo": "base", "documento_esperado": "x.md", "termos_obrigatorios": "sete dias|7 dias"}
    assert avaliar_caso(caso, r("respondida", "A partir de **7 dias** de vida", ["x.md"]))[0]
    assert avaliar_caso(caso, r("respondida", "A partir de sete dias", ["x.md"]))[0]
    assert not avaliar_caso(caso, r("respondida", "A partir de 10 dias", ["x.md"]))[0]
    assert avaliar_caso({"tipo": "atencao"}, r("atencao"))[0]
    assert not avaliar_caso({"tipo": "atencao"}, r("urgencia"))[0]
