from conftest import EmbeddingsFalsos
from langchain_core.documents import Document

from lirio.ingestao import dividir_em_trechos
from lirio.recuperacao import BaseDocumental

DOCS = [
    Document("# O Instituto Lírios\n\n## Horários\nO Instituto Lírios atende de segunda a sexta das 13h às 18h30, "
             "e aos sábados das 7h às 12h30.", metadata={"fonte": "instituto.md", "titulo": "Instituto", "pagina": None}),
    Document("# Acompanhamento no parto\n\n## Valor\nO acompanhamento no parto custa R$ 1.500.",
             metadata={"fonte": "parto.md", "titulo": "Parto", "pagina": None}),
    Document("# Taping\n\n## O que é taping pós-parto?\nO taping utiliza bandagens elásticas sobre a pele.",
             metadata={"fonte": "taping.md", "titulo": "Taping", "pagina": None}),
]


def base():
    return BaseDocumental(dividir_em_trechos(DOCS, 500, 80), EmbeddingsFalsos())


def test_palavras_em_comum_dao_bonus_e_trazem_o_trecho_certo():
    t = base().buscar("Atendem aos sábados?", 3)[0]
    assert t.fonte == "instituto.md" and t.palavras > 0


def test_palavras_do_nome_do_instituto_nao_contam():
    # "Instituto Lírios" aparece em tudo: não pode puxar nota
    assert all(t.palavras == 0 for t in base().buscar("Instituto Lírios", 3))


def test_pergunta_fora_da_base_nao_ganha_bonus():
    # "parto" e "custa" existem, mas "hospital" não existe: a fração ponderada fica abaixo de metade
    assert all(t.palavras == 0 for t in base().buscar("quanto custa um parto no hospital?", 3))
    assert all(t.palavras == 0 for t in base().buscar("Qual a capital da Austrália?", 3))
    assert all(t.palavras == 0 for t in base().buscar("vocês fazem puericultura?", 3))


def test_nota_final_e_soma_e_nao_passa_de_um():
    for t in base().buscar("O que é o taping pós-parto?", 3):
        assert t.similaridade <= 1.0
        assert abs(t.similaridade - min(1.0, t.semantica + t.palavras)) < 0.002


def test_raizes_juntam_variacoes():
    from lirio.recuperacao import _raiz
    assert _raiz("puxar") == _raiz("puxe") == _raiz("puxa")
    assert _raiz("cocar") == _raiz("coceira")
    assert _raiz("atendem") == _raiz("atende") == _raiz("atendimento")
    assert _raiz("molhar") == _raiz("molhe")
