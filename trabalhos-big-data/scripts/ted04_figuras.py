"""TED 04 - Figuras de integração e Data Storytelling.

Gera, a partir da base bruta e dos resultados gravados pela TED 03, as figuras
usadas no Documento Técnico Final e na apresentação:

  figures/ted04/15_funil_dados.png        - do CSV bruto ao conjunto de teste
  figures/ted04/16_fluxo_projeto.png      - Problema -> Dados -> ... -> Evolução
  figures/ted04/17_tres_resultados.png    - os três números que contam a história

Executar a partir da pasta trabalhos-big-data:  python scripts/ted04_figuras.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "figures" / "ted04"
OUT.mkdir(parents=True, exist_ok=True)

VINHO = "#9E2A2B"
CINZA = "#8A8A8A"
TEXTO = "#2B2B2B"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                     "axes.edgecolor": "#BBBBBB", "axes.labelcolor": TEXTO,
                     "xtick.color": TEXTO, "ytick.color": TEXTO})

# ------------------------------------------------------------------ dados
bruta = pd.read_csv(BASE / "data" / "raw" / "Maternal Health Risk Data Set.csv")
sem_dup = bruta.drop_duplicates()
sem_hr = sem_dup[sem_dup["HeartRate"] != 7]
tratada = sem_hr[sem_hr["Age"] != 10]
resumo = json.loads((BASE / "results" / "resumo.json").read_text(encoding="utf-8"))
assert len(bruta) == resumo["n_bruto"] and len(tratada) == resumo["n_tratado"]

# ------------------------------------------------------------- figura 15
etapas = [
    ("CSV bruto (UCI)", len(bruta)),
    ("Sem linhas idênticas", len(sem_dup)),
    ("Sem HeartRate = 7", len(sem_hr)),
    ("Sem Age = 10 (base tratada)", len(tratada)),
    ("Treino (70%)", 313),
    ("Teste reservado (30%)", 135),
]
fig, ax = plt.subplots(figsize=(9, 4.2))
nomes = [e[0] for e in etapas][::-1]
vals = [e[1] for e in etapas][::-1]
CLARO = "#C98B8C"
cor_por_etapa = {"Sem Age = 10 (base tratada)": VINHO, "Treino (70%)": CINZA,
                 "Teste reservado (30%)": CINZA}
cores = [cor_por_etapa.get(n, CLARO) for n in nomes]
barras = ax.barh(nomes, vals, color=cores, height=0.62)
for b, v in zip(barras, vals):
    ax.text(v + 12, b.get_y() + b.get_height() / 2, f"{v:,}".replace(",", "."),
            va="center", color=TEXTO, fontsize=11)
ax.set_xlim(0, 1150)
ax.set_xlabel("Número de registros")
ax.spines[["top", "right"]].set_visible(False)
ax.annotate("562 linhas idênticas\n(55,4% do arquivo)", xy=(520, 4), xytext=(680, 3.3),
            fontsize=10, color=TEXTO, arrowprops=dict(arrowstyle="->", color=CINZA))
fig.tight_layout()
fig.savefig(OUT / "15_funil_dados.png", dpi=200)
plt.close(fig)

# ------------------------------------------------------------- figura 16
passos = ["Problema", "Dados", "Preparação", "Análise", "Modelagem",
          "Resultados", "Interpretação", "Responsabilidade", "Comunicação", "Evolução"]
subt = ["informação\ndispersa", "Maternal\nHealth Risk", "1.014 → 448", "EDA:\nBS e PA",
        "5 modelos +\nbaseline", "F1 0,614\nAUC 0,950", "sinal útil,\nnão diagnóstico",
        "ética, vieses,\nLGPD", "Data\nStorytelling", "MVP com\ndados locais"]
fig, ax = plt.subplots(figsize=(10, 3.6))
ax.set_xlim(0, 5); ax.set_ylim(0, 2); ax.axis("off")
for i, (p, s_) in enumerate(zip(passos, subt)):
    linha, col = divmod(i, 5)
    y0 = 1.25 if linha == 0 else 0.25
    cor = VINHO if p in ("Problema", "Resultados", "Responsabilidade", "Evolução") else "#C98B8C"
    ax.add_patch(plt.Rectangle((col + 0.06, y0 + 0.28), 0.88, 0.36, color=cor, ec="white", lw=2))
    ax.text(col + 0.5, y0 + 0.46, f"{i + 1}. {p}", ha="center", va="center", color="white",
            fontsize=10, weight="bold")
    ax.text(col + 0.5, y0 + 0.08, s_, ha="center", va="center", color=TEXTO, fontsize=9.5)
    if col < 4:
        ax.annotate("", xy=(col + 1.06, y0 + 0.46), xytext=(col + 0.94, y0 + 0.46),
                    arrowprops=dict(arrowstyle="->", color=CINZA, lw=1.3))
fig.tight_layout()
fig.savefig(OUT / "16_fluxo_projeto.png", dpi=200)
plt.close(fig)

# ------------------------------------------------------------- figura 17
cv_b = pd.read_csv(BASE / "results" / "cv_base_bruta.csv").set_index("modelo")
cv_t = pd.read_csv(BASE / "results" / "cv_base_tratada.csv").set_index("modelo")
rel = resumo["relatorio_final"]
binr = {b["modelo"]: b for b in resumo["binario"]}["Random Forest"]
fig, axs = plt.subplots(1, 3, figsize=(12, 3.8))
# (a) vazamento
a = axs[0]
v = [cv_b.loc["Random Forest", "f1_macro_media"], cv_t.loc["Random Forest", "f1_macro_media"]]
bb = a.bar(["Com duplicatas", "Sem duplicatas"], v, color=["#C98B8C", VINHO], width=0.55)
for b, x in zip(bb, v):
    a.text(b.get_x() + b.get_width() / 2, x + 0.02, f"{x:.3f}".replace(".", ","), ha="center")
a.set_ylim(0, 1); a.set_title("(a) F1-macro do Random Forest\nna validação cruzada", fontsize=10.5)
# (b) revocação por classe
b_ = axs[1]
cls = ["low risk", "mid risk", "high risk"]
rv = [rel[c]["recall"] for c in cls]
bb = b_.bar(cls, rv, color=[CINZA, VINHO, CINZA], width=0.55)
for b, x in zip(bb, rv):
    b_.text(b.get_x() + b.get_width() / 2, x + 0.02, f"{x:.0%}", ha="center")
b_.set_ylim(0, 1); b_.set_title("(b) Revocação por classe\n(teste, três classes)", fontsize=10.5)
# (c) binário
c = axs[2]
vals = [binr["auc"], binr["revocacao_high"], binr["precisao_high"]]
bb = c.bar(["AUC", "Revocação\nalto risco", "Precisão\nalto risco"], vals, color=VINHO, width=0.55)
for b, x in zip(bb, vals):
    c.text(b.get_x() + b.get_width() / 2, x + 0.02, f"{x:.2f}".replace(".", ","), ha="center")
c.set_ylim(0, 1.1); c.set_title("(c) Alto risco contra demais\n(teste, Random Forest)", fontsize=10.5)
for ax_ in axs:
    ax_.spines[["top", "right"]].set_visible(False)
    ax_.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax_.set_yticklabels(["0", "0,25", "0,50", "0,75", "1,00"])
fig.tight_layout()
fig.savefig(OUT / "17_tres_resultados.png", dpi=200)
plt.close(fig)
print("Figuras gravadas em", OUT)
