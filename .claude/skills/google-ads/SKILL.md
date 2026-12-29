---
name: google-ads
description: Gerencia campanhas Google Ads via SDK oficial (google-ads). Le campanhas, ad groups, keywords, anuncios, search terms, quality scores e insights com GAQL. Cria, edita, pausa e deleta objetos. Faz pesquisa de keywords (Keyword Planner) com volume, CPC e competicao. Use quando o usuario mencionar google ads, campanhas de search, performance max, pmax, keywords, termos de busca, quality score, google adwords, criar campanha google, pausar campanha google, orcamento google ads, RSA, responsive search ad, sitelink, callout, negativas, keyword planner, pesquisa de keywords, volume de busca, CPC estimado. Tambem dispara com /google-ads setup.
---

# Google Ads GUIA

Skill completa para gestao de Google Ads via SDK oficial (`google-ads`). Executa queries GAQL para leitura, e mutate operations para escrita. Equivalente ao meta-ads para o ecossistema Google.

## Setup (primeira vez)

Quando o usuario pedir para configurar, rodar setup, ou for a primeira vez usando a skill, o agente deve guiar o setup interativo.

**O setup tem um script automatizado** em `scripts/setup.py` que simplifica o processo:

### 1. Verificar dependencias

Use Python 3.10 a 3.14 (exemplo com 3.12). Execute na raiz do GUIA.

```bash
python3.12 -m venv .claude/skills/google-ads/.venv
source .claude/skills/google-ads/.venv/bin/activate
python3 -m pip install -r .claude/skills/google-ads/requirements.txt
python3 .claude/skills/google-ads/scripts/setup.py --check-version
python3 -m unittest discover -s .claude/skills/google-ads/tests
```

Os testes usam o SDK oficial e simulam as chamadas de rede. Nos demais exemplos, use o mesmo ambiente virtual. Em um novo terminal, ative-o de novo ou chame `.claude/skills/google-ads/.venv/bin/python` diretamente a partir da raiz.

### 2. Verificar .env

Na raiz, execute `python3 .kit/guia_config.py`. O usuário preenche `GOOGLE_ADS_CLIENT_ID` e `GOOGLE_ADS_CLIENT_SECRET` no `.env` da raiz pelo editor. O setup gera o refresh token. Nunca leia o arquivo pelo chat.

### 3. Conseguir as credenciais no Google Cloud

> **Mudou em setembro de 2026.** O Google aposentou os developer tokens em 09/09/2026. Quem manda no
> nivel de acesso agora e o **projeto do Google Cloud** que gerou as credenciais OAuth, nao mais o token.
> Tambem **nao e mais necessario ter conta MCC**. Tutorial que ainda manda pegar developer token na
> Central de API esta desatualizado. Fonte:
> https://developers.google.com/google-ads/api/docs/api-policy/developer-token

Sao nove passos, nesta ordem. O agente deve guiar o usuario um a um e conferir antes de seguir:

