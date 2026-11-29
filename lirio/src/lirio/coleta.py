"""Coleta guiada de informações para a Dra. (sem IA, sem gravar nada).

Depois de um aviso de urgência ou atenção, a cliente PODE responder perguntas curtas. O Lírio monta
um resumo e coloca no link do WhatsApp da Dra.; só vai se a própria cliente apertar enviar. O Lírio
não interpreta as respostas (não diz se "39 graus é grave"): só organiza e repassa.

As perguntas abaixo são editáveis: para trocar ou incluir uma, altere as fichas deste arquivo.
Cada pergunta: (id, texto, tipo, opções). Tipos: "texto" ou "opcoes".
"""
from urllib.parse import quote

P_TEMP = ("temperatura", "Qual a temperatura medida, em °C?", "texto", [])
P_COMO = ("como_mediu", "Como mediu?", "opcoes",
          ["Axila", "Testa (termômetro de infravermelho)", "Ouvido", "Boca", "Retal", "Ainda não medi"])
P_TEMPO = ("tempo", "Há quanto tempo está assim?", "texto", [])
P_OUTROS = ("outros", "Percebeu mais alguma coisa? Descreva com suas palavras.", "texto", [])
P_PROC = ("procedimento", "Fez perfuração, aplicação ou outro procedimento recentemente? Qual e quando?",
          "texto", [])
P_IDADE = ("idade", "Quantos dias ou meses tem o bebê?", "texto", [])
P_SEMANAS = ("semanas", "Está grávida? De quantas semanas?", "texto", [])
P_MAMA = ("mamando", "O bebê está aceitando mamar ou comer?", "opcoes",
          ["Normalmente", "Menos que o normal", "Não está aceitando"])
P_O_QUE = ("o_que", "O que você observou? Descreva.", "texto", [])

FICHAS = {
    ("febre", "bebe"): ("Bebê com febre", [P_IDADE, P_TEMP, P_COMO, P_TEMPO, P_MAMA, P_OUTROS, P_PROC]),
    ("febre", "mulher"): ("Febre", [P_SEMANAS, P_TEMP, P_COMO, P_TEMPO, P_OUTROS, P_PROC]),
    ("generico", "bebe"): ("Dúvida urgente sobre o bebê", [P_IDADE, P_O_QUE, P_TEMPO, P_OUTROS]),
    ("generico", "mulher"): ("Sinal de alerta", [P_SEMANAS, P_O_QUE, P_TEMPO, P_OUTROS]),
}


def _chave(sinal: str, sujeito: str) -> tuple[str, str]:
    sujeito = sujeito if sujeito in ("bebe", "mulher") else "mulher"
    return (sinal, sujeito) if (sinal, sujeito) in FICHAS else ("generico", sujeito)


def ficha_para(sinal: str, sujeito: str) -> dict:
    """Perguntas para a página: {'sinal','sujeito','titulo','perguntas':[...]}."""
    chave = _chave(sinal, sujeito)
    titulo, perguntas = FICHAS[chave]
    return {"sinal": chave[0], "sujeito": chave[1], "titulo": titulo,
            "perguntas": [{"id": i, "texto": t, "tipo": tp, "opcoes": op} for i, t, tp, op in perguntas]}


def montar_resumo(sinal: str, sujeito: str, relato: str, respostas: dict, whatsapp: str) -> dict:
    """Texto do resumo + link do WhatsApp. Ignora ids desconhecidos e corta textos longos."""
    chave = _chave(sinal, sujeito)
    titulo, perguntas = FICHAS[chave]
    linhas = ["Olá, Dra. Katlhen! Vim pelo assistente Lírio e quero passar algumas informações.",
              f"Assunto: {titulo}."]
    if relato and relato.strip():
        linhas.append(f"O que escrevi: \"{relato.strip()[:300]}\"")
    for pid, texto, _, _ in perguntas:
        valor = str((respostas or {}).get(pid, "")).strip()[:200]
        if valor:
            linhas.append(f"- {texto.rstrip('?').rstrip('.')}: {valor}")
    texto = "\n".join(linhas)
    base = f"https://wa.me/{whatsapp}" if whatsapp else "https://wa.me/"
    return {"texto": texto, "link": f"{base}?text={quote(texto)}"}
