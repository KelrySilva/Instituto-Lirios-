"""
TED 02 - Limpeza, Saneamento e Analise Exploratoria de Dados
Projeto: Instituto Lirios
Base de dados: Maternal Health Risk (UCI Machine Learning Repository)

Este script:
1. Carrega a base bruta (Maternal_Health_Risk_Data_Set.csv)
2. Inspeciona estrutura, tipos, ausentes e duplicatas
3. Aplica os tratamentos de limpeza definidos e justificados no
   Documento Tecnico do Projeto - Versao 2.0 (Secao 8)
4. Exporta a base tratada (maternal_health_risk_clean.csv)
5. Gera as estatisticas descritivas e os graficos usados na Secao 10 (EDA)
   do documento, salvando-os em ./figures/
"""

import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent   # raiz da pasta trabalhos-big-data
RAW_PATH = BASE_DIR / "data/raw/Maternal Health Risk Data Set.csv"
CLEAN_PATH = BASE_DIR / "data/processed/maternal_health_risk_clean.csv"
FIG_DIR = BASE_DIR / "figures" / "ted02"   # separado das figuras da TED 03

os.makedirs(CLEAN_PATH.parent, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)

sns.set_style("whitegrid")
plt.rcParams["figure.dpi"] = 140
PALETTE = {"low risk": "#8fbf7f", "mid risk": "#f2c14e", "high risk": "#d1495b"}
NUMERIC_COLS = ["Age", "SystolicBP", "DiastolicBP", "BS", "BodyTemp", "HeartRate"]


