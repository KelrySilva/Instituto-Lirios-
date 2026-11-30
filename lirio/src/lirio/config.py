"""Configuração do Lírio, lida de variáveis de ambiente.

Nenhum segredo fica no código. O arquivo .env (fora do controle de versão) é
carregado se existir; as variáveis do sistema têm precedência sobre ele.
Adaptado do Atlas AI (Apostila 08).
"""
import os
import re
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()

RAIZ = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Config:
    pasta_documentos: Path = Path(os.getenv("LIRIO_DOCUMENTOS", RAIZ / "documents"))
    modelo: str = os.getenv("LIRIO_MODELO", "openai/gpt-oss-20b")
    modelo_embeddings: str = os.getenv(
        "LIRIO_EMBEDDINGS", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    max_tokens: int = int(os.getenv("LIRIO_MAX_TOKENS", "1024"))
    # Quanto o modelo pensa antes de responder: low, medium ou high. Vazio = padrão do modelo (opcional).
    raciocinio: str = os.getenv("LIRIO_RACIOCINIO", "").strip().lower()
    tamanho_trecho: int = int(os.getenv("LIRIO_TAMANHO_TRECHO", "500"))
    sobreposicao: int = int(os.getenv("LIRIO_SOBREPOSICAO", "80"))
    k: int = int(os.getenv("LIRIO_K", "4"))
    limiar: float = float(os.getenv("LIRIO_LIMIAR", "0.40"))
    # Zona cinzenta: entre o mínimo e o limiar, o modelo ainda julga se os trechos respondem.
    # Abaixo do mínimo, nem chama o modelo (pergunta claramente fora da base).
    limiar_minimo: float = float(os.getenv("LIRIO_LIMIAR_MINIMO", "0.25"))
    max_tentativas: int = int(os.getenv("LIRIO_MAX_TENTATIVAS", "2"))
    whatsapp: str = re.sub(r"\D", "", os.getenv("LIRIO_WHATSAPP", ""))
    telefone: str = re.sub(r"\D", "", os.getenv("LIRIO_TELEFONE", "")) or re.sub(r"\D", "", os.getenv("LIRIO_WHATSAPP", ""))
    limite_por_minuto: int = int(os.getenv("LIRIO_LIMITE_POR_MINUTO", "12"))
    # Na nuvem: LIRIO_HOST=0.0.0.0 (aceita conexões de fora), a porta vem de PORT (a plataforma define)
    # e LIRIO_PROXY=sim faz o limite por IP enxergar o IP real da cliente (atrás do proxy da plataforma).
    porta: int = int(os.getenv("LIRIO_PORTA") or os.getenv("PORT") or "8000")
    host: str = os.getenv("LIRIO_HOST", "127.0.0.1")
    proxy: bool = os.getenv("LIRIO_PROXY", "").strip().lower() in ("sim", "1", "true")


def criar_modelo(config: Config):
    """Cria o modelo de linguagem. É o único ponto que conhece o fornecedor."""
    # tira espaços, quebras de linha e aspas coladas junto com a chave
    chave = os.getenv("GROQ_API_KEY", "").strip().strip("\"'").strip()
    if not chave:
        raise RuntimeError("Defina GROQ_API_KEY no ambiente ou no arquivo .env")
    from langchain_groq import ChatGroq

    extra = {}
    if config.raciocinio in ("low", "medium", "high"):
        extra["reasoning_effort"] = config.raciocinio
    return ChatGroq(api_key=chave, model=config.modelo, temperature=0, max_tokens=config.max_tokens,
                    timeout=60, max_retries=2, **extra)
