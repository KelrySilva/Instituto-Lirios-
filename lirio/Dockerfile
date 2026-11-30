# Lírio em contêiner (para hospedagem na nuvem, por exemplo Hugging Face Spaces ou Render).
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FASTEMBED_CACHE_PATH=/app/.cache/fastembed \
    LIRIO_HOST=0.0.0.0 \
    LIRIO_PORTA=7860 \
    LIRIO_PROXY=sim

# usuário comum (exigido por algumas plataformas, como o Hugging Face)
RUN useradd -m -u 1000 lirio
WORKDIR /app

COPY --chown=lirio:lirio pyproject.toml README.md ./
COPY --chown=lirio:lirio src ./src
COPY --chown=lirio:lirio documents ./documents
COPY --chown=lirio:lirio static ./static
RUN pip install -e . && chown -R lirio:lirio /app

USER lirio
# baixa o modelo de embeddings já na construção da imagem, para o primeiro acesso não demorar
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')"

EXPOSE 7860
# GROQ_API_KEY, LIRIO_WHATSAPP e LIRIO_TELEFONE entram como variáveis secretas da plataforma
CMD ["python", "-m", "lirio", "servir"]