# ----------------------------------------------------------------------------
# 1. CARGA E INSPECAO INICIAL
# ----------------------------------------------------------------------------
def load_and_inspect(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    print("Shape:", df.shape)
    print("\nTipos de dados:\n", df.dtypes)
    print("\nValores ausentes por coluna:\n", df.isna().sum())
    print("\nRegistros duplicados (exatos):", df.duplicated().sum())
    print("\nCategorias de RiskLevel:", df["RiskLevel"].unique())
    return df


# ----------------------------------------------------------------------------
# 2. LIMPEZA E SANEAMENTO (ver Secao 8 do Documento Tecnico v2.0)
# ----------------------------------------------------------------------------
def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    n0 = len(df)

    # 2.1 Remocao de registros duplicados (exatos em todas as colunas).
    # Justificativa: 55,4% da base bruta era composta por linhas repetidas
    # (uma delas ate 27 vezes), sem identificador pessoal para distinguir repeticoes tecnicas
    # de pessoas diferentes. Opcao exploratoria: analisar combinacoes unicas.
    df = df.drop_duplicates().reset_index(drop=True)
    n1 = len(df)

    # 2.2 Remocao de frequencia cardiaca fisiologicamente impossivel (7 bpm).
    mask_hr = df["HeartRate"] == 7
    n_hr = int(mask_hr.sum())
    df = df[~mask_hr].reset_index(drop=True)
    n2 = len(df)

    # 2.3 Recorte exploratorio Age >= 12; idade 10 nao e erro comprovado.
    # Preservar arquivo bruto para comparar o efeito deste recorte.
    mask_age = df["Age"] < 12
    n_age = int(mask_age.sum())
    df = df[~mask_age].reset_index(drop=True)
    n3 = len(df)

    # 2.4 Ajuste de tipo de dado: RiskLevel -> categorica ordinal.
    df["RiskLevel"] = pd.Categorical(
        df["RiskLevel"], categories=["low risk", "mid risk", "high risk"], ordered=True
    )

    print(f"Original:                                  {n0}")
    print(f"Apos remover {n0 - n1} duplicatas exatas:            {n1}")
    print(f"Apos remover {n_hr} registro(s) de HeartRate invalido: {n2}")
    print(f"Apos remover {n_age} registro(s) de Age invalido:      {n3}")
    print("Combinacoes de medidas com rotulos diferentes:", (df.groupby(NUMERIC_COLS, observed=True)["RiskLevel"].nunique() > 1).sum())
    return df


# ----------------------------------------------------------------------------
# 3. ESTATISTICAS DESCRITIVAS E ANALISE EXPLORATORIA (Secao 10 do documento)
# ----------------------------------------------------------------------------
def descriptive_stats(df: pd.DataFrame) -> None:
    print("\nEstatisticas descritivas:\n", df[NUMERIC_COLS].describe().round(2))
    print("\nMatriz de correlacao:\n", df[NUMERIC_COLS].corr().round(2))
    print(
        "\nMedias por nivel de risco:\n",
        df.groupby("RiskLevel", observed=True)[NUMERIC_COLS].mean().round(2),
    )
    print(
        "\nProporcao de RiskLevel:\n",
        (df["RiskLevel"].value_counts(normalize=True) * 100).round(1),
    )


def plot_target_comparison(raw: pd.DataFrame, clean: pd.DataFrame) -> None:
    order = ["low risk", "mid risk", "high risk"]
    frame = pd.DataFrame({"Base bruta": raw.RiskLevel.value_counts(normalize=True).reindex(order)*100,
                          "Combinações únicas": clean.RiskLevel.value_counts(normalize=True).reindex(order)*100})
    ax = frame.plot.bar(figsize=(7, 4), color=["#7a5c46", "#8fbf7f"])
    ax.set(xlabel="RiskLevel", ylabel="Proporção (%)", title="Classes antes e depois da seleção exploratória")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/01_comparacao_classes.png")
    plt.close()


def plot_histograms(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    for ax, col in zip(axes.flat, NUMERIC_COLS):
        sns.histplot(df[col], kde=True, ax=ax, color="#7a5c46")
        ax.set_title(col)
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/02_histogramas.png")
    plt.close()


def plot_boxplots(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    for ax, col in zip(axes.flat, NUMERIC_COLS):
        sns.boxplot(y=df[col], ax=ax, color="#c9a882")
        ax.set_title(col)
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/03_boxplots.png")
    plt.close()


def plot_correlation(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    sns.heatmap(
        df[NUMERIC_COLS].corr(), annot=True, cmap="RdBu_r", center=0,
        vmin=-1, vmax=1, ax=ax, fmt=".2f",
    )
    ax.set_title("Matriz de correlacao entre variaveis clinicas")
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/04_correlacao.png")
    plt.close()


def plot_boxplots_by_risk(df: pd.DataFrame) -> None:
    key_vars = ["Age", "SystolicBP", "DiastolicBP", "BS"]
    fig, axes = plt.subplots(1, 4, figsize=(15, 4))
    for ax, col in zip(axes, key_vars):
        sns.boxplot(
            data=df, x="RiskLevel", y=col, ax=ax,
            order=["low risk", "mid risk", "high risk"],
            hue="RiskLevel", palette=PALETTE, legend=False,
        )
        ax.set_title(f"{col} por nivel de risco")
        ax.set_xlabel("")
        ax.tick_params(axis="x", rotation=20)
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/05_boxplot_por_risco.png")
    plt.close()


def plot_scatter(df: pd.DataFrame, x: str, y: str, filename: str, title: str) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 5))
    for risk, color in PALETTE.items():
        sub = df[df["RiskLevel"] == risk]
        ax.scatter(sub[x], sub[y], label=risk, alpha=0.6, color=color, s=25)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.set_title(title)
    ax.legend()
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/{filename}")
    plt.close()


def main():
    print("=" * 70)
    print("1) CARGA E INSPECAO DA BASE BRUTA")
    print("=" * 70)
    df_raw = load_and_inspect(RAW_PATH)

    print("\n" + "=" * 70)
    print("2) LIMPEZA E SANEAMENTO")
    print("=" * 70)
    df_clean = clean_dataset(df_raw.copy())
    df_clean.to_csv(CLEAN_PATH, index=False)
    print(f"\nBase tratada salva em: {CLEAN_PATH}")

    print("\n" + "=" * 70)
    print("3) ANALISE EXPLORATORIA DE DADOS (base tratada)")
    print("=" * 70)
    descriptive_stats(df_clean)

    plot_target_comparison(df_raw, df_clean)
    plot_histograms(df_clean)
    plot_boxplots(df_clean)
    plot_correlation(df_clean)
    plot_boxplots_by_risk(df_clean)
    plot_scatter(df_clean, "Age", "BS", "06_scatter_idade_glicemia.png",
                 "Relacao entre idade e glicemia, por nivel de risco")
    plot_scatter(df_clean, "SystolicBP", "DiastolicBP", "07_scatter_pressao.png",
                 "Relacao entre pressao sistolica e diastolica, por nivel de risco")
    print(f"\nGraficos salvos em: {FIG_DIR}/")


if __name__ == "__main__":
    main()
