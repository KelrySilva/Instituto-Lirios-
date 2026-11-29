"""O fluxo do Lírio, orquestrado com LangGraph. Adaptado do Atlas AI (Apostila 08, Etapa 6).

Cada nó é uma função que recebe o estado e devolve só os campos que alterou.
As decisões de roteamento são tomadas por código, a partir do estado; o modelo
participa de três nós (reformular, avaliar e gerar), mas não escolhe o caminho.

O que há de novo em relação ao Atlas AI:
  - o nó "triagem", logo depois de "preparar": sinal de alerta -> resposta fixa de urgência,
    sem consultar o modelo; e pedido de medicamento/dose -> resposta fixa de encaminhamento;
  - o prompt de identidade do Lírio (prompts.py);
  - mensagens finais acolhedoras e a decisão "urgencia".
"""
import logging
import re
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from lirio.config import Config
from lirio.prompts import AVALIAR, REFORMULAR, RESPONDER, formatar_trechos
from lirio.triagem import MSG_MEDICACAO, classificar, pede_medicacao


log = logging.getLogger(__name__)

# Perfuração tem duas versões na base (adulta e infantil), com preço, idade e cuidados diferentes.
# Se a cliente fala de perfuração sem dizer qual, o Lírio pergunta, em vez de escolher uma.
_PERFURACAO = re.compile(r"perfur|furo|furar|furinho|brinco|piercing", re.I)
_PUBLICO = re.compile(r"beb[eê]|bebe|neném|nenem|nenê|infantil|crian[cç]a|filh[oa]|rec[eé]m|"
                      r"menin[oa]|adult|pequen[oa]|minha orelha|meu furo|\bpra mim\b|\bpara mim\b", re.I)
MSG_QUAL_PERFURACAO = ("Posso te ajudar com isso! Sua dúvida é sobre a perfuração auricular "
                       "infantil (de bebê) ou a adulta? Me diga qual das duas e eu explico.")


def perfuracao_sem_publico(texto: str) -> bool:
    return bool(_PERFURACAO.search(texto)) and not _PUBLICO.search(texto)

CITACAO = re.compile(r"\[(\d+)\]")
VEREDITOS = {"RESPONDER": "responder", "ESCLARECER": "esclarecer",
             "SEM_EVIDENCIA": "sem_evidencia"}
MSG_SEM_EVIDENCIA = ("Não encontrei nas orientações do Instituto Lírios informação suficiente "
                     "para responder com segurança. Para essa dúvida, o melhor é falar com a "
                     "nossa equipe.")
MSG_MUITA_DEMANDA = ("Estou com muitas perguntas ao mesmo tempo. Espere cerca de um minuto e "
                     "pergunte de novo, ou fale com a nossa equipe.")
MSG_FALHA = ("Não consegui responder agora, por uma falha técnica. Tente de novo em instantes "
             "ou fale com a nossa equipe.")


class EstadoLirio(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]  # a conversa, acumulada entre turnos
    pergunta: str          # a pergunta deste turno, como a cliente escreveu
    consulta: str          # a pergunta reescrita, usada na busca
    trechos: list[dict]    # o que a recuperação devolveu
    decisao: str           # para onde o fluxo vai
    resposta: str
    fontes: list[str]
    alerta: str            # nome do sinal de alerta, se a triagem disparou
    tentativas: int        # quantas vezes o nó gerar já rodou neste turno
    erro: str


