"""TED 04 - Verificações complementares para a análise crítica.

1. Revisão metodológica da busca de hiperparâmetros: no script da TED 03 a
   GridSearchCV foi ajustada sobre os 448 registros (search.fit(X, y)), ou seja,
   incluindo o conjunto de teste. Aqui a busca é refeita SOMENTE no treino
   (313 registros) e o modelo resultante é avaliado no mesmo teste (135).
2. Desempenho do modelo final por faixa etária (verificação de viés),
   no conjunto de teste.

Executar a partir de trabalhos-big-data:  python scripts/ted04_verificacoes.py
Saídas: results/ted04_busca_somente_treino.json
        results/ted04_desempenho_por_faixa_etaria.csv
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, f1_score,
                             recall_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split

SEED = 42
BASE = Path(__file__).resolve().parent.parent
FEATURES = ["Age", "SystolicBP", "DiastolicBP", "BS", "BodyTemp", "HeartRate"]
TARGET = "RiskLevel"

df = pd.read_csv(BASE / "data" / "raw" / "Maternal Health Risk Data Set.csv")
df = df.drop_duplicates().reset_index(drop=True)
df = df[df["HeartRate"] != 7].reset_index(drop=True)
df = df[df["Age"] >= 12].reset_index(drop=True)
assert len(df) == 448
X, y = df[FEATURES], df[TARGET]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.30, stratify=y, random_state=SEED)

grid = {"n_estimators": [200, 400], "max_depth": [None, 8, 12],
        "min_samples_leaf": [1, 2, 4], "max_features": ["sqrt", 0.5]}


def avaliar(modelo):
    modelo.fit(X_tr, y_tr)
    p = modelo.predict(X_te)
    return p, {
        "acuracia": round(accuracy_score(y_te, p), 4),
        "acuracia_balanceada": round(balanced_accuracy_score(y_te, p), 4),
        "f1_macro": round(f1_score(y_te, p, average="macro"), 4),
        "revocacao_mid": round(recall_score(y_te, p, labels=["mid risk"], average="macro"), 4),
        "revocacao_high": round(recall_score(y_te, p, labels=["high risk"], average="macro"), 4),
    }


# (a) configuração publicada na TED 03 (busca feita com os 448 registros)
rf_ted03 = RandomForestClassifier(n_estimators=200, max_depth=12, min_samples_leaf=4,
                                  max_features="sqrt", class_weight="balanced_subsample",
                                  random_state=SEED, n_jobs=-1)
pred_ted03, met_ted03 = avaliar(rf_ted03)

# (b) busca refeita somente no treino
busca = GridSearchCV(RandomForestClassifier(class_weight="balanced_subsample",
                                            random_state=SEED, n_jobs=-1),
                     grid, scoring="f1_macro",
                     cv=StratifiedKFold(5, shuffle=True, random_state=SEED), n_jobs=-1)
busca.fit(X_tr, y_tr)
_, met_treino = avaliar(busca.best_estimator_)

saida = {
    "configuracao_ted03": {"parametros": {"n_estimators": 200, "max_depth": 12,
                                           "min_samples_leaf": 4, "max_features": "sqrt"},
                           "teste": met_ted03},
    "busca_somente_treino": {"parametros": busca.best_params_,
                             "f1_macro_cv_treino": round(busca.best_score_, 4),
                             "teste": met_treino},
}
(BASE / "results" / "ted04_busca_somente_treino.json").write_text(
    json.dumps(saida, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
print(json.dumps(saida, indent=2, ensure_ascii=False, default=str))

# (c) desempenho por faixa etária (modelo da TED 03, conjunto de teste)
faixas = pd.cut(X_te["Age"], bins=[0, 19, 34, 200], labels=["12 a 19", "20 a 34", "35 ou mais"])
linhas = []
for faixa in ["12 a 19", "20 a 34", "35 ou mais"]:
    m = (faixas == faixa).to_numpy()
    yt, yp = y_te.to_numpy()[m], pred_ted03[m]
    n_high = int((yt == "high risk").sum())
    linhas.append({
        "faixa_etaria": faixa,
        "n_teste": int(m.sum()),
        "n_high_risk": n_high,
        "acuracia": round(accuracy_score(yt, yp), 3),
        "revocacao_high": round(float(((yp == "high risk") & (yt == "high risk")).sum() / n_high), 3)
        if n_high else np.nan,
    })
tab = pd.DataFrame(linhas)
tab.to_csv(BASE / "results" / "ted04_desempenho_por_faixa_etaria.csv", index=False)
print(tab.to_string(index=False))
