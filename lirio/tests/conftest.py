"""Dublês para testar o Lírio sem rede, sem chave e sem baixar o modelo de embeddings."""
import hashlib
import math
import re
import sys
from pathlib import Path

import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lirio.config import Config  # noqa: E402
from lirio.ingestao import dividir_em_trechos  # noqa: E402
from lirio.recuperacao import BaseDocumental  # noqa: E402
from lirio.triagem import normalizar  # noqa: E402

DIM = 256


class EmbeddingsFalsos(Embeddings):
    """Saco de palavras com hash: textos com palavras em comum ficam parecidos."""

    def _vetor(self, texto):
        v = [0.0] * DIM
        for palavra in normalizar(texto).split():
            if len(palavra) < 4:
                continue
            v[int(hashlib.md5(palavra.encode()).hexdigest(), 16) % DIM] += 1.0
        norma = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norma for x in v]

    def embed_documents(self, textos):
        return [self._vetor(t) for t in textos]

    def embed_query(self, texto):
        return self._vetor(texto)


class Resposta:
    def __init__(self, content):
        self.content = content


class ModeloFalso:
    """Imita o modelo de chat. Registra as chamadas e responde conforme o tipo de instrução."""

    def __init__(self, veredito="RESPONDER", respostas=None, falhar=False):
        self.veredito = veredito
        self.respostas = list(respostas or ["Leve o cartão da gestante [1]."])
        self.falhar = falhar
        self.chamadas = []

    def invoke(self, mensagens):
        if self.falhar:
            raise TimeoutError("sem rede")
        sistema = mensagens[0].content
        self.chamadas.append(sistema[:40])
        if "UMA palavra" in sistema:
            return Resposta(self.veredito)
        if "Reescreva" in sistema:
            return Resposta("Como limpo a orelha do bebê depois da perfuração?")
        return Resposta(self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0])


DOCS = [
    Document("# Cuidados após a perfuração humanizada\n\n## Limpeza nos primeiros dias\n"
             "A perfuração humanizada feita no Instituto Lírios deve ser limpa com soro fisiológico "
             "duas vezes ao dia durante os primeiros dias, sem girar a joia.",
             metadata={"fonte": "perfuracao.md", "titulo": "Cuidados após a perfuração humanizada",
                       "pagina": None}),
    Document("# Preparo para o pré-natal\n\n## O que levar na primeira consulta\n"
             "Na primeira consulta de pré-natal leve documento com foto, cartão do SUS e exames "
             "anteriores, se tiver.",
             metadata={"fonte": "prenatal.md", "titulo": "Preparo para o pré-natal", "pagina": None}),
]


@pytest.fixture
def config():
    return Config(limiar=0.30, limiar_minimo=0.30, max_tentativas=2, whatsapp="5599999999999", telefone="")


@pytest.fixture
def base(config):
    trechos = dividir_em_trechos(DOCS, 500, 80)
    return BaseDocumental(trechos, EmbeddingsFalsos())
