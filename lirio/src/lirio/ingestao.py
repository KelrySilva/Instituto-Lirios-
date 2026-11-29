"""Carregar os documentos do Instituto e dividi-los em trechos.

Adaptado do Atlas AI. Duas diferenças: o título do documento (primeira linha "# ...")
vai para os metadados, e os parágrafos ainda marcados com [PREENCHER] são descartados,
para que um rascunho nunca vire "evidência" nas respostas.
"""
import logging
import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

log = logging.getLogger(__name__)

MARCADORES = ("[PREENCHER", "[CONFIRMAR")


def _titulo(texto: str, padrao: str) -> str:
    achado = re.search(r"^#\s+(.+)$", texto, flags=re.MULTILINE)
    return achado.group(1).strip() if achado else padrao


def _sem_rascunho(texto: str) -> tuple[str, int]:
    """Remove parágrafos com [PREENCHER] ou [CONFIRMAR COM A DRA.] (conteúdo ainda não aprovado). Devolve o texto e quantos saíram."""
    blocos = re.split(r"\n\s*\n", texto)
    mantidos = [b for b in blocos if not any(m in b for m in MARCADORES)]
    return "\n\n".join(mantidos), len(blocos) - len(mantidos)


def carregar_documentos(pasta: Path) -> list[Document]:
    """Lê os PDFs e Markdowns da pasta. Cada página de PDF vira um Document."""
    documentos = []
    for caminho in sorted(Path(pasta).iterdir()):
        sufixo = caminho.suffix.lower()
        if sufixo == ".pdf":
            leitor = PdfReader(caminho)
            for numero, pagina in enumerate(leitor.pages, start=1):
                texto = pagina.extract_text() or ""
                documentos.append(Document(texto, metadata={
                    "fonte": caminho.name, "titulo": caminho.stem, "pagina": numero}))
        elif sufixo in (".md", ".txt"):
            bruto = caminho.read_text(encoding="utf-8")
            texto, descartados = _sem_rascunho(bruto)
            if descartados:
                log.warning("%s: %d trecho(s) aguardando preenchimento ou confirmação da Dra. e ficaram de fora da base.",
                            caminho.name, descartados)
            documentos.append(Document(texto, metadata={
                "fonte": caminho.name, "titulo": _titulo(bruto, caminho.stem), "pagina": None}))
        elif caminho.name.lower() != "readme.md":
            log.warning("Ignorado, formato não suportado: %s", caminho.name)
    documentos = [d for d in documentos if d.page_content.strip()]
    if not documentos:
        raise ValueError(f"Nenhum documento com texto em {pasta}. "
                         f"Os arquivos ainda estão só com marcadores de rascunho?")
    return documentos


def dividir_em_trechos(documentos: list[Document], tamanho: int,
                       sobreposicao: int) -> list[Document]:
    """Divide em trechos de até 'tamanho' caracteres, com 'sobreposicao' entre vizinhos."""
    divisor = RecursiveCharacterTextSplitter(
        chunk_size=tamanho,
        chunk_overlap=sobreposicao,
        separators=["\n## ", "\n\n", "\n", ". ", " ", ""],
    )
    trechos = divisor.split_documents(documentos)
    for i, trecho in enumerate(trechos):
        # O título do documento entra no texto do trecho: ajuda a busca a entender de que assunto
        # o trecho trata (ex.: "perfuração") mesmo quando a frase em si não repete a palavra.
        titulo = trecho.metadata.get("titulo")
        if titulo and not trecho.page_content.lstrip().startswith("# "):
            trecho.page_content = f"{titulo}\n{trecho.page_content}"
        trecho.metadata["id"] = f"{trecho.metadata['fonte']}#{i}"
    return trechos
