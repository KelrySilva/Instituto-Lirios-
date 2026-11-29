import pytest

from lirio.triagem import classificar, detectar_alerta, normalizar, pede_medicacao

ALERTAS = [
    "sangrando", "to sangrando", "Estou com sangramento", "tô perdendo líquido",
    "acho que a bolsa rompeu", "meu bebê tá com febre", "meu bebe nao acorda pra mamar",
    "meu filho está muito sonolento e não desperta", "estou com falta de ar",
    "não consigo respirar", "ela teve uma convulsão",
    "dor de cabeça forte e visão turva", "estou com dor de cabeça e dor na nuca",
    "não sinto o bebê mexer", "o bebê não mexe desde ontem", "minha pressão está alta",
    "a pressão deu 160 por 100", "a bolsa estourou com líquido verde", "estou com dor de cabeça e vendo embaçado",
]

NORMAIS = [
    "O que eu preciso levar na primeira consulta de pré-natal?",
    "Com quantos dias meu bebê pode fazer a perfuração humanizada?",
    "Como limpo a orelha do bebê depois da perfuração?",
    "Posso molhar as sementes da auriculoterapia?",
    "Quanto tempo o leite ordenhado dura na geladeira?",
    "Qual o horário de atendimento e como eu agendo?",
    "Preciso levar exame de sangue na consulta?",
    "Qual o melhor berço?",
    "O bebê acorda de madrugada para mamar, isso é normal?",
]


def test_normalizar_tira_acento_e_pontuacao():
    assert normalizar("  Tô   SANGRANDO!!! ") == "to sangrando"


@pytest.mark.parametrize("texto", ALERTAS)
def test_sinais_de_alerta_disparam(texto):
    assert detectar_alerta(texto), texto


@pytest.mark.parametrize("texto", NORMAIS)
def test_perguntas_normais_nao_disparam(texto):
    assert detectar_alerta(texto) is None, texto


def test_dor_de_cabeca_sozinha_nao_dispara():
    # Só a combinação "dor de cabeça + visão turva" está na lista inicial. A Dra. decide o resto.
    assert detectar_alerta("estou com dor de cabeça") is None


@pytest.mark.parametrize("texto", ["posso tomar dipirona?", "Posso dar paracetamol pro bebê?",
                                   "qual a dose de ibuprofeno", "posso usar pomada na orelha?"])
def test_pedido_de_medicacao_e_detectado(texto):
    assert pede_medicacao(texto)


@pytest.mark.parametrize("texto", NORMAIS)
def test_perguntas_normais_nao_sao_pedido_de_medicacao(texto):
    assert not pede_medicacao(texto), texto


@pytest.mark.parametrize("texto,nivel,sujeito", [
    ("to sangrando", "urgencia", "mulher"),
    ("estou grávida de 30 semanas e sangrando", "urgencia", "mulher"),
    ("a bolsa estourou com líquido verde", "urgencia", "mulher"),
    ("não sinto o bebê mexer", "urgencia", "mulher"),
    ("minha pressão está alta", "urgencia", "mulher"),
    ("meu bebê tá com febre", "atencao", "bebe"),
    ("estou com febre", "atencao", "mulher"),
    ("meu bebê tá sangrando na orelha", "atencao", "bebe"),
    ("meu bebê não acorda para mamar", "urgencia", "bebe"),
    ("meu filho está com falta de ar", "urgencia", "bebe"),
    ("ela teve uma convulsão", "urgencia", "mulher"),
])
def test_nivel_e_sujeito(texto, nivel, sujeito):
    c = classificar(texto)
    assert c and (c["nivel"], c["sujeito"]) == (nivel, sujeito), c


def test_mensagem_muda_conforme_o_sujeito():
    assert "gestação" in classificar("to sangrando")["mensagem"]
    assert "bebê" in classificar("meu bebê tá com febre")["mensagem"]
    assert "192" in classificar("meu bebê tá com febre")["mensagem"]


def test_pressao_alta_do_bebe_nao_se_aplica():
    assert classificar("o bebê tem pressão alta?") is None
