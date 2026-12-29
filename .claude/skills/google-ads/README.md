# Google Ads GUIA

Skill de execucao para Google Ads no ecossistema GUIA. Usa o SDK oficial `google-ads` do Python com queries GAQL.

## Instalacao

Use Python 3.10 a 3.14 (exemplo com 3.12). Execute na raiz do GUIA.

```bash
python3.12 -m venv .claude/skills/google-ads/.venv
source .claude/skills/google-ads/.venv/bin/activate
python3 -m pip install -r .claude/skills/google-ads/requirements.txt
python3 .claude/skills/google-ads/scripts/setup.py --check-version
python3 -m unittest discover -s .claude/skills/google-ads/tests
```

Os testes usam o SDK oficial e simulam as chamadas de rede. Nos demais exemplos, use o mesmo ambiente virtual. Em um novo terminal, ative-o de novo ou chame `.claude/skills/google-ads/.venv/bin/python` diretamente a partir da raiz.

## Configuracao

### Opcao 1: Setup automatico (recomendado)

```bash
python3 .kit/guia_config.py
cd .claude/skills/google-ads/scripts

# Verifica o que falta
python3 setup.py check

# Preencha GOOGLE_ADS_CLIENT_ID e GOOGLE_ADS_CLIENT_SECRET no .env da raiz pelo editor.
# Depois gere o refresh token automaticamente:
python3 setup.py oauth

# Teste a conexao:
python3 setup.py test

# Ou faca tudo de uma vez:
python3 setup.py full
```

Documentacao oficial Google Ads API: https://developers.google.com/google-ads/api/docs/get-started/introduction

### Opcao 2: Manual

No editor, preencha a seção Google Ads do `.env` da raiz. Exemplo:

```
GOOGLE_ADS_CLIENT_ID="seu-client-id.apps.googleusercontent.com"
GOOGLE_ADS_CLIENT_SECRET="seu-client-secret"
GOOGLE_ADS_REFRESH_TOKEN="gerado pelo setup.py oauth"
GOOGLE_ADS_LOGIN_CUSTOMER_ID="1234567890"
```

Cadastre IDs por cliente na seção Google Ads do `contas.md` da raiz.

**Nao existe mais developer token.** O Google aposentou em 09/09/2026. O nivel de acesso agora
pertence ao projeto do Google Cloud que gerou essas credenciais OAuth, e ele precisa estar em
**Explorer** ou acima. O passo a passo completo, com as pegadinhas, esta no `SKILL.md`.

## Scripts

| Script | Funcao |
|--------|--------|
| `read.py` | Leitura de campanhas, ad groups, keywords, ads, search terms |
| `insights.py` | Metricas e breakdowns (account, campaign, daily, device, hourly) |
| `create.py` | Criar campanhas, ad groups, keywords, RSAs, extensoes |
| `update.py` | Editar status, orcamento, bids |
| `delete.py` | Remover campanhas, grupos, palavras-chave, negativas e anúncios após a prévia |
| `keyword_planner.py` | Pesquisa de keywords (volume, CPC, competicao) via KeywordPlanIdeaService |

## Uso

```bash
python3 .kit/guia_config.py
cd .claude/skills/google-ads/scripts

# Listar contas
python3 read.py accounts

# Campanhas de uma conta
python3 read.py campaigns --customer-id 1234567890

# Insights dos ultimos 30 dias
python3 insights.py account --customer-id 1234567890 --date-range LAST_30_DAYS

# Validar Search com orçamento diário de 50,00 na moeda da conta, sem criar recursos
# Use "no" somente para campanhas sem publicidade política da UE.
python3 create.py campaign --customer-id 1234567890 --name "Search-Leads" --type SEARCH --budget 5000 --eu-political-ads no --validate-only

# Consultar uma campanha e seu desempenho no período
python3 read.py campaigns --customer-id 1234567890 --campaign-id 456
python3 insights.py campaign --customer-id 1234567890 --campaign-id 456 --date-range LAST_7_DAYS

# Pesquisa de keywords (Keyword Planner)
python3 keyword_planner.py ideas --keywords "marketing digital|automacao com ia" --limit 50
python3 keyword_planner.py historical-metrics --keywords "claude code|cursor ai"
```

