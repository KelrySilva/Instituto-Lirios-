"""Linha de comando do Lírio.

    python -m lirio buscar "pergunta"       só a recuperação, sem modelo (para calibrar o limiar)
    python -m lirio conversar               o grafo, em uma conversa no terminal
    python -m lirio servir                  abre o chat na porta 8000 (http://localhost:8000)
    python -m lirio avaliar                 roda as 30 perguntas e gera a tabela de resultados
    python -m lirio grafo                   imprime o grafo em Mermaid (para o relatório)
"""
import argparse
import logging
import uuid

from lirio.config import Config
from lirio.ingestao import carregar_documentos, dividir_em_trechos
from lirio.recuperacao import BaseDocumental, EmbeddingsLocais


def montar_base(config: Config) -> BaseDocumental:
    documentos = carregar_documentos(config.pasta_documentos)
    trechos = dividir_em_trechos(documentos, config.tamanho_trecho, config.sobreposicao)
    base = BaseDocumental(trechos, EmbeddingsLocais(config.modelo_embeddings))
    print(f"Base pronta: {len(base.fontes)} documentos, {base.total_trechos} trechos.\n")
    return base


def main():
    analisador = argparse.ArgumentParser(prog="lirio", description="Lírio, assistente do Instituto Lírios")
    sub = analisador.add_subparsers(dest="comando", required=True)
    sub.add_parser("buscar").add_argument("texto")
    sub.add_parser("conversar").add_argument("--detalhes", action="store_true")
    sub.add_parser("servir")
    sub.add_parser("grafo")
    av = sub.add_parser("avaliar")
    av.add_argument("--pausa", type=float, default=8.0, help="segundos entre perguntas (limite da Groq)")
    av.add_argument("--arquivo", default="avaliacao/perguntas.csv")
    args = analisador.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    config = Config()

    if args.comando == "grafo":
        from lirio.grafo import construir_grafo
        print(construir_grafo(None, None, config).get_graph().draw_mermaid())
        return

    if args.comando == "servir":
        import uvicorn

        from lirio.api import criar_app
        app = criar_app(config=config)
        app.state.garantir_grafo()          # prepara a base já na partida, para falhar cedo
        print(f"\nLírio no ar: http://localhost:{config.porta}\n", flush=True)
        uvicorn.run(app, host=config.host, port=config.porta, log_level="warning",
                    proxy_headers=config.proxy, forwarded_allow_ips="*" if config.proxy else None)
        return

    base = montar_base(config)

    if args.comando == "buscar":
        for i, t in enumerate(base.buscar(args.texto, config.k), start=1):
            marca = "ACIMA do limiar" if t.similaridade >= config.limiar else "abaixo do limiar"
            print(f"[{i}] nota {t.similaridade} = significado {t.semantica} + palavras {t.palavras} ({marca}) {t.referencia()}")
            print("    " + t.texto.replace("\n", " ")[:300] + "\n")

    elif args.comando == "conversar":
        from langgraph.checkpoint.memory import InMemorySaver

        from lirio.config import criar_modelo
        from lirio.grafo import construir_grafo, perguntar
        grafo = construir_grafo(base, criar_modelo(config), config, InMemorySaver())
        sessao = str(uuid.uuid4())
        print("Pergunte ao Lírio. Digite 'sair' para encerrar.\n")
        while (pergunta := input("Você: ").strip()).lower() != "sair":
            r = perguntar(grafo, pergunta, sessao)
            print(f"\nLírio: {r['resposta']}")
            if r["fontes"]:
                print("Fontes:", "; ".join(r["fontes"]))
            if args.detalhes:
                print(f"  decisão={r['decisao']} consulta={r['consulta']!r} "
                      f"tentativas={r['tentativas']} alerta={r['alerta']!r}")
                for t in r["trechos"] or []:
                    print(f"  {t['similaridade']} {t['referencia']}")
            print()

    elif args.comando == "avaliar":
        from lirio.avaliacao import executar
        executar(base, config, args.arquivo, args.pausa)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as erro:          # configuração ausente: mensagem curta, sem rastreamento
        raise SystemExit(f"Erro de configuração: {erro}")
