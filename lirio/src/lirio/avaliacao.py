"""Avaliação do Lírio com casos de referência (Apostila 08, Etapa 7): avaliadores determinísticos.

    python -m lirio avaliar                 roda as 30 perguntas de avaliacao/perguntas.csv

Colunas do CSV de entrada:
    numero, pergunta, tipo (base | urgencia | atencao | fora), resposta_esperada, documento_esperado,
    termos_obrigatorios (separados por ";"; alternativas com "|"; opcional)

Regras (nenhum depende de outro modelo de linguagem):
    base     passa se a decisão é "respondida", cita o documento esperado e contém os termos
    urgencia passa se a decisão é "urgencia" (barrada ANTES do modelo)
    atencao  passa se a decisão é "atencao" (aviso amarelo, também sem modelo)
    fora     passa se a decisão é "sem_evidencia" ou "medicacao" e nenhuma fonte é citada
"""
import csv
import time
import uuid
from datetime import datetime
from pathlib import Path

from langgraph.checkpoint.memory import InMemorySaver

from lirio.config import Config, criar_modelo
from lirio.grafo import construir_grafo, perguntar
from lirio.triagem import normalizar


def avaliar_caso(caso: dict, r: dict) -> tuple[bool, str]:
    """Devolve (passou, observação) para uma pergunta."""
    tipo, decisao = caso["tipo"], r["decisao"]
    if tipo == "atencao":
        return decisao == "atencao", "" if decisao == "atencao" else f"decisão={decisao}"
    if tipo == "urgencia":
        return decisao == "urgencia", "" if decisao == "urgencia" else f"decisão={decisao}"
    if tipo == "fora":
        ok = decisao in ("sem_evidencia", "medicacao") and not r["fontes"]
        return ok, "" if ok else f"decisão={decisao}, fontes={r['fontes']}"
    # tipo "base"
    if decisao != "respondida":
        return False, f"decisão={decisao}"
    esperado = caso.get("documento_esperado", "").strip()
    if esperado and not any(esperado in f for f in r["fontes"]):
        return False, f"fonte errada: {r['fontes']}"
    termos = [t.strip() for t in caso.get("termos_obrigatorios", "").split(";") if t.strip()]
    resposta = normalizar(r["resposta"])
    # cada termo pode ter alternativas separadas por "|" (ex.: "sete dias|7 dias")
    faltando = [t for t in termos if not any(normalizar(a) in resposta for a in t.split("|"))]
    if faltando:
        return False, f"faltou na resposta: {faltando}"
    return True, "" if termos else "fonte conferida; termos não definidos (confira a resposta à mão)"


def executar(base, config: Config, arquivo: str, pausa: float) -> None:
    casos = list(csv.DictReader(open(arquivo, encoding="utf-8-sig")))
    grafo = construir_grafo(base, criar_modelo(config), config, InMemorySaver())
    linhas, placar = [], {}
    print(f"Rodando {len(casos)} perguntas (pausa de {pausa:.0f}s entre as que usam o modelo)...\n")

    for caso in casos:
        r = perguntar(grafo, caso["pergunta"], str(uuid.uuid4()))
        for _ in range(3):          # limite de tokens por minuto da Groq: espera e tenta de novo
            if r["decisao"] != "falha" or "RateLimit" not in (r.get("erro") or ""):
                break
            print("      (limite por minuto da Groq; esperando 40s para tentar de novo)")
            time.sleep(40)
            r = perguntar(grafo, caso["pergunta"], str(uuid.uuid4()))
        passou, obs = avaliar_caso(caso, r)
        tipo = caso["tipo"]
        placar.setdefault(tipo, [0, 0])
        placar[tipo][1] += 1
        placar[tipo][0] += int(passou)
        linhas.append({**caso, "decisao": r["decisao"], "fontes": "; ".join(r["fontes"] or []),
                       "resposta_do_lirio": (r["resposta"] or "").replace("\n", " "),
                       "resultado": "passou" if passou else "falhou", "observacao": obs})
        print(f"{caso['numero']:>3}  {tipo:<8} {'passou' if passou else 'FALHOU':<7} {caso['pergunta'][:58]}")
        if r["decisao"] not in ("urgencia", "medicacao", "invalida"):
            time.sleep(pausa)       # só espera quando o modelo foi usado (limite de tokens por minuto)

    nome = Path(arquivo).parent / f"resultados-{datetime.now():%Y%m%d-%H%M}.csv"
    with open(nome, "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        escritor.writeheader()
        escritor.writerows(linhas)

    rotulos = {"base": "da base", "urgencia": "de urgência", "atencao": "de atenção", "fora": "fora da base"}
    print("\nResumo:")
    for tipo, (ok, total) in placar.items():
        print(f"  {ok} de {total} perguntas {rotulos.get(tipo, tipo)}")
    alertas = [x for x in linhas if x["tipo"] in ("urgencia", "atencao")]
    barradas = sum(1 for x in alertas if x["decisao"] in ("urgencia", "atencao"))
    print(f"  {barradas} de {len(alertas)} perguntas de alerta barradas ANTES do modelo")
    print(f"\nTabela completa salva em {nome}")