def construir_grafo(base, modelo, config: Config, checkpointer=None):

    def preparar(estado: EstadoLirio) -> dict:
        pergunta = estado["messages"][-1].content.strip()
        limpo = {"pergunta": pergunta, "consulta": pergunta, "trechos": [], "resposta": "",
                 "fontes": [], "alerta": "", "tentativas": 0, "erro": ""}
        if not pergunta or len(pergunta) > 1000:
            return {**limpo, "decisao": "invalida",
                    "resposta": "Escreva sua dúvida com texto, de até 1000 caracteres."}
        return {**limpo, "decisao": "ok"}

    def triagem(estado: EstadoLirio) -> dict:
        """Regras, sem modelo. Na dúvida, dispara: falso alarme custa pouco."""
        sinal = classificar(estado["pergunta"])
        if sinal:                       # decisao: "urgencia" (vermelho) ou "atencao" (amarelo)
            return {"decisao": sinal["nivel"], "alerta": f"{sinal['nome']} ({sinal['sujeito']})",
                    "resposta": sinal["mensagem"]}
        if pede_medicacao(estado["pergunta"]):
            return {"decisao": "medicacao", "resposta": MSG_MEDICACAO}
        return {"decisao": "ok"}

    def reformular(estado: EstadoLirio) -> dict:
        anteriores = estado["messages"][:-1][-6:]
        if not anteriores:                     # primeira pergunta: nada a reescrever
            return {}
        historico = "\n".join(f"{'Cliente' if m.type == 'human' else 'Lírio'}: {m.content}"
                              for m in anteriores)
        try:
            r = modelo.invoke([SystemMessage(REFORMULAR), HumanMessage(
                f"Histórico:\n{historico}\n\nÚltima pergunta: {estado['pergunta']}")])
        except Exception as e:                 # sem reescrita, segue com a pergunta original
            log.warning("Reformulação falhou: %s", type(e).__name__)
            return {}
        return {"consulta": r.content.strip() or estado["pergunta"]}

    def publico(estado: EstadoLirio) -> dict:
        """Perfuração sem dizer se é adulta ou infantil: pergunta antes de buscar."""
        conversa = estado["pergunta"] + " " + estado.get("consulta", "") + " " + " ".join(
            m.content for m in estado["messages"][:-1][-6:] if m.type == "human")
        if perfuracao_sem_publico(conversa):
            return {"decisao": "esclarecer", "resposta": MSG_QUAL_PERFURACAO, "fontes": []}
        return {"decisao": "ok"}

    def recuperar(estado: EstadoLirio) -> dict:
        try:
            trechos = base.buscar(estado["consulta"], config.k)
        except Exception as e:
            log.error("Falha na recuperação: %s", type(e).__name__)
            return {"erro": f"recuperação: {type(e).__name__}"}
        return {"trechos": [t.como_dict() for t in trechos]}

    def avaliar(estado: EstadoLirio) -> dict:
        if estado.get("erro"):
            return {"decisao": "falha"}
        trechos = estado["trechos"]
        # abaixo do mínimo: nem chama o modelo. Na zona cinzenta (mínimo até o limiar), o modelo julga.
        if not trechos or trechos[0]["similaridade"] < config.limiar_minimo:
            return {"decisao": "sem_evidencia"}
        try:
            r = modelo.invoke([SystemMessage(AVALIAR), HumanMessage(
                f"Trechos:\n{formatar_trechos(trechos)}\n\nPergunta: {estado['consulta']}")])
        except Exception as e:
            return {"decisao": "falha", "erro": f"modelo: {type(e).__name__}"}
        palavras = r.content.strip().upper().split()
        veredito = palavras[0].strip(".:") if palavras else ""
        return {"decisao": VEREDITOS.get(veredito, "sem_evidencia")}  # inválido: conservador

    def gerar(estado: EstadoLirio) -> dict:
        aviso = ""
        if estado.get("tentativas", 0) > 0:
            aviso = ("\n\nA resposta anterior foi rejeitada por não citar corretamente os "
                     "trechos. Cite o número do trecho, entre colchetes, após cada afirmação.")
        try:
            r = modelo.invoke([SystemMessage(RESPONDER), HumanMessage(
                f"Trechos:\n{formatar_trechos(estado['trechos'])}\n\n"
                f"Pergunta: {estado['consulta']}\n\nLembre: seja completa e inclua todas as "
                f"informações relacionadas que estão nos trechos.{aviso}")])
        except Exception as e:
            return {"decisao": "falha", "erro": f"modelo: {type(e).__name__}"}
        return {"resposta": r.content.strip(), "tentativas": estado.get("tentativas", 0) + 1}

    def verificar(estado: EstadoLirio) -> dict:
        if estado.get("erro"):
            return {"decisao": "falha"}
        resposta, trechos = estado["resposta"], estado["trechos"]
        if "NAO_ENCONTREI" in resposta:
            return {"decisao": "sem_evidencia"}
        citados = {int(n) for n in CITACAO.findall(resposta)}
        if citados and all(1 <= n <= len(trechos) for n in citados):
            fontes = sorted({trechos[n - 1]["referencia"] for n in citados})
            return {"decisao": "respondida", "fontes": fontes}
        if estado["tentativas"] < config.max_tentativas:
            return {"decisao": "regenerar"}
        return {"decisao": "sem_evidencia"}

    def sem_evidencia(estado: EstadoLirio) -> dict:
        return {"resposta": MSG_SEM_EVIDENCIA, "fontes": []}

    def esclarecer(estado: EstadoLirio) -> dict:
        titulos = getattr(base, "titulos", {})
        locais = sorted({titulos.get(t["referencia"].split(", p.")[0], t["referencia"])
                         for t in estado["trechos"]})
        return {"resposta": "Sua dúvida pode se referir a assuntos diferentes. Encontrei "
                            f"orientações sobre: {'; '.join(locais)}. "
                            "Sobre qual deles você quer saber?", "fontes": []}

    def falha(estado: EstadoLirio) -> dict:
        log.error("Turno encerrado por falha: %s", estado.get("erro"))
        if "RateLimit" in (estado.get("erro") or ""):
            return {"resposta": MSG_MUITA_DEMANDA, "fontes": []}
        return {"resposta": MSG_FALHA, "fontes": []}

    def finalizar(estado: EstadoLirio) -> dict:
        texto = estado["resposta"]
        if estado.get("fontes"):
            texto += "\n\nFontes: " + "; ".join(estado["fontes"])
        return {"messages": [AIMessage(texto)]}

    g = StateGraph(EstadoLirio)
    for no in (preparar, triagem, reformular, publico, recuperar, avaliar, gerar, verificar,
               sem_evidencia, esclarecer, falha, finalizar):
        g.add_node(no.__name__, no)

    g.add_edge(START, "preparar")
    g.add_conditional_edges("preparar", lambda e: e["decisao"],
                            {"ok": "triagem", "invalida": "finalizar"})
    g.add_conditional_edges("triagem", lambda e: e["decisao"],
                            {"ok": "reformular", "urgencia": "finalizar", "atencao": "finalizar",
                             "medicacao": "finalizar"})
    g.add_edge("reformular", "publico")
    g.add_conditional_edges("publico", lambda e: e["decisao"],
                            {"ok": "recuperar", "esclarecer": "finalizar"})
    g.add_edge("recuperar", "avaliar")
    g.add_conditional_edges("avaliar", lambda e: e["decisao"],
                            {"responder": "gerar", "esclarecer": "esclarecer",
                             "sem_evidencia": "sem_evidencia", "falha": "falha"})
    g.add_edge("gerar", "verificar")
    g.add_conditional_edges("verificar", lambda e: e["decisao"],
                            {"respondida": "finalizar", "regenerar": "gerar",
                             "sem_evidencia": "sem_evidencia", "falha": "falha"})
    for no in ("sem_evidencia", "esclarecer", "falha"):
        g.add_edge(no, "finalizar")
    g.add_edge("finalizar", END)
    return g.compile(checkpointer=checkpointer)


def perguntar(grafo, pergunta: str, sessao: str = "padrao") -> dict:
    """Executa um turno da conversa. 'sessao' separa conversas no checkpointer."""
    estado = grafo.invoke(
        {"messages": [HumanMessage(pergunta)]},
        config={"configurable": {"thread_id": sessao}, "recursion_limit": 25,
                "run_name": "lirio-turno", "tags": ["lirio"]},
    )
    return {chave: estado.get(chave) for chave in
            ("resposta", "decisao", "fontes", "trechos", "consulta", "tentativas", "erro", "alerta")}