1. **Criar o projeto** no [Google Cloud Console](https://console.cloud.google.com/).
2. **Entrar no projeto criado.** O seletor de projeto no topo da tela **nao muda sozinho** depois de
   criar. Se seguir direto, o usuario ativa a API, pede acesso e cria credenciais tudo no projeto
   anterior, sem nenhum aviso. Pedir pra ele confirmar o nome no seletor antes de continuar.
3. **Ativar a Google Ads API** nesse projeto.
4. **Configurar a tela de consentimento** (tipo Externo, nome do app, e-mail de contato).
5. **Publicar o app.** Em *Google Auth Platform > Publico-alvo*, botao **Publicar app**. Enquanto o
   status for "Testes", o refresh token **expira em 7 dias** e a integracao morre sozinha na semana
   seguinte. Publicar exige pagina inicial e links de termos de uso e privacidade de um dominio proprio.
6. **Criar as credenciais OAuth** do tipo **App para computador**. Guardar Client ID e Client secret.
7. **Pedir o nivel Explorer** na
   [Google Ads API Overview](https://console.cloud.google.com/google/ads-apis/overview), com o projeto
   certo selecionado. Sem isso o projeto fica em **Test**: a autenticacao funciona normalmente e **toda
   chamada a conta de producao falha**. A revisao e automatica, costuma sair em minutos.
8. **Gerar o refresh token** com `setup.py oauth` (passo 4 abaixo).
9. **Testar** uma leitura real com `setup.py test`.

A ordem importa: **publicar o app (5) antes de gerar o token (8)**. O prazo de 7 dias e carimbado no
momento em que o token e emitido, e publicar depois nao estende um token que ja existe. Se o usuario
gerou antes, ele precisa gerar de novo.

Preencher no `.env`: `GOOGLE_ADS_CLIENT_ID` e `GOOGLE_ADS_CLIENT_SECRET`. O `LOGIN_CUSTOMER_ID` so
entra se o usuario consulta contas atraves de um MCC, e sempre sem hifens. O `REFRESH_TOKEN` o setup
gera sozinho no proximo passo.

### 4. Gerar refresh token (automatico)

Depois que CLIENT_ID e CLIENT_SECRET estiverem no .env, rodar:

```bash
python3 .claude/skills/google-ads/scripts/setup.py oauth
```

A autorização abre o navegador local e espera até três minutos pelo retorno em `127.0.0.1`. A biblioteca usa PKCE e o script confere o estado da sessão antes de trocar o código. O token é salvo diretamente no arquivo local. Se falhar, recomece o fluxo sem compartilhar a URL ou os parâmetros de retorno.

**Ou rodar o fluxo completo de uma vez:**

```bash
python3 .claude/skills/google-ads/scripts/setup.py full
```

Subcomandos do setup.py:

| Subcomando | O que faz |
|---|---|
| `check` | Verifica dependencias e variaveis do .env |
| `oauth` | Gera refresh token via OAuth2 (abre browser) |
| `test` | Testa conexao listando contas acessiveis |
| `full` | Fluxo completo: check + oauth (se necessario) + test |

### Erros de setup: o que cada um quer dizer

O erro quase sempre aparece longe da causa. Esta tabela e o atalho:

| Sintoma | Causa real | Solucao |
|---|---|---|
| `CLOUD_PROJECT_NOT_APPROVED_FOR_PRODUCTION` (ou `ACTION_NOT_PERMITTED` em versao antiga) | Projeto Cloud em Test, alcanca so contas de teste | Pedir Explorer na Google Ads API Overview, nao na Central de API |
| Pedido de Explorer recusado | Projeto vinculado a conta de faturamento em **Free Trial** ou com billing suspenso | Migrar o projeto pro tier pago ou desvincular o billing dele. A API em si e gratuita |
| Funcionava e parou exatamente 7 dias depois | Token emitido com o app em status "Testes" | Publicar o app e **gerar o refresh token de novo** |
| `Acesso bloqueado: o app nao concluiu o processo de verificacao` / `Erro 403: access_denied` | App externo em "Testes" e o e-mail nao esta na lista de testadores | Adicionar em *Publico-alvo > Usuarios de teste*, ou melhor: publicar o app |
| `Erro 500` na tela de consentimento | Propagacao, o app foi publicado ha poucos minutos | Esperar de 10 a 15 minutos. Nao e erro de configuracao |
| Credencial "invalida" sem motivo aparente | Passo 2: API ativada ou credencial criada no projeto errado | Conferir o seletor de projeto e refazer no projeto certo |
| `DEVELOPER_TOKEN_NOT_APPROVED` | Erro do fluxo antigo, praticamente extinto desde 09/09/2026 | Tratar como nivel de acesso do projeto Cloud |
| `The customer account can't be accessed because it is not yet enabled or has been deactivated` | A conta do Google Ads em si esta desativada | Nao e problema de API. Conferir no painel do Google Ads |
| `PERMISSION_DENIED` / `USER_PERMISSION_DENIED` | A conta do OAuth nao tem acesso ao customer ID, ou falta o login customer ID do MCC | Conferir `GOOGLE_ADS_LOGIN_CUSTOMER_ID` e o acesso no MCC |

### 5. Cadastro de contas (contas.md) — SETUP CONVERSACIONAL

Depois que o `.env` estiver preenchido e o teste passar, o agente DEVE proativamente guiar o cadastro de contas:

1. No escopo autorizado, rode `read.py accounts` para listar as contas de acesso direto. O comando atualiza a tabela do Google no `contas.md` da raiz. Indique esse arquivo ao usuário. Use `--sem-salvar` para apenas consultar. Registre vínculos de MCC confirmados na seção do cliente, fora da tabela automática.
2. Perguntar ao usuario: "Qual a tua principal conta Google Ads? Me passa o nome do cliente, e eu preencho o contas.md pra ti."
3. Para cada cliente, perguntar:
   - Nome do cliente
   - Customer ID (sem hifens) e MCC, se houver
4. Preencher o `contas.md` automaticamente com as respostas
5. Perguntar: "Quer cadastrar mais algum cliente?"

## Cadastro de clientes (contas.md)

**Arquivo:** `contas.md` na raiz do GUIA. Se faltar, rode `python3 .kit/guia_config.py` na raiz.
Localize o cliente pelo nome ou slug. Use a seção **Google Ads** do bloco dele em Markdown, conforme `contas.example.md`.
Atualize só os campos confirmados dessa plataforma, preservando os demais clientes e integrações. Confirme contas ambíguas antes de agir.

Antes de executar qualquer operacao, o agente DEVE ler este arquivo para resolver nomes de clientes para IDs.
Quando o usuario disser "insights do Meu Cliente no Google" ou "campanhas da Meu Cliente", consultar o contas.md
para obter o Customer ID do cliente (sem hífens).

Se o cliente nao estiver cadastrado, perguntar os dados e oferecer para adicionar ao arquivo.

## Versão da API

A versão estável verificada em 27/12/2026 é a [v26.3](https://developers.google.com/google-ads/api/docs/release-notes), lançada em 09/12/2026. Use o SDK [google-ads 35.2.0](https://pypi.org/project/google-ads/35.2.0/) com namespace `v26`. Veja `references/api-reference.md` para campos, GAQL e mudanças. Os exemplos offline em `references/google-docs/` são históricos da v24. Confirme campos e mudanças na documentação vigente.

## Servidor MCP oficial do Google Ads

Quando o usuário pedir ajuda com o conector, leia [o guia de configuração](references/mcp-server.md). Confira a versão e as ferramentas habilitadas. O [servidor oficial](https://developers.google.com/google-ads/api/docs/developer-toolkit/mcp-server) pode permitir alterações de recursos, rótulos e palavras-chave negativas. O inicializador local não impõe o modo de consulta.

- A prévia e os limites de conta da skill se aplicam aos scripts do GUIA. Não use o MCP para contornar a aprovação ou uma restrição de acesso.
- O `mcp/servidor.sh` prepara credenciais temporárias para o conector. Executar `mcp/criar-adc.py` sem opções só confere a presença dos campos.
- Ao compartilhar resultados, mostre apenas o necessário. O provedor da IA pode processar o conteúdo devolvido pelo conector.

## Como usar

Todos os scripts estao em `.claude/skills/google-ads/scripts/`. O padrao e:

```
python3 <script>.py <subcomando> [argumentos]
```

Interprete o pedido e execute o script adequado no terminal disponível. Se não houver terminal, mostre o comando para o usuário executar na pasta do projeto.

---

## Referencia rapida de operacoes

### Leitura (read.py)

| Subcomando | O que faz | Exemplo |
|---|---|---|
| `accounts` | Lista as contas de acesso direto e atualiza `contas.md` na raiz | `read.py accounts` |
| `campaigns` | Status, motivo, datas, lances, orçamento, moeda e métricas | `read.py campaigns --customer-id 1234567890 --campaign-id 456` |
| `ad-groups` | Ad groups de uma campanha | `read.py ad-groups --customer-id 1234567890 --campaign-id 456` |
| `keywords` | Keywords com QS, match type, metricas | `read.py keywords --customer-id 1234567890 --campaign-id 456` |
| `ads` | Anuncios RSA com headlines e descriptions | `read.py ads --customer-id 1234567890 --campaign-id 456` |
| `search-terms` | Termos de busca com metricas | `read.py search-terms --customer-id 1234567890` |
| `extensions` | Assets/extensoes (sitelinks, callouts) | `read.py extensions --customer-id 1234567890` |
| `negative-keywords` | Negativas (campaign e ad group) | `read.py negative-keywords --customer-id 1234567890` |
| `quality-scores` | QS decomposto (creative, landing, ctr) | `read.py quality-scores --customer-id 1234567890` |

### Insights (insights.py)

| Subcomando | O que faz | Exemplo |
|---|---|---|
| `account` | KPIs da conta | `insights.py account --customer-id 1234567890 --date-range LAST_30_DAYS` |
| `campaign` | Metricas por campanha | `insights.py campaign --customer-id 1234567890 --date-range LAST_7_DAYS` |
| `ad-group` | Metricas por ad group | `insights.py ad-group --customer-id 1234567890 --campaign-id 456` |
| `keyword` | Metricas por keyword | `insights.py keyword --customer-id 1234567890 --campaign-id 456` |
| `daily` | Evolucao diaria | `insights.py daily --customer-id 1234567890 --since 2026-03-01 --until 2026-03-31` |
| `device` | Breakdown por dispositivo | `insights.py device --customer-id 1234567890 --date-range LAST_30_DAYS` |
| `hourly` | Breakdown por hora do dia | `insights.py hourly --customer-id 1234567890 --date-range LAST_7_DAYS` |

`read.py campaigns` e `insights.py campaign` mostram campanhas não removidas, inclusive pausadas e sem gasto. O filtro `--campaign-id` é opcional. Os relatórios por dia, hora e dispositivo também identificam a campanha. Em consultas segmentadas a API pode omitir linhas com métricas zeradas. Para consultar um período exato, forneça `--since` e `--until` juntos. O intervalo padrão corresponde aos últimos 30 dias completos no fuso da conta.

Parametros comuns de insights:

| Parametro | O que faz | Exemplo |
|---|---|---|
| `--customer-id` | ID da conta (sem hifens) | `1234567890` |
| `--date-range` | Periodo relativo | `LAST_7_DAYS`, `LAST_30_DAYS`, `THIS_MONTH` |
| `--since` / `--until` | Periodo especifico | `2026-03-01` / `2026-03-31` |
| `--campaign-id` | Filtrar por campanha | `123456789` |
| `--limit` | Limite de resultados | `50` |

### Prévia e aprovação de alterações

Os comandos `create.py`, `update.py` e `delete.py` exigem `--customer-id` explícito da conta de anúncios com dez dígitos. A conta padrão serve para consultas. Se o dono desejar restringir escritas a uma conta, ele pode definir `GUIA_GOOGLE_WRITE_CUSTOMER_ID` no editor, no `.env` da raiz. Em branco, prevalecem as permissões da plataforma. Nunca modifique essa restrição pelo agente.

1. Confirme o cliente no `contas.md`. Para criar campanhas, use primeiro `--validate-only`. Ele consulta o Google sem criar recursos.
2. Rode o comando desejado sem `--validate-only` e sem `--aplicar`. A prévia consulta a conta sem gravar. Apresente cliente, conta, recurso, ação, moeda, valores atuais e propostos, além do impacto. Para anúncios, mostre os textos e o destino aprovados sem expor parâmetros sensíveis.
3. Aguarde a aprovação do usuário. Repita o comando com os mesmos argumentos mais `--aplicar CODIGO` (ou `--apply CODIGO`), usando o campo `apply_code` da prévia. O código vincula os parâmetros ao plano. Ele não identifica quem aprovou. Não o calcule manualmente. Se houver divergência, apresente nova prévia e aguarde a confirmação.
4. Não repita gravações automaticamente. Se houver erro ou demora na resposta, confira a conta no Google antes de retomar. A edição de verba bloqueia orçamentos compartilhados, não diários ou com associação incerta. Confira no painel as campanhas afetadas. A alteração de orçamento e status segue em uma transação e o script relê os valores para confirmar a atualização.

Quem só consulta relatórios deve receber [acesso efetivo somente leitura no Google Ads](https://developers.google.com/google-ads/api/docs/oauth/access-model), inclusive pelo MCC. O código da prévia e as preferências locais complementam as permissões da plataforma.

### Criacao (create.py)

| Subcomando | O que faz | Exemplo |
|---|---|---|
| `campaign` | Valida campanha sem criar | `create.py campaign --customer-id 1234567890 --name "Search-Leads" --type SEARCH --budget 5000 --eu-political-ads no --validate-only` |
| `ad-group` | Cria ad group | `create.py ad-group --customer-id 1234567890 --campaign-id 456 --name "Broad-Keywords"` |
| `keyword` | Adiciona keywords | `create.py keyword --customer-id 1234567890 --ad-group-id 456 --text "marketing digital" --match-type PHRASE` |
| `rsa` | Cria Responsive Search Ad | `create.py rsa --customer-id 1234567890 --ad-group-id 456 --headlines "h1\|h2\|h3" --descriptions "d1\|d2" --url "https://example.com"` |
| `sitelink` | Cria sitelink | `create.py sitelink --customer-id 1234567890 --campaign-id 456 --text "Fale Conosco" --url "https://..."` |
| `callout` | Cria callout | `create.py callout --customer-id 1234567890 --campaign-id 456 --text "Frete Gratis"` |
| `negative` | Adiciona negativa | `create.py negative --customer-id 1234567890 --campaign-id 456 --text "gratis" --match-type EXACT` |

**Para criar uma campanha**, confira o cliente, a moeda, o orçamento e a declaração de publicidade política da UE (`--eu-political-ads yes` ou `no`). Valide primeiro com `--validate-only` na conta autorizada. Esse modo envia a solicitação ao Google sem gravar. Se a validação passou, gere a prévia sem essa opção e siga o fluxo de aprovação. A campanha fica pausada e o orçamento é exclusivo. Uma falha no lote impede a criação de ambos.

- Search e Display começam com CPC manual. Para maximizar conversões passe `--maximize-conversions`. Para CPA desejado use `--target-cpa 25.00` na moeda da conta. O script configura `MaximizeConversions` com meta em Search e Performance Max e `TargetCpa` em Display.
- Em Search, o script inclui Pesquisa Google e parceiros de pesquisa, com expansão para Display desligada. Confira a configuração em `read.py campaigns` antes de ativar.
- Para Display, use `--type DISPLAY` também em `ad-group`. O criador de anúncios desta skill cobre RSA de Search.
- Performance Max padrão (`--type PMAX`) maximiza conversões e aceita `--target-cpa`. Com as diretrizes de marca, informe os IDs de dois assets existentes da conta, `--business-name-asset-id` e `--logo-asset-id` (quadrado). Eles são associados no mesmo lote. Se o usuário escolheu desativar as diretrizes de marca, use `--no-brand-guidelines` e configure os assets no grupo de recursos. A skill cria a campanha, sem montar grupos de recursos, feed ou variantes de viagem e serviços locais.
- Antes de ativar, confira segmentação, redes, recursos, lances e conversões. Negativas, sitelinks e callouts podem afetar imediatamente uma campanha ativa.

### Edicao (update.py)

| Subcomando | O que faz | Exemplo |
|---|---|---|
| `campaign` | Editar status, orçamento, nome | `update.py campaign --customer-id 1234567890 --campaign-id 456 --status ENABLED --budget 10000` |
| `ad-group` | Editar status, CPC | `update.py ad-group --customer-id 1234567890 --ad-group-id 456 --status PAUSED` |
| `keyword` | Editar status, bid | `update.py keyword --customer-id 1234567890 --ad-group-id 789 --keyword-id 456 --status ENABLED` |
| `ad` | Editar status | `update.py ad --customer-id 1234567890 --ad-group-id 789 --ad-id 456 --status PAUSED` |

### Exclusao (delete.py)

Para remover, use `delete.py`. O comando de edição não aceita `--status REMOVED`. Informe o impacto nos anúncios vinculados e confirme a remoção separadamente. Se o pedido for só interromper a veiculação, use a pausa.

| Subcomando | O que faz | Exemplo |
|---|---|---|
| `campaign` | Prévia da remoção de campanha | `delete.py campaign --customer-id 1234567890 --campaign-id 456` |
| `ad-group` | Prévia da remoção de grupo | `delete.py ad-group --customer-id 1234567890 --ad-group-id 789` |
| `keyword` | Remove keyword | `delete.py keyword --customer-id 1234567890 --ad-group-id 789 --keyword-id 456` |
| `negative` | Remove negativa | `delete.py negative --customer-id 1234567890 --criterion-id 456 --level campaign --parent-id 789` |
| `ad` | Remove anuncio | `delete.py ad --customer-id 1234567890 --ad-group-id 456 --ad-id 789` |

### Keyword Planner (keyword_planner.py)

Descoberta de keywords novas e metricas historicas via `KeywordPlanIdeaService` (sem precisar criar campanha). Defaults pra Brasil: `location-id=2076`, `language-id=1014` (Portugues).

| Subcomando | O que faz | Exemplo |
|---|---|---|
| `ideas` | Gera ideias de keywords a partir de seed terms e/ou URL. Retorna volume mensal, CPC top of page (low/high), competicao (LOW/MEDIUM/HIGH) e index 0-100 | `keyword_planner.py ideas --keywords "marketing digital\|automacao com ia" --limit 50` |
| `historical-metrics` | Volume/CPC historico de uma lista de keywords (sem gerar novas). Retorna tambem volume mes-a-mes dos ultimos 12 meses | `keyword_planner.py historical-metrics --keywords "claude code\|cursor ai\|github copilot"` |

Parametros comuns dos dois subcomandos:

| Parametro | O que faz | Default |
|---|---|---|
| `--customer-id` | ID da conta (sem hifens) | `GOOGLE_ADS_CUSTOMER_ID` |
| `--keywords` | Seeds separadas por `\|`. `ideas` aceita ate 20, `historical-metrics` ate 10000 | — |
| `--url` | URL como seed (so `ideas`). Combinavel com `--keywords` | — |
| `--location-id` | Geo target constant ID. Multiplos separados por virgula | `2076` (Brasil) |
| `--language-id` | Language constant ID | `1014` (Portugues) |
| `--network` | `GOOGLE_SEARCH` ou `GOOGLE_SEARCH_AND_PARTNERS` | `GOOGLE_SEARCH_AND_PARTNERS` |
| `--include-adult` | Inclui keywords adultas | `false` |
| `--limit` | Limita N resultados (so `ideas`, ordenado por volume DESC) | sem limite |

Geo target constants comuns: `2076` Brasil, `1001773` Sao Paulo, `1001852` Rio de Janeiro, `2840` USA. Lista completa: https://developers.google.com/google-ads/api/data/geotargets

Language constants: `1014` Portugues, `1000` Ingles, `1003` Espanhol. Lista: https://developers.google.com/google-ads/api/data/codes-formats#languages

---

## Aprendizados (memória persistente)

**Arquivo:** `aprendizados.md` (na raiz da skill, `.claude/skills/google-ads/aprendizados.md`)

O agente DEVE:
1. **Ler `aprendizados.md` no início de QUALQUER operação de criação** (campanha, ad group, keyword, RSA)
2. **Quando o usuário corrigir algo**, perguntar: "Quer que eu registre isso nos aprendizados?"
3. **Quando o usuário pedir** ("lembra disso", "registra"), registrar imediatamente
4. **Não duplicar** — verificar se já existe regra similar antes de adicionar

## Registro no historico (apos acoes de escrita)

Depois de qualquer acao que modifica a conta (create, update, delete, pause, activate),
o agente DEVE perguntar:

> "Quer que eu registre essa acao no historico de otimizacoes?"

Se o usuario confirmar, registrar num arquivo `historico.md` na raiz do workspace com:
- Cliente, o que foi feito (com IDs), motivo, hipotese e metricas antes.

Essa regra garante que o historico de otimizacoes nao se perde.

## Regras de seguranca

O agente DEVE seguir estas regras ao executar operacoes:

1. **Criar pausados** — campanhas, grupos de anúncios, palavras-chave positivas e anúncios usam PAUSED
2. **Confirmar antes de deletar** — perguntar ao usuario antes de executar delete
3. **Confirmar antes de ativar** — perguntar antes de mudar status para ENABLED
4. **Ativar apenas os itens aprovados** — revise grupos, palavras-chave e anúncios selecionados antes de ativar a campanha. Preserve as demais pausas.
5. **Respeitar rate limits** — se receber erro de rate limit (RESOURCE_EXHAUSTED), aguardar antes de refazer consultas. Em gravações, verificar o painel e gerar uma nova prévia antes de qualquer repetição
6. **Orcamento com cuidado** — ao alterar budget, confirmar o valor com o usuario. O parâmetro `--budget` recebe centavos inteiros (5000 = R$ 50,00 em BRL). Verifique se o orçamento é compartilhado antes de editar.
7. **Nunca hardcodar tokens** — sempre usar o `.env` da raiz. Nunca colar credencial dentro de comando Bash nem de arquivo versionado
8. **Nunca assumir origem de dados** — ao mostrar insights no nivel da conta, SEMPRE quebrar por campanha antes de atribuir resultados a uma campanha especifica
9. **Moeda** — use `customer.currency_code`. O JSON preserva os micros da API. Exiba `metrics.cost`, `metrics.average_cpc_currency`, `metrics.cost_per_conversion_currency` e `campaign_budget.amount` sem dividir novamente. Para orçamento total, use `campaign_budget.total_amount`.
10. **NUNCA usar MCPs** — esta skill usa SOMENTE os scripts Python locais, NUNCA tools de MCP (adloop, google-ads-mcp, etc)

## Fluxos comuns

### Criar campanha Search completa

1. `create.py campaign` — validar com `--validate-only`, mostrar prévia e criar PAUSED após aprovação. Use a prévia em cada etapa de escrita.
2. `create.py ad-group` — cria ad group PAUSED
3. `create.py keyword` — adiciona keywords (repetir para cada keyword)
4. `create.py rsa` — cria Responsive Search Ad
5. `create.py sitelink` — adiciona sitelinks (opcional)
6. `create.py callout` — adiciona callouts (opcional)
7. Validar: `read.py campaigns`, `read.py ads`, `read.py keywords`
8. Ativar somente os itens aprovados, deixando a campanha por último.

### Auditoria de conta

1. `insights.py account` — visao geral
2. `insights.py campaign` — performance por campanha
3. `read.py quality-scores` — QS decomposto
4. `read.py search-terms` — termos de busca (negativar irrelevantes)
5. `insights.py device` — breakdown por dispositivo
6. `read.py negative-keywords` — conferir negativas

### Puxar relatorio de performance

1. `insights.py campaign --date-range LAST_30_DAYS`
2. `insights.py daily --since 2026-03-01 --until 2026-03-31`
3. `insights.py keyword --campaign-id XXX`

### Pesquisa de keywords antes de criar campanha

1. `keyword_planner.py ideas --keywords "tema 1|tema 2"` — descobre keywords relacionadas com volume e CPC estimado
2. `keyword_planner.py ideas --url https://site-do-cliente.com.br --limit 100` — gera ideias a partir da landing page
3. `keyword_planner.py historical-metrics --keywords "lista|de|keywords|escolhidas"` — valida volume/CPC das que vai usar
4. `create.py keyword --customer-id 1234567890 --ad-group-id 456 --text "keyword escolhida" --match-type PHRASE` — adiciona ao ad group