## Antes de alterar uma conta

Para análises, prefira um usuário com acesso efetivo somente leitura no Google Ads, incluindo as permissões herdadas pelo MCC. O [modelo de acesso do Google](https://developers.google.com/google-ads/api/docs/oauth/access-model) usa o papel do usuário na conta. Para autorizar via OAuth, confirme a conta no navegador em até três minutos e mantenha o endereço de retorno fora do chat.

Para criar, editar ou remover, informe `--customer-id` mesmo se houver uma conta padrão. Se quiser limitar escritas a uma conta, preencha `GUIA_GOOGLE_WRITE_CUSTOMER_ID` no `.env` pelo editor com o ID de dez dígitos. Sem essa restrição opcional, os scripts podem alterar as contas permitidas pelo Google após a etapa de confirmação.

Por padrão, os três scripts consultam a conta e mostram uma prévia. O exemplo abaixo apenas consulta o Google. Substitua os IDs fictícios pelos cadastrados e execute na pasta `scripts`.

```bash
python3 update.py campaign --customer-id 1234567890 --campaign-id 456 --budget 5000
```

Revise cliente, conta, campanha, moeda, orçamento atual e proposto. Em BRL, 5000 centavos representam R$ 50 por dia. Só depois da aprovação repita o mesmo comando com `--aplicar CODIGO` ou `--apply CODIGO`, usando o campo `apply_code`. O código confere o plano e pode ser reproduzido por quem tem acesso ao ambiente. Ele não autentica a pessoa que aprovou.

A edição automática de verba exige orçamento diário exclusivo. Se houver compartilhamento ou dúvida sobre o vínculo, confira as campanhas no painel. O script envia as alterações de verba e status na [mesma transação](https://developers.google.com/google-ads/api/reference/rpc/v26/MutateGoogleAdsRequest) e relê os valores. Em caso de erro, confira o painel antes de repetir uma gravação.

## Compatibilidade e uso em produção

A [API v26.3](https://developers.google.com/google-ads/api/docs/release-notes) é acessada pelo namespace `v26` do [SDK 35.2.0](https://pypi.org/project/google-ads/35.2.0/). A validação pela API usa a conta informada. Após validar, omita `--validate-only` para gerar a prévia. Aplique o plano aprovado para criar a campanha pausada. Orçamento e campanha entram na mesma transação.

A criação aceita Search, Display e Performance Max padrão. Para esta última, passe os IDs de assets existentes em `--business-name-asset-id` e `--logo-asset-id`. Consulte o [guia da skill](SKILL.md) antes de criar. Anúncios de Display e grupos de recursos de Performance Max precisam ser configurados separadamente.

O JSON preserva valores originais em micros. Para exibição, use `metrics.cost`, `campaign_budget.amount`, `metrics.average_cpc_currency` e `metrics.cost_per_conversion_currency` na moeda da conta.

## Estrutura

```
google-ads/
├── SKILL.md              # Orquestrador (instrucoes pro Claude)
├── README.md             # Esta documentacao
├── .gitignore
├── references/
│   ├── api-reference.md  # Referencia de GAQL queries uteis
│   └── mcp-server.md     # Playbook do servidor MCP oficial do Google Ads
└── scripts/
    ├── lib/
    │   ├── __init__.py     # Auth, .env loader, helpers
    │   └── changes.py      # Prévia, conta, aprovação e verificação de valores
    ├── setup.py            # Setup interativo (check, oauth, test)
    ├── read.py             # Leitura
    ├── insights.py         # Metricas e breakdowns
    ├── create.py           # Criacao
    ├── update.py           # Edicao
    ├── delete.py           # Exclusao
    └── keyword_planner.py  # Keyword Planner (descoberta + metricas historicas)
```
