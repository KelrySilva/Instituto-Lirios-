# Lírio — assistente de orientações do Instituto Lírios

Chat que responde dúvidas **somente com base nos documentos escritos pela Dra. Katlhen**, cita a fonte,
barra sinais de urgência **antes** de qualquer IA (orienta SAMU 192), não indica medicamentos e,
quando não sabe, oferece o botão "Falar com a equipe" (WhatsApp).
Arquitetura (Apostila 08): LangGraph com triagem → reformular → recuperar → avaliar → gerar → verificar citação.

## Instalar (Windows, PowerShell, dentro da pasta `lirio`)
```
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy .env.example .env
```
Edite `.env`: `GROQ_API_KEY` (grátis em console.groq.com) , `LIRIO_WHATSAPP` e `LIRIO_TELEFONE` (55 + DDD + número; o telefone é o do botão "Ligar para a Dra."). **Nunca suba o `.env` ao GitHub.**
Na primeira execução são baixados ~220 MB do modelo de embeddings (precisa de internet uma vez).

## Usar
```
python -m lirio buscar "como limpo a orelha do bebê"   # só a busca; use para calibrar LIRIO_LIMIAR
python -m lirio conversar --detalhes                   # conversa no terminal
python -m lirio servir                                 # chat em http://localhost:8000
python -m lirio avaliar                                # 30 perguntas -> avaliacao/resultados-*.csv
python -m lirio grafo                                  # diagrama Mermaid para o relatório
python -m pytest                                       # testes, sem internet e sem chave
```

## Configuração e manutenção
1. **Conteúdo**: a base vem de `documents/` (texto da Dra. Katlhen). Para incluir um assunto novo, crie ou edite um arquivo `.md` nessa pasta e reinicie o Lírio. Parágrafos marcados com `[PREENCHER]` ou `[CONFIRMAR ...]` são ignorados na busca (útil para deixar um rascunho sem que o Lírio o use).
2. **Sinais de alerta**: ficam em `src/lirio/triagem.py` (lista `REGRAS`), com o nível (urgência ou atenção) para gestante e para bebê.
3. **Perguntas de teste** e termos obrigatórios em `avaliacao/perguntas.csv` (coluna `termos_obrigatorios`, separados por `;`).
4. **Limiar de similaridade** (padrão 0,40) calibrável com o comando `buscar`.
5. Número de WhatsApp da clínica, telefone da Dra. e `GROQ_API_KEY` no `.env`.

## Como a busca funciona
A nota de cada trecho = significado (embeddings) + bônus de até 0,25 por palavras em comum com a pergunta (ajuda perguntas curtas como "Atendem aos sábados?"). Perguntas com palavras que não existem na base não ganham bônus. `python -m lirio buscar "..."` mostra as duas partes.

## Resumo para a Dra.
Depois de um aviso, a cliente pode responder perguntas curtas e o Lírio monta um resumo no link do WhatsApp da Dra. (`src/lirio/coleta.py`). Nada é guardado; só vai se a cliente enviar. As perguntas são rascunho e aguardam a aprovação da Dra.

## Níveis de alerta
A triagem separa quem está com o sintoma (gestante ou bebê) e o nível: **urgência** (vermelho, SAMU) para a lista da Dra. e emergências claras; **atenção** (amarelo, fale com a equipe) para febre etc. Quem decide em qual nível cada sinal fica é a Dra.: edite `REGRAS` em `src/lirio/triagem.py`.

## Privacidade (LGPD)
Chat anônimo; nenhuma pergunta é gravada em disco nem vai para o log; o Lírio **não lê** cadastro, ficha ou histórico de clientes; a página orienta a não digitar dados pessoais. A conversa existe só na memória enquanto o serviço roda.

## Limites conhecidos
- Plano grátis da Groq tem limite de tokens por minuto: `avaliar` faz pausa entre perguntas (`--pausa`).
- Se não houver internet ou a Groq falhar, o Lírio mostra mensagem amigável e o botão da equipe.
- Python aqui é só o assistente; o sistema da clínica continua em Node/MySQL (integração: item "Assistente Lírio" no menu e `LIRIO_URL` nos lembretes).
