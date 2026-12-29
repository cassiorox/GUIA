# Catalogo de Ferramentas

Use sempre o `.env` da raiz do GUIA para as credenciais das ferramentas abaixo. Execute comandos que usam caminhos relativos a partir da raiz.

Referência de APIs, ferramentas de terminal e conectores para as skills do GUIA. As ferramentas disponíveis dependem do agente de IA e das permissões configuradas.
Consulte este arquivo antes de criar skills novas pra saber o que ja esta disponivel.

---

## Criar visuais (HTML pra PNG)

### Playwright CLI
**O que faz:** Renderiza qualquer HTML em imagem PNG (carrosseis, slides, propostas, cards)
**Precisa de conta:** Nao, roda local
**Como instalar:**
```bash
npx playwright install chromium
```
**Como usar numa skill:**
```bash
npx playwright screenshot --viewport-size=1080,1350 --full-page "file:///caminho/slide.html" "slide.png"
```
**Tamanhos comuns:**
- Instagram feed: 1080x1350
- Instagram/TikTok story: 1080x1920
- Slide 16:9: 1920x1080
- Card quadrado: 1080x1080

### Remotion
**O que faz:** Gera videos programaticamente a partir de componentes React (animacoes, criativos de ads, intros)
**Precisa de conta:** Nao, roda local
**Como instalar:** `npx create-video@latest`
**Quando usar:** Skills que geram criativos animados, abertura de videos, anuncios em video, motion graphics simples
**Atencao:** mais complexo que Playwright. So usar quando precisar de animacao/video, nao pra imagem estatica

---

## Publicar na web

Publique somente com autorização para o destino e os arquivos indicados. Prepare uma pasta separada, fora do GUIA, com os arquivos finais. Confira a lista completa, inclusive arquivos ocultos e links. Nunca envie a raiz do projeto, dados dos clientes, configurações, backups ou credenciais. Revise a origem e a versão dos utilitários antes de instalá-los.

### Cloudflare Pages API
**O que faz:** Publica arquivos HTML estaticos com link publico (propostas, landing pages, estudos, mini-LPs)
**Precisa de conta:** Sim, Cloudflare (gratis)
**Configurar:** Salvar `CLOUDFLARE_API_TOKEN` e `CLOUDFLARE_ACCOUNT_ID` no `.env`. Com o Wrangler já instalado, use `wrangler pages deploy /caminho/para/arquivos-publicos`.
**Quando usar:** Sempre que a skill gerar um HTML que precisa ser compartilhado por link

### Cloudflare Workers (Wrangler)
**O que faz:** Codigo serverless rodando na borda da Cloudflare (APIs, webhooks, automacoes, redirects, cron jobs)
**Precisa de conta:** Sim, Cloudflare (gratis ate 100k requests/dia)
**Configurar:** Salvar `CLOUDFLARE_API_TOKEN` e `CLOUDFLARE_ACCOUNT_ID` no `.env`. Execute `wrangler deploy` somente no projeto separado do Worker.
**Quando usar:** Skills que precisam de backend leve sem servidor: webhook de pagamento, redirect com UTMs, cron diario, automacao que precisa de URL publica
**Diferenca pro Pages:** Pages e pra HTML estatico. Workers e pra codigo dinamico

### Vercel CLI
**O que faz:** Publica apps Next.js, Vite, React em segundos com CDN global
**Precisa de conta:** Sim, Vercel (gratis pra projetos pessoais)
**Configurar:** `npm i -g vercel` e depois `vercel login`
**Como usar numa skill:** `vercel` dentro da pasta separada. Confira a prévia e o destino antes de publicar em produção.
**Quando usar:** Skills que constroem ou fazem deploy de apps Next.js, dashboards, plataformas

---

## Publicar em redes sociais

### Post for Me API
**O que faz:** Publica posts no Instagram e TikTok direto do Claude Code
**Precisa de conta:** Sim, postforme.dev
**Configurar:** Salvar `POSTFORME_API_KEY` no `.env`
Carregue apenas `POSTFORME_API_KEY` no script da integração, sem expor o `.env`.
**Quando usar:** Skills de carrossel, conteudo visual, publicacao automatica

