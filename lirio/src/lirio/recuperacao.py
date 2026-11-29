"""Transformar os trechos em vetores e buscar os mais parecidos com a pergunta.

Igual ao Atlas AI (Apostila 08), com um acréscimo: a base guarda o título de cada documento
para mostrar a fonte de forma legível na página do chat.
"""
import math
from dataclasses import dataclass

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langsmith import traceable

from lirio.triagem import normalizar

# Palavras que não ajudam a achar o trecho certo: de ligação, de pergunta e o nome do próprio Instituto.
PALAVRAS_VAZIAS = set("""
para como qual quais quanto quanta quando onde porque voce voces fazem fazer posso pode preciso
precisa devo tenho tenha esta estou tambem muito mais menos sobre essa esse isso aquilo depois antes
instituto institutos lirio lirios assistente dizer saber gostaria quero queria algum alguma
""".split())
TAMANHO_RAIZ = 5          # compara só o começo das palavras: "atendem"/"atende"/"atendimento"
BONUS_LEXICO = 0.25       # quanto as palavras em comum podem acrescentar à nota
MINIMO_LEXICO = 0.5       # só dá bônus se pelo menos metade (ponderada) das palavras da pergunta aparece


# Terminações comuns do português, da maior para a menor, para juntar "puxar/puxe/puxa",
# "coçar/coceira", "atende/atendem/atendimento" na mesma raiz.
SUFIXOS = sorted("""imento amento mente acoes icoes coes cao adas idas ados idos ando endo indo
ada ida ado ido eira eiro ar er ir em am as os es a e o s""".split(), key=len, reverse=True)


def _raiz(palavra: str) -> str:
    for sufixo in SUFIXOS:
        if palavra.endswith(sufixo) and len(palavra) - len(sufixo) >= 3:
            palavra = palavra[: -len(sufixo)]
            break
    return palavra[:TAMANHO_RAIZ]


def _raizes(texto: str) -> set[str]:
    return {_raiz(p) for p in normalizar(texto).split()
            if len(p) >= 4 and p not in PALAVRAS_VAZIAS}


@dataclass
class Trecho:
    texto: str
    fonte: str
    pagina: int | None
    similaridade: float
    semantica: float = 0.0     # nota do modelo de embeddings
    palavras: float = 0.0      # bônus por palavras em comum com a pergunta

    def referencia(self) -> str:
        return f"{self.fonte}, p. {self.pagina}" if self.pagina else self.fonte

    def como_dict(self) -> dict:
        """Formato simples, que o estado do LangGraph consegue guardar e serializar."""
        return {"texto": self.texto, "referencia": self.referencia(),
                "similaridade": self.similaridade}


class EmbeddingsLocais(Embeddings):
    """Adapta a biblioteca fastembed à interface Embeddings do LangChain.

    O modelo é baixado uma vez e roda no próprio computador, sem chave e sem custo
    por chamada."""

    def __init__(self, nome_modelo: str):
        from fastembed import TextEmbedding

        self.modelo = TextEmbedding(model_name=nome_modelo)

    def embed_documents(self, textos: list[str]) -> list[list[float]]:
        return [vetor.tolist() for vetor in self.modelo.embed(textos)]

    def embed_query(self, texto: str) -> list[float]:
        return self.embed_documents([texto])[0]


class BaseDocumental:
    """Guarda os trechos e seus vetores em memória e responde a buscas."""

    def __init__(self, trechos: list[Document], embeddings: Embeddings):
        self.loja = InMemoryVectorStore(embedding=embeddings)
        self.loja.add_documents(trechos)
        self.fontes = sorted({t.metadata["fonte"] for t in trechos})
        self.titulos = {t.metadata["fonte"]: t.metadata.get("titulo", t.metadata["fonte"])
                        for t in trechos}
        self.total_trechos = len(trechos)
        # frequência de cada palavra nos trechos: palavra rara pesa mais que palavra comum
        self._raizes_dos_trechos = {t.metadata.get("id", t.page_content): _raizes(t.page_content)
                                    for t in trechos}
        contagem: dict[str, int] = {}
        for raizes in self._raizes_dos_trechos.values():
            for r in raizes:
                contagem[r] = contagem.get(r, 0) + 1
        self._contagem = contagem

    def _peso(self, raiz: str) -> float:
        n = max(1, self.total_trechos)
        return math.log((n + 1) / (self._contagem.get(raiz, 0) + 0.5))

    def _bonus(self, consulta_raizes: set[str], doc: Document) -> float:
        """Fração (ponderada) das palavras da pergunta que aparecem no trecho, virada em bônus."""
        if not consulta_raizes:
            return 0.0
        achadas = (self._raizes_dos_trechos.get(doc.metadata.get("id", doc.page_content))
                   or _raizes(doc.page_content))
        total = sum(self._peso(r) for r in consulta_raizes)       # palavra que não existe em nenhum
        casadas = sum(self._peso(r) for r in consulta_raizes if r in achadas)   # trecho pesa no total
        fracao = casadas / total if total else 0.0
        return BONUS_LEXICO * fracao if fracao >= MINIMO_LEXICO else 0.0

    @traceable(run_type="retriever", name="buscar_trechos")
    def buscar(self, consulta: str, k: int) -> list[Trecho]:
        """Devolve os k trechos de maior nota (significado + palavras em comum), do melhor ao pior."""
        if not consulta.strip():
            return []
        candidatos = self.loja.similarity_search_with_score(consulta, k=max(k * 5, 20))
        raizes = _raizes(consulta)
        trechos = []
        for doc, score in candidatos:
            bonus = self._bonus(raizes, doc)
            trechos.append(Trecho(doc.page_content, doc.metadata["fonte"], doc.metadata.get("pagina"),
                                  round(min(1.0, float(score) + bonus), 3),
                                  round(float(score), 3), round(bonus, 3)))
        trechos.sort(key=lambda t: t.similaridade, reverse=True)
        return trechos[:k]
