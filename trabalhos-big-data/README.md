# Instituto Lírios — Big Data e Ciência de Dados

Projeto acadêmico da disciplina **Big Data e Ciência de Dados** (Análise e Desenvolvimento de Sistemas),
com foco no problema de gestão de informações do **Instituto Lírios** e no uso da base pública
**Maternal Health Risk** (UCI Machine Learning Repository) como apoio às etapas de análise.

## Integrantes

- Erika Vitoria Da Cruz Silva
- Kelry Silva De Sousa
- Victorya Lima Souza
- Pedro Rusvel Pinheiro Siqueira De Carvalho

Docente: Prof. Alex Rogaleski Marques

## Tecnologias

Python 3.10+, pandas, NumPy, scikit-learn, matplotlib e seaborn (versões em `requirements.txt`).

## Etapas do projeto

| Etapa | Conteúdo | Documento |
|-------|----------|-----------|
| TED 01 | Definição do problema, necessidades de dados e seleção da base | [`docs/TED01_Definicao_do_Problema.pdf`](docs/TED01_Definicao_do_Problema.pdf) |
| TED 02 | Limpeza, saneamento e análise exploratória (1.014 → 448 registros únicos) | [`docs/TED02_Limpeza_e_Analise_Exploratoria.docx`](docs/TED02_Limpeza_e_Analise_Exploratoria.docx) · código: [`scripts/ted02_limpeza.py`](scripts/ted02_limpeza.py) |
| TED 03 | Modelagem preditiva, avaliação e interpretação dos resultados | [`docs/TED03_Modelagem_Preditiva.pdf`](docs/TED03_Modelagem_Preditiva.pdf) · código: [`scripts/ted03_modelagem.py`](scripts/ted03_modelagem.py) |
| **TED 04 (versão final)** | Integração dos resultados, revisão metodológica, ética, LGPD e Data Storytelling | [`docs/documento-final.pdf`](docs/documento-final.pdf) (editável: [`.docx`](docs/documento-final.docx)) · apresentação: [`presentation/apresentacao-final.pdf`](presentation/apresentacao-final.pdf) · código: [`scripts/ted04_figuras.py`](scripts/ted04_figuras.py), [`scripts/ted04_verificacoes.py`](scripts/ted04_verificacoes.py) |

> **Documento Técnico Final:** [`docs/documento-final.pdf`](docs/documento-final.pdf) consolida as quatro etapas (problema → dados → preparação → análise → modelagem → resultados → interpretação → responsabilidade → comunicação → evolução), em normas ABNT e no papel timbrado da UNIBALSAS.

## Base de dados