### WhatsApp Cloud API / Z-API
**O que faz:** Envia e recebe mensagens de WhatsApp programaticamente (atendimento, notificacao, automacao)
**Precisa de conta:** Sim. Dois caminhos:
- **WhatsApp Cloud API (oficial Meta):** numero verificado, mais regras, sem custo ate certo volume
- **Z-API (terceiro):** mais simples de plugar, paga, usa numero pessoal
**Configurar:** Tokens no `.env` (varia por provedor)
**Quando usar:** Skills de atendimento automatico, envio de notificacao, agente conversacional, follow-up de venda

---

## Buscar conteudo da web

### WebFetch (nativo)
**O que faz:** Le o conteudo de qualquer URL e traz como texto
**Precisa de conta:** Nao, ja vem no Claude Code
**Quando usar:** Pesquisa de referencias, ler artigos, buscar dados de sites

### WebSearch (nativo)
**O que faz:** Pesquisa no Google e traz resultados
**Precisa de conta:** Nao, ja vem no Claude Code
**Quando usar:** Quando o usuario precisa pesquisar antes de criar conteudo

### Jina Reader
**O que faz:** Converte qualquer URL em markdown limpo (melhor que WebFetch pra artigos longos)
**Precisa de conta:** Nao
**Como usar:** Acessar `https://r.jina.ai/{URL}` via WebFetch
**Quando usar:** Extrair texto de artigos, blog posts, paginas com muito HTML

### DataForSEO
**O que faz:** Da acesso a dados de SEO/SEM em escala: volume de busca, SERP do Google e YouTube, palavras-chave, dificuldade
**Precisa de conta:** Sim, dataforseo.com (pago, mas barato por consulta)
**Configurar:** Salvar `DATAFORSEO_LOGIN` e `DATAFORSEO_PASSWORD` no `.env`
**Quando usar:** Skills de pesquisa de pauta, triagem de tema pra video, analise de oportunidade SEO, validacao de nicho

---

## Extrair conteudo de video

### yt-dlp (CLI)
**O que faz:** Baixa transcricoes/legendas de videos do YouTube e mais de 1000 sites (Instagram, TikTok, X, Vimeo, etc)
**Precisa de conta:** Nao, roda local
**Como instalar:**
```bash
brew install yt-dlp
```
**Quando usar:** Skills que partem de um video pra criar conteudo (carrossel, newsletter, roteiro)

---

## Transcrever audio

### OpenAI Whisper API
**O que faz:** Transcreve audio em texto com alta qualidade, suporta varios idiomas
**Precisa de conta:** Sim, OpenAI (pago, ~$0.006/min)
**Configurar:** Salvar `OPENAI_API_KEY` no `.env`
**Quando usar:** Transcrever audio de reuniao, podcast, audio de WhatsApp, qualquer arquivo de audio que nao seja video do YouTube
**Dica:** Tem versao open-source (whisper.cpp) pra rodar local sem custo, mais lenta

### AssemblyAI
**O que faz:** Transcricao de audio com features extras: identificacao de quem falou (diarization), timestamps por palavra, sentimento, resumo automatico
**Precisa de conta:** Sim, assemblyai.com (free tier generoso)
**Configurar:** Salvar `ASSEMBLYAI_API_KEY` no `.env`
**Quando usar:** Quando precisar saber QUEM falou cada parte (entrevista, reuniao multi-pessoa), ou quiser features alem da transcricao crua

---

## Gerar imagens com IA

### Gemini (Google AI)
**O que faz:** Gera imagens a partir de texto
**Precisa de conta:** Sim, Google AI Studio (gratis ate certo limite)
**Configurar:** Salvar `GEMINI_API_KEY` no `.env`
**Quando usar:** Capas, ilustracoes, imagens pra posts

### DALL-E (OpenAI)
**O que faz:** Gera imagens a partir de texto
**Precisa de conta:** Sim, OpenAI (pago)
**Configurar:** Salvar `OPENAI_API_KEY` no `.env`
**Quando usar:** Alternativa ao Gemini pra geracao de imagens

### FAL API
**O que faz:** Plataforma de inferencia de modelos de imagem premium: gpt-image-2, Flux, Recraft, Stable Diffusion 3, Nano Banana 2 (Gemini), entre outros
**Precisa de conta:** Sim, fal.ai (pago por imagem, varia por modelo)
**Configurar:** Salvar `FAL_KEY` no `.env`
**Quando usar:** Quando Gemini/DALL-E nao dao a qualidade necessaria. FAL roda os modelos mais novos e tem o melhor pra cada caso de uso (photorealismo, ilustracao, mockup, ad creative)

