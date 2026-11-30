# Hospedagem do Instituto Lírios

O projeto tem duas partes que precisam ficar no ar, cada uma com seu endereço:

| Parte | O que é | Porta local | Precisa de |
|---|---|---|---|
| **Sistema** | telas + API (Node.js) | 3000 | banco MySQL |
| **Lírio** | chat de IA (Python) | 8000 | chave da Groq, ~1 GB de memória |

A API do sistema já serve as telas (HTML e `assets/`), então o sistema inteiro é **um único endereço**.
Só esses arquivos são expostos: `server/`, `db/`, `lirio/` e os `.env` não ficam acessíveis pela web.

## Opção A — Link temporário pelo seu computador (gratuito, HTTPS, em minutos)

Serve para a validação e a apresentação. O computador precisa ficar ligado e os endereços mudam a cada vez.

1. Instale o Cloudflare Tunnel (uma vez): `winget install Cloudflare.cloudflared` (ou baixe em cloudflare.com).
2. Ligue o sistema e o Lírio normalmente (`iniciar-sistema.bat` e `iniciar-lirio.bat`).
3. Em um terminal: `cloudflared tunnel --url http://localhost:8000`. Ele mostra um endereço `https://....trycloudflare.com`. Esse é o **endereço do Lírio**.
4. Em `server/.env`, coloque `LIRIO_URL=` com esse endereço e **reinicie a API**.
5. Em outro terminal: `cloudflared tunnel --url http://localhost:3000`. O endereço mostrado é o **endereço do sistema** (abra, faça login).
6. Para o chat funcionar no celular da cliente, use o endereço do Lírio (passo 3). A mensagem de confirmação do agendamento já leva esse link.

## Opção B — Nuvem de verdade (pago ou com crédito de teste)

Em novembro de 2026 não há mais MySQL gratuito permanente nos principais provedores. Confira preços e planos atuais antes de criar a conta.
Um caminho com três serviços em um só projeto, por exemplo no **Railway** (crédito de teste e depois cobrança por uso; verifique o plano vigente):

1. Suba o projeto para o GitHub (o repositório pode ser privado se o provedor se conectar à sua conta).
2. Crie um projeto novo a partir do repositório e adicione um banco **MySQL** ao projeto.
3. Importe o banco: com um cliente MySQL (MySQL Workbench), conecte usando os dados que o provedor mostra e execute `db/schema.sql` e depois `db/seed.sql` (dados fictícios).
4. **Serviço do sistema** (raiz do repositório):
   - build: `cd server && npm install`
   - start: `node server/server.js`
   - variáveis: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` (do banco), `DB_SSL=sim` se o provedor exigir, `AUTH_SECRET` (texto longo e aleatório), `TRUST_PROXY=1`, `LIRIO_URL` (endereço público do Lírio) e `APP_URL` (endereço do sistema).
5. **Serviço do Lírio** (pasta raiz `lirio/`, que já tem `Dockerfile`):
   - variáveis secretas: `GROQ_API_KEY`, `LIRIO_WHATSAPP`, `LIRIO_TELEFONE`.
   - o Dockerfile já define `LIRIO_HOST=0.0.0.0`, `LIRIO_PROXY=sim` e baixa o modelo de busca na construção. Reserve pelo menos 1 GB de memória.
6. Defina a senha do usuário da Dra.: no seu computador, com `server/.env` apontando temporariamente para o banco da nuvem, rode `node definir-senha.js katlhen@lirios.com.br` dentro de `server/`.
7. Gere um domínio público para cada serviço, preencha `LIRIO_URL` no serviço do sistema e reinicie.

## Depois de publicar

- `CORS_ORIGIN` em `server/.env`: troque `*` pelo endereço do sistema.
- O link "Assistente Lírio" do menu usa `LIRIO_URL` automaticamente.
- Nunca suba os arquivos `.env` ao GitHub. Cadastre as chaves nas variáveis do provedor.
- O plano gratuito da Groq limita o uso (cerca de 200 mil tokens por dia no modelo atual). Para várias clientes, é preciso plano pago.
- Faça backup do banco (`npm run backup` em `server/`) e use dados fictícios na demonstração.
