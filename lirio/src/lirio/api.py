"""API e página do chat do Lírio (FastAPI).

A página e a API saem do mesmo endereço, então não há CORS para configurar.

    GET  /            a página do chat
    GET  /saude       confere se o serviço está de pé
    POST /perguntar   { "pergunta": "...", "sessao": "<id da conversa>" }

Privacidade: o chat é anônimo e nada é gravado em disco. O texto das perguntas não vai para
o log. A conversa fica só na memória, enquanto o serviço estiver rodando.
"""
import re
import time
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from lirio.config import RAIZ, Config
from lirio.coleta import ficha_para, montar_resumo
from lirio.grafo import perguntar
from lirio.triagem import classificar

PASTA_ESTATICA = RAIZ / "static"
SESSAO_VALIDA = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


class Pergunta(BaseModel):
    pergunta: str = Field(..., max_length=1000)
    sessao: str = Field(default="anonima", max_length=64)


def limpar_para_exibir(texto: str) -> str:
    """Tira da resposta o que é interno ou não renderiza: marcas de citação [1] e negrito **."""
    texto = re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]", "", texto or "")
    texto = re.sub(r"\*\*|__", "", texto)
    texto = re.sub("[\u2010\u2011\u2012\u2013]", "-", texto)      # hífens "especiais" do modelo -> hífen comum
    texto = re.sub(r"\b([Pp]r[eé])-nal\b", r"\1-natal", texto)      # falha conhecida do modelo: "pré-nal"
    texto = texto.replace("\u00a0", " ").replace("\u202f", " ")
    texto = re.sub(r"^\s*[-*]\s+", "• ", texto, flags=re.MULTILINE)
    return re.sub(r"[ \t]+\n", "\n", texto).strip()


def link_whatsapp(numero: str, pergunta: str) -> str:
    texto = quote("Olá! Vim pelo assistente Lírio e tenho uma dúvida: " + pergunta[:300])
    return f"https://wa.me/{numero}?text={texto}" if numero else f"https://wa.me/?text={texto}"


class PedidoResumo(BaseModel):
    sinal: str = Field(default="generico", max_length=40)
    sujeito: str = Field(default="mulher", max_length=10)
    relato: str = Field(default="", max_length=1000)
    respostas: dict[str, str] = Field(default_factory=dict, max_length=12)


class LimiteDeUso:
    """Limite simples por visitante (endereço IP), para proteger a cota gratuita da Groq."""

    def __init__(self, por_minuto: int):
        self.por_minuto = por_minuto
        self.marcas = defaultdict(deque)

    def liberado(self, quem: str) -> bool:
        agora = time.monotonic()
        fila = self.marcas[quem]
        while fila and agora - fila[0] > 60:
            fila.popleft()
        if len(fila) >= self.por_minuto:
            return False
        fila.append(agora)
        return True


def _coleta(decisao: str, pergunta: str):
    if decisao not in ("urgencia", "atencao"):
        return None
    c = classificar(pergunta)
    return ficha_para(c["nome"] if c and c["nome"] == "febre" else "generico",
                      c["sujeito"] if c else "mulher")


def criar_app(grafo=None, base=None, config: Config | None = None) -> FastAPI:
    """Cria o app. Sem 'grafo', monta tudo a partir do ambiente (modelo real, embeddings locais)."""
    config = config or Config()
    app = FastAPI(title="Lírio — assistente do Instituto Lírios", docs_url=None, redoc_url=None)
    estado = {"grafo": grafo, "base": base}
    limite = LimiteDeUso(config.limite_por_minuto)

    def garantir_grafo():
        if estado["grafo"] is None:               # monta na primeira pergunta ou no início
            from langgraph.checkpoint.memory import InMemorySaver

            from lirio.__main__ import montar_base
            from lirio.config import criar_modelo
            from lirio.grafo import construir_grafo

            estado["base"] = montar_base(config)
            estado["grafo"] = construir_grafo(estado["base"], criar_modelo(config), config,
                                              InMemorySaver())
        return estado["grafo"]

    app.state.garantir_grafo = garantir_grafo

    @app.get("/saude")
    def saude():
        return {"ok": True, "base_pronta": estado["grafo"] is not None}

    @app.post("/perguntar")
    def rota_perguntar(corpo: Pergunta, requisicao: Request):
        quem = requisicao.client.host if requisicao.client else "?"
        if not limite.liberado(quem):
            return JSONResponse(status_code=429, content={
                "erro": "Muitas perguntas em pouco tempo. Aguarde um minuto e tente de novo."})
        sessao = corpo.sessao if SESSAO_VALIDA.match(corpo.sessao) else "anonima"
        try:
            r = perguntar(garantir_grafo(), corpo.pergunta, sessao)
        except RuntimeError as erro:              # configuração ausente (ex.: chave da Groq)
            return JSONResponse(status_code=503, content={"erro": f"Serviço não configurado: {erro}"})
        except Exception:                         # nunca devolve detalhes técnicos à cliente
            return JSONResponse(status_code=500, content={
                "erro": "Não consegui responder agora. Tente de novo ou fale com a equipe."})

        numero_dra = config.telefone or config.whatsapp
        titulos = getattr(estado["base"], "titulos", {})
        fontes = [{"arquivo": f.split(", p.")[0],
                   "titulo": titulos.get(f.split(", p.")[0], f)} for f in (r["fontes"] or [])]
        decisao = r["decisao"]
        return {
            "resposta": limpar_para_exibir(r["resposta"]),
            "decisao": decisao,
            "fontes": fontes,
            "urgencia": decisao == "urgencia",
            "atencao": decisao == "atencao",
            # o botão do WhatsApp aparece quando o Lírio não pôde resolver sozinho
            # em urgência e atenção sempre oferece ligar para a Dra., além do SAMU na urgência
            "ligar": {"mostrar": decisao in ("urgencia", "atencao") and bool(numero_dra),
                      "link": f"tel:+{numero_dra}"},
            # perguntas opcionais para a cliente organizar as informações para a Dra.
            "coleta": _coleta(decisao, corpo.pergunta),
            "whatsapp": {"mostrar": decisao in ("sem_evidencia", "falha", "medicacao", "esclarecer", "atencao"),
                         "link": link_whatsapp(config.whatsapp, corpo.pergunta)},
        }

    @app.post("/resumo")
    def rota_resumo(corpo: PedidoResumo, requisicao: Request):
        quem = requisicao.client.host if requisicao.client else "?"
        if not limite.liberado(quem):
            return JSONResponse(status_code=429, content={"erro": "Muitas tentativas. Aguarde um minuto."})
        return montar_resumo(corpo.sinal, corpo.sujeito, corpo.relato, corpo.respostas, config.whatsapp)

    @app.get("/")
    def pagina():
        return FileResponse(PASTA_ESTATICA / "index.html")

    app.mount("/static", StaticFiles(directory=PASTA_ESTATICA), name="static")
    return app