---

## Trabalhar com planilhas e dados

### Google Sheets API (gspread)

Use uma conexão autorizada ou o fluxo de autenticação do Google. Para consultar uma planilha, prefira acesso de leitura. Conceda edição apenas às planilhas que você realmente vai alterar.

Se a integração exigir uma chave JSON de conta de serviço, guarde-a em uma pasta privada **fora do GUIA e de outros repositórios**. Registre só o caminho absoluto no `.env`, carregado pela integração. Não cole a chave no chat. O nome `credenciais.json` não tem proteção automática no Git do GUIA.

Consulte as [orientações do Google sobre chaves](https://docs.cloud.google.com/iam/docs/best-practices-for-managing-service-account-keys) e os [escopos do gspread](https://docs.gspread.org/en/latest/api/auth.html).

---

## Trabalhar com codigo e Git

### gh CLI / GitHub API
**O que faz:** Interage com GitHub direto do terminal: criar PRs, releases, issues, ver checks de CI, gerenciar repos
**Precisa de conta:** Sim, GitHub (gratis)
**Como instalar:**
```bash
brew install gh
gh auth login
```
**Como usar numa skill:**
```bash
gh pr create --title "..." --body "..."
gh pr list
gh release create v1.0.0
```
**Quando usar:** Skills que automatizam fluxo de Git: abrir PR depois de uma feature, criar release, comentar em issue, listar PRs pendentes

---

## Trafego pago e analytics

> Pra Meta Ads e Google Ads o GUIA ja vem com skills locais pre-instaladas em `.claude/skills/meta-ads/` e `.claude/skills/google-ads/`, que embrulham as APIs em comandos prontos com as melhores praticas (benchmarks BR, Quality Gates, Health Score).
>
> Configure apenas a integração que quiser usar, quando estiver pronto para conectar a conta. Veja os guias de [Google Ads](../../.claude/skills/google-ads/README.md) e [Meta Ads](../../.claude/skills/meta-ads/README.md).

### Meta Ads (Marketing API)
**O que faz:** Gerencia campanhas no Facebook/Instagram Ads: criar, editar, pausar, duplicar, ler insights, configurar publicos
Use um token com acesso aos ativos necessários e o menor prazo adequado à tarefa.
**Recomendacao:** Use a skill `/meta-ads` (43 subcomandos cobrindo CRUD completo + targeting).
**Atalho pra so consultar:** a Meta tem **conector oficial dentro do Claude**, que conecta com login, sem
criar app nem gerar token. Resolve leitura. Pra criar e editar em escala, a skill continua sendo o caminho.
**Quando usar:** Skills de gestao de midia paga Meta, relatorios de performance, criacao de campanhas, ajuste de orcamento

### Google Ads API
**O que faz:** Le e edita campanhas Google Ads (Search, Performance Max, Shopping), busca keywords, le quality score, gera relatorios via GAQL
**Precisa de conta:** Sim, conta Google Ads + projeto proprio no Google Cloud com a Google Ads API ativada
e nivel de acesso Explorer ou acima. **Developer token nao e mais necessario** (aposentado em 09/09/2026).
A API nao cobra nada, mas projeto em Free Trial do Cloud e recusado no Explorer.
**Recomendacao:** Use a skill `/google-ads` (30 subcomandos: GAQL + CRUD + Quality Score + Keyword Planner).
**Quando usar:** Skills de gestao Google Ads, pesquisa de keywords, relatorios de quality score, monitoramento de campanhas

### Google Ads MCP (servidor oficial do Google)

O conector é opcional. Além de consultas, algumas versões oferecem operações como gerenciar palavras-chave negativas e rótulos. Confira a versão, as ferramentas expostas e as permissões antes de habilitá-lo. Os limites dos scripts do GUIA não controlam o conector. Para usar a prévia do GUIA ao alterar campanhas, use `/google-ads`.

Leia o [guia de configuração](../../.claude/skills/google-ads/references/mcp-server.md) e a [documentação do Google](https://developers.google.com/google-ads/api/docs/developer-toolkit/mcp-server).

---

## Conectar com plataformas (MCPs)

O protocolo MCP permite conectar o agente de IA a outras plataformas. Confira a origem, a versão e as permissões de cada pacote antes de autorizar a instalação. Os comandos `claude mcp` abaixo são exemplos para o Claude Code. Em outras ferramentas, use a configuração de MCP do seu aplicativo, se disponível.

Pra verificar quais MCPs ja estao instalados: `claude mcp list`
Pra remover um MCP: `claude mcp remove nome-do-mcp`

### Notion
**O que faz:** Acessa projetos, bases de dados, briefings e tarefas do Notion
**Precisa de conta:** Sim, API key em notion.so/my-integrations
**Como instalar:**
```bash
claude mcp add notion -- npx @notionhq/notion-mcp-server
```
**Quando usar:** Skills que precisam ler/escrever tarefas, bases de clientes, documentos

### Gmail
**O que faz:** Le e compoe emails sem sair do Claude Code
**Precisa de conta:** Sim, OAuth Google
**Como instalar:**
```bash
claude mcp add gmail -- npx @gongrzhe/server-gmail-autoauth-mcp
```
**Quando usar:** Skills de email, follow-up, comunicacao com clientes

### Google Calendar
**O que faz:** Ve agenda, cria eventos e encontra horarios disponiveis
**Precisa de conta:** Sim, OAuth Google
**Como instalar:**
```bash
claude mcp add google-calendar -- npx @gongrzhe/server-google-calendar-autoauth-mcp
```
**Quando usar:** Skills de agendamento, planejamento, organizacao de reunioes

### Canva
**O que faz:** Acessa designs, cria novos assets visuais direto pelo Claude
**Precisa de conta:** Sim, Canva Pro
**Como instalar:**
```bash
claude mcp add canva -- npx @canva/canva-mcp-server
```
**Quando usar:** Skills de design, criacao visual, materiais de marca

### Google Drive
**O que faz:** Le e busca arquivos do Google Drive direto do Claude (docs, planilhas, PDFs, imagens)
**Precisa de conta:** Sim, OAuth Google
**Quando usar:** Skills que precisam ler material que mora no Drive (briefings de cliente, base de conhecimento, decks antigos)
**Dica:** Mais simples que Google Sheets API pra leituras pontuais. Pra escrever em planilha, usar gspread

### context7
**O que faz:** Busca documentacao atualizada de bibliotecas, frameworks, SDKs e APIs (React, Next.js, Prisma, Tailwind, etc)
**Precisa de conta:** Nao
**Como instalar:**
```bash
claude mcp add context7 -- npx @upstash/context7-mcp
```
**Quando usar:** Sempre que a skill envolver codigo com biblioteca ou framework. Ajuda a IA a consultar a documentação atual

### GitHub
**O que faz:** Acessa repos, PRs, issues, codigo e historico de commits direto do Claude
**Precisa de conta:** Sim, GitHub Personal Access Token
**Quando usar:** Skills que leem ou comentam em PRs, buscam codigo em repos, automatizam fluxo de Git. Complementa o `gh CLI`

### Trello
**O que faz:** Le e atualiza boards, listas e cards do Trello via API
**Precisa de conta:** Sim, Trello API key + token
**Configurar:** Salvar `TRELLO_KEY` e `TRELLO_TOKEN` no `.env`
**Quando usar:** Skills que leem briefing de card, atualizam status, criam card a partir de uma demanda. Comum em fluxo de agencia onde o board do Trello e o backlog

### N8N
**O que faz:** Dispara automacoes e workflows do N8N
**Precisa de conta:** Sim, instancia N8N + API key
**Como instalar:**
```bash
claude mcp add n8n -- npx n8n-mcp
```
**Quando usar:** Skills que precisam disparar automacoes externas

### Supabase
**O que faz:** Banco de dados e backend completo
**Precisa de conta:** Sim, projeto Supabase
**Quando usar:** Skills que precisam guardar dados, autenticacao, backend

### Telegram
**O que faz:** Envia e recebe mensagens via bot do Telegram
**Precisa de conta:** Sim, bot token do BotFather
**Quando usar:** Skills de notificacao, comunicacao automatica

---

## Como adicionar ferramentas novas

Se voce usa uma API ou ferramenta que nao esta nessa lista, adicione aqui seguindo o formato:

```markdown
### Nome da Ferramenta
**O que faz:** [descricao em uma frase]
**Precisa de conta:** [Sim/Nao]
**Configurar:** [o que salvar no .env, se aplicavel]
**Como usar numa skill:** [comando ou instrucao]
**Quando usar:** [em que tipo de skill faz sentido]
```