- **Fonte:** Maternal Health Risk, UCI Machine Learning Repository — DOI [10.24432/C5DP5D]( https://doi.org/10.24432/C5DP5D )
- **Arquivo bruto:** `data/raw/Maternal Health Risk Data Set.csv` (1.014 registros, 7 colunas)
- **Arquivo tratado:** `data/processed/maternal_health_risk_clean.csv` (448 registros únicos)

Variáveis: `Age`, `SystolicBP`, `DiastolicBP`, `BS`, `BodyTemp`, `HeartRate` e o alvo `RiskLevel`
(low / mid / high risk).

## Estrutura do repositório

```
trabalhos-big-data/
├── README.md
├── requirements.txt
├── docs/                                      # documento de cada etapa
│   ├── TED01_Definicao_do_Problema.pdf
│   ├── TED02_Limpeza_e_Analise_Exploratoria.docx
│   ├── TED02_Limpeza_e_Analise_Exploratoria.pdf
│   ├── TED03_Modelagem_Preditiva.pdf
│   ├── documento-final.pdf                    # TED 04 – Documento Técnico Final
│   └── documento-final.docx
├── presentation/
│   ├── apresentacao-final.pdf                 # TED 04 – Data Storytelling
│   └── apresentacao-final.pptx
├── data/
│   ├── raw/                                   # base original, sem alterações
│   └── processed/                             # base tratada
├── scripts/
│   ├── ted02_limpeza.py                       # TED 02: limpeza + análise exploratória
│   ├── ted03_modelagem.py                     # TED 03: modelagem + avaliação + figuras
│   ├── ted04_figuras.py                       # TED 04: figuras de integração e storytelling
│   └── ted04_verificacoes.py                  # TED 04: busca só no treino + desempenho por faixa etária
├── figures/                                   # figuras 01 a 14 da TED 03
│   ├── ted02/                                 # gráficos da análise exploratória (TED 02)
│   └── ted04/                                 # figuras 15 a 17 (funil, fluxo do projeto, três resultados)
└── results/                                   # métricas em CSV e resumo.json
```

## Como executar

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/ted02_limpeza.py      # TED 02: limpeza e análise exploratória
python scripts/ted03_modelagem.py    # TED 03: modelagem e avaliação
python scripts/ted04_figuras.py      # TED 04: figuras de integração
python scripts/ted04_verificacoes.py # TED 04: verificações metodológicas (~1 min)
```

Execute os comandos a partir da pasta `trabalhos-big-data`.

**TED 02 (`ted02_limpeza.py`):** carrega a base bruta, inspeciona estrutura, tipos, ausentes e duplicatas, aplica a
limpeza (1.014 → 448 registros únicos), grava `data/processed/maternal_health_risk_clean.csv` e salva os gráficos da
análise exploratória em `figures/ted02/`.

**TED 03 (`ted03_modelagem.py`):** o script

1. carrega a base bruta e reaplica exatamente os tratamentos da TED 02;
2. compara seis modelos (baseline, regressão logística, árvore, Random Forest, Gradient Boosting e SVM);
3. repete a comparação na Base bruta para evidenciar o vazamento causado por duplicatas;
4. ajusta hiperparâmetros do Random Forest por busca em grade;
5. avalia no holdout estratificado 70/30;
6. executa o experimento binário (high risk vs. demais) com curvas ROC;
7. grava as figuras em `figures/` e as tabelas em `results/`.

Tempo de execução: cerca de 2 minutos. Semente fixa (`SEED = 42`) — os números são reprodutíveis.

## Principais resultados (TED 03)

| Modelo | Acurácia (teste) | F1-macro (teste) |
|--------|------------------|------------------|
| Baseline (classe majoritária) | 0,511 | 0,225 |
| Random Forest (ajustado) | 0,704 | 0,614 |
| SVM (RBF) | 0,719 | 0,637 |

Tarefa binária (high risk vs. demais): AUC de 0,950 com o Random Forest.

**Revisão feita na TED 04:** no script da TED 03, a busca de hiperparâmetros (`GridSearchCV`) foi ajustada com os
448 registros, incluindo o conjunto de teste. Refeita somente no treino (`scripts/ted04_verificacoes.py`), o Random
Forest obtém acurácia 0,704 e F1-macro **0,609** no teste (antes 0,614). As conclusões não mudam; o resultado está em
`results/ted04_busca_somente_treino.json`. O desempenho por faixa etária está em
`results/ted04_desempenho_por_faixa_etaria.csv`.

As variáveis mais relevantes são **BS (glicemia)** e **SystolicBP**; a classe `mid risk` é a mais difícil
(F1 = 0,255), e 87,5% dos erros ocorrem entre níveis vizinhos da escala ordinal.

## Ética e LGPD (resumo)

- A base pública não tem identificadores e é usada apenas para fins acadêmicos (LGPD, art. 4º, II, b); a licença
  CC BY 4.0 exige citar a fonte.
- O sistema do Instituto tratará **dados pessoais sensíveis de saúde**; a discussão completa (bases legais,
  princípios, riscos, medidas e por que remover nome e CPF não basta) está nas Seções 8 e 9 do documento final.
- O repositório não contém dados reais de clientes; arquivos `.env` com chaves ficam fora do Git.

## Aviso

O modelo é um exercício acadêmico de modelagem. Não constitui ferramenta de diagnóstico, não foi validado
para a população atendida pelo Instituto Lírios e não deve ser usado para decisões clínicas.
