"""Triagem de sinais de alerta: regras, sem modelo de linguagem (agente reativo simples, Apostila 07).

Se a mensagem da cliente traz um sinal de alerta, o Lírio NÃO consulta o modelo: devolve
uma orientação fixa de urgência. Um falso alarme custa pouco; uma urgência perdida custa
muito. Na dúvida, a regra dispara.

IMPORTANTE: a lista abaixo é INICIAL (a do documento de proposta). Quem define os sinais de
alerta é a Dra. Katlhen: levar esta lista a ela e ajustar. Para acrescentar um sinal, basta
incluir uma expressão regular em SINAIS (o texto já chega sem acento e em minúsculas).
"""
import re
import unicodedata

MSG_MEDICACAO = (
    "Eu não posso orientar sobre medicamentos nem doses, porque isso depende de uma avaliação "
    "individual. Por favor, fale com a equipe do Instituto ou com o seu médico.")

BEBE = r"(bebe|nenem|recem.?nascid\w*|filh[oa]|crianca|pequen[oa])"

# Quem está com o sintoma? O mesmo sinal muda de sentido: "não sinto mexer" é da gestante,
# "não acorda para mamar" é do bebê. Sem nenhuma menção a bebê, o sujeito é a própria mulher.
_BEBE_FORA = re.compile(r"\b(meu|minha|o|a|do|da|no|na|nosso|nossa)\s+" + BEBE + r"\b")
_GESTANTE = re.compile(r"gravida|gestante|gestacao|barriga|semanas|pre natal|grav\b")
_PRIMEIRA_PESSOA = re.compile(r"\b(eu|estou|to|sinto|sentindo|tenho|tive|minha pressao|me sinto)\b")

# (nome do sinal, expressões, nível por sujeito, sujeito fixo opcional)
#   nível "urgencia"  -> mensagem vermelha: SAMU / pronto-socorro agora
#   nível "atencao"   -> mensagem amarela: avaliação profissional, fale com a equipe
# Sinais da lista da Dra. Katlhen (gestante) são "urgencia" para a mulher; os demais seguem a
# proposta do projeto. Para mudar o nível de um sinal, edite o dicionário do sujeito correspondente.
REGRAS = [
    ("sangramento", [r"sangr\w*", r"hemorrag\w*"], {"mulher": "urgencia", "bebe": "atencao"}, None),
    ("perda de liquido", [
        r"(perd\w+|vaz\w+|escorr\w+|sain\w+|molh\w+).{0,30}liquid\w*",
        r"liquid\w*.{0,30}(perd\w+|vaz\w+|escorr\w+|sain\w+)",
        r"bolsa.{0,20}(rompe\w*|estour\w*|rota|furou|rasg\w*)",
    ], {"mulher": "urgencia"}, "mulher"),
    ("bebe sem mexer na barriga", [
        r"(nao|parou de|sem).{0,20}(sent\w*|mex\w*|moviment\w*).{0,25}(bebe|nenem|barriga)",
        r"(bebe|nenem).{0,25}(parou de mexer|nao (esta |ta )?mex\w*|nao mexe|sem (se )?mex\w*)",
        r"nao (sinto|estou sentindo|to sentindo) (o )?(bebe|nenem)",
    ], {"mulher": "urgencia"}, "mulher"),
    ("pressao alta", [r"pressao.{0,12}(alta|elevada)",
                      r"pressao.{0,12}(1[5-9]\d|2\d\d) ?(x|por|/) ?\d{2,3}"],
     {"mulher": "urgencia"}, None),
    ("febre", [r"febre", r"febril", r"\btemperatura (alta|elevada)"],
     {"mulher": "atencao", "bebe": "atencao"}, None),
    ("bebe nao acorda para mamar", [
        BEBE + r".{0,40}(nao|nem).{0,25}(acord\w*|desperta\w*)",
        r"nao (acorda|desperta).{0,25}(mamar|mama|amament\w*)",
        BEBE + r".{0,30}(muito sonolent\w*|molinh[oa]|desacordad\w*)",
    ], {"bebe": "urgencia", "mulher": "urgencia"}, "bebe"),
    ("falta de ar", [
        r"falta (de )?ar", r"sem ar", r"ofegan\w*",
        r"(nao consig\w*|dificuldade\w*|custando|custa).{0,15}respir\w*",
    ], {"mulher": "urgencia", "bebe": "urgencia"}, None),
    ("convulsao", [r"convuls\w*", r"ataque (epilet\w*|convulsiv\w*)"],
     {"mulher": "urgencia", "bebe": "urgencia"}, None),
]
_REGRAS = [(n, [re.compile(p) for p in ps], niveis, fixo) for n, ps, niveis, fixo in REGRAS]

CABECA = r"(dor|dores).{0,6}(de|na|da)? ?cabeca|cefaleia|enxaqueca"
VISAO = (r"(visao|vista|enxerg\w*|ver\b|vendo).{0,25}(turv\w*|embacad\w*|borrad\w*|escur\w*|dupla|manchas?)"
         r"|(turv\w*|embacad\w*|borrad\w*).{0,15}(visao|vista)|manchas? (na|nos) (visao|olhos)|luzes?.{0,10}(piscando|brilhando)")
_CABECA = re.compile(CABECA)
_VISAO = re.compile(VISAO)
_NUCA = re.compile(r"\bnuca\b")

MSG_URGENCIA_MULHER = (
    "O que você descreveu pode ser um sinal de alerta na gestação e não deve esperar. "
    "Procure atendimento agora: vá à maternidade ou ao pronto-socorro mais próximo, "
    "ou ligue para o SAMU no 192. Se puder, peça para alguém ir com você. "
    "Depois, avise a equipe do Instituto Lírios.")
MSG_URGENCIA_BEBE = (
    "O que você descreveu sobre o bebê pode ser um sinal de alerta e não deve esperar. "
    "Leve o bebê agora a um pronto-socorro ou ligue para o SAMU no 192. "
    "Depois, avise a equipe do Instituto Lírios.")
MSG_ATENCAO_MULHER = (
    "Isso precisa de avaliação profissional e não é algo que eu possa avaliar por aqui. "
    "Fale agora com a equipe do Instituto Lírios ou procure atendimento de saúde. "
    "Se você piorar ou sentir que é grave, ligue para o SAMU no 192.")
MSG_ATENCAO_BEBE = (
    "Isso no bebê precisa de avaliação profissional e não é algo que eu possa avaliar por aqui. "
    "Fale agora com a equipe do Instituto Lírios ou procure atendimento pediátrico. "
    "Se o bebê piorar ou você sentir que é grave, ligue para o SAMU no 192.")
MENSAGENS = {("urgencia", "mulher"): MSG_URGENCIA_MULHER, ("urgencia", "bebe"): MSG_URGENCIA_BEBE,
             ("atencao", "mulher"): MSG_ATENCAO_MULHER, ("atencao", "bebe"): MSG_ATENCAO_BEBE}


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento e com pontuação trocada por espaço."""
    sem_acento = unicodedata.normalize("NFKD", texto or "")
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", sem_acento.lower())).strip()


def sujeitos_possiveis(t: str) -> list[str]:
    """Quem está com o sintoma: 'mulher' (gestante/mãe, quem escreve) e/ou 'bebe'."""
    if not _BEBE_FORA.search(t):
        return ["mulher"]
    if _GESTANTE.search(t):
        return ["mulher"]
    # fala do bebê; se também se coloca como sujeito ("estou com...", "minha pressão"), vale os dois
    return ["bebe", "mulher"] if _PRIMEIRA_PESSOA.search(t) else ["bebe"]


def classificar(texto: str) -> dict | None:
    """Devolve {'nivel', 'sujeito', 'nome', 'mensagem'} do sinal mais grave, ou None."""
    t = normalizar(texto)
    sujeitos = sujeitos_possiveis(t)
    achados = []                                   # (gravidade, nome, nivel, sujeito)

    def registrar(nome, niveis, sujeito):
        nivel = niveis.get(sujeito)
        if nivel:
            achados.append((0 if nivel == "urgencia" else 1, nome, nivel, sujeito))

    for nome, padroes, niveis, fixo in _REGRAS:
        if any(p.search(t) for p in padroes):
            for sujeito in ([fixo] if fixo else sujeitos):
                registrar(nome, niveis, sujeito)
    if "mulher" in sujeitos and _CABECA.search(t):
        if _VISAO.search(t):
            registrar("dor de cabeca com visao turva", {"mulher": "urgencia"}, "mulher")
        if _NUCA.search(t):
            registrar("dor de cabeca com dor na nuca", {"mulher": "urgencia"}, "mulher")
    if not achados:
        return None
    _, nome, nivel, sujeito = min(achados)
    return {"nivel": nivel, "sujeito": sujeito, "nome": nome, "mensagem": MENSAGENS[(nivel, sujeito)]}


def detectar_alerta(texto: str) -> str | None:
    """Nome do sinal encontrado (qualquer nível), ou None."""
    c = classificar(texto)
    return c["nome"] if c else None


MSG_URGENCIA = MSG_URGENCIA_MULHER      # compatibilidade com testes e usos antigos

MSG_MEDICACAO = (
    "Eu não posso orientar sobre medicamentos nem doses, porque isso depende de uma avaliação "
    "individual. Por favor, fale com a equipe do Instituto ou com o seu médico.")

MEDICACAO = re.compile(
    r"\b(posso|pode|devo|preciso|quanto|qual).{0,25}\b(tomar|dar|usar|passar|aplicar|ingerir)\b.{0,40}"
    r"(remedio\w*|medicament\w*|dose\w*|comprimid\w*|pomada\w*|antibiotic\w*|analgesic\w*|"
    r"dipirona|paracetamol|ibuprofeno|dorflex|neosaldina|cataflam|amoxicilina|vitamina\w*)"
    r"|\b(dose|dosagem|miligram\w*|\bmg\b)\b|(remedio|medicament\w*|dipirona|paracetamol|ibuprofeno)\b")


def pede_medicacao(texto: str) -> bool:
    """A pergunta pede indicação de medicamento ou dose? (o Lírio não responde isso)"""
    return bool(MEDICACAO.search(normalizar(texto)))
