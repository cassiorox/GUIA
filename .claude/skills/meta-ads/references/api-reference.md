# Meta Ads GUIA - Referencia de API

Consulte este arquivo quando precisar de detalhes sobre parametros especificos.

## Versao da API (Graph / Marketing API)

**Marketing API v27.0** revisada em dezembro de 2026 com [facebook-business 27.0.2](https://pypi.org/project/facebook-business/27.0.2/). O código define `API_VERSION` em `scripts/lib/__init__.py` e envia a versão ao inicializar o SDK. Para chamadas diretas use `https://graph.facebook.com/v27.0/...`.

Ao atualizar, confira a [referência oficial](https://developers.facebook.com/docs/marketing-api/reference/v27.0/) e os changelogs, revise os parâmetros e teste a nova combinação de API e SDK. A Graph API e a Marketing API têm calendários de suporte distintos.

| Versao | Lancamento | Fim de suporte |
|---|---|---|
| `v27.0` (atual) | 04/11/2026 | A confirmar |
| `v26.0` | 29/07/2026 | TBD |
| `v25.0` | 18/02/2026 | TBD na Marketing API (Graph API: 29/07/2028) |
| `v24.0` | 08/10/2025 | encerrada na Marketing API em 06/10/2026 |
| `v23.0` | 29/05/2025 | encerrada na Marketing API em 09/06/2026 |

Graph API (paginas, posts, Instagram organico): **v21.0 sai em 21/01/2027** e **v22.0 em 20/05/2027**. Qualquer script com URL `graph.facebook.com/v21.0` ou `v22.0` fixa quebra nessas datas.

### Mudancas relevantes da v27.0 (Marketing API)

- **Lookalike**: `lookalike_spec.country` e `lookalike_spec.location_spec` rejeitados na criacao (v27.0+ ja; todas as versoes ~90 dias apos 04/11/2026). Spec minimo: `{"ratio":0.01}`. Lookalikes existentes seguem entregando; `GET` ainda devolve `country` dos antigos.
- **Dispositivos (Vendas)**: conjunto de Vendas (sem destino App) cujo targeting tem `user_device` ou `user_os` liga por padrao `targeting_automation.individual_setting.device = 1`. Opt-out: `device: 0`. Nao vale pra Categoria Especial de Anuncio. Todas as versoes ~90 dias depois.
- **Produtos do catalogo no criativo**: sem `product_extensions` explicito, a Meta pode ativar quando houver match de alta confianca. Opt-out: `degrees_of_freedom_spec.creative_features_spec.product_extensions.enroll_status = OPT_OUT`. Previa: `GET /{ad-account-id}/product_extensions/catalog_suggestions_preview`.
- **Lead Ads**: novo `phone_otp_verification_type` (`NOT_ENABLED`, `OTP_REQUIRED`, `OTP_OPTIONAL`) no formulário. Para `OTP_OPTIONAL`, envie `ad_account_id` de conta elegível. Aceite `null` em leituras antigas. O antigo `is_phone_sms_verify_enabled` segue funcionando.
- **`meta_moment_maker_spec`** descontinuado (usar `product_type` = `ADS_BURST`/`ADS_SUPER_BURST` em `reachfrequencypredictions`).
- **Catalog Batch API** (`POST /{catalog-id}/batch`) descontinuada; migrar para `/items_batch`.
- **Video insights**: `total_video_consumption_rate` nao e mais retornado em nenhuma versao desde o inicio de nov/2026.
- **Posts**: `is_ai_generated` permite marcar/desmarcar o selo de IA ao editar post (`POST /{post-id}`).
- **Anuncios no Status do WhatsApp** disponiveis via Marketing API.

Changelog oficial: https://developers.facebook.com/documentation/ads-commerce/marketing-api/marketing-api-changelog/version27.0 (resumo em `meta-docs/changelog-v27.md`).

### Mudancas relevantes da v26.0 (Marketing API)

- **Instagram Explore Feed removido**: `explore` e `explore_home` nao existem mais em `instagram_positions`; especificar retorna erro. Remover de qualquer targeting.
- **Advantage+ Audience (HEC-F)**: conjunto de habitacao/emprego/credito com targeting restrito exige `targeting_automation.advantage_audience` explicito (`0` ou `1`); omitir retorna `ADS_TARGETING__REQUIRE_EXPLICIT_ADVANTAGE_AUDIENCE_FLAG`. Recomendado: passar sempre explicito nesses nichos (os scripts desta skill nao passam sozinhos).
- **Messenger Stories**: valor `story` removido de `messenger_positions` (silencioso).
- **Poll ads**: `poll_spec` e `interactive_components_spec.poll` indisponiveis.
- **Shop Ads**: criativos elegiveis defaultam pra `destination_spec.destination_type=WEBSITE_AND_SHOP` quando a conta tem shop; opt-out com `WEBSITE_AND_SHOP_OPT_OUT`.
- **Delivery Estimate**: campos `daily_outcomes_curve`, `budget_guardrail`, `estimate_dau` removidos.
- **WhatsApp Status**: novos recursos (identity spec, carrossel ate 10 cards, otimizacao offsite pra Sales/Leads/Engagement).
- **Protocolo**: `pretty`, `debug`, `If-None-Match` ignorados; `date_format` e `GET /?ids=...` retornam erro.
- **27/10/2026**: a maioria dessas remocoes passa a valer pra TODAS as versoes, inclusive chamadas sem versao.

Changelog oficial: https://developers.facebook.com/docs/graph-api/changelog/version26.0
Documentacao completa baixada (scrape 09/08/2026): ver pasta `meta-docs/` ao lado deste arquivo (`INDEX.md` tem o mapa).

## Criar e consultar campanhas

- [Campanhas na v27](https://developers.facebook.com/docs/marketing-api/reference/adcampaigngroup/) e [operações em /campaigns](https://developers.facebook.com/docs/marketing-api/reference/ad-account/campaigns/). Use `--validate-only` para enviar `execution_options=["validate_only"]` e testar o pedido sem gravação. O SDK também aceita essa opção em conjuntos, criativos e anúncios.
- Na criação, `--special-ad-categories` e `--special-ad-category-country` recebem valores separados por vírgula. Confirme os requisitos da [categoria](https://developers.facebook.com/documentation/ads-commerce/marketing-api/audiences/special-ad-category). Use `--promoted-object` para informar o objeto promovido quando exigido pela campanha.
- Defina orçamento diário ou total em apenas um nível. Sem verba na campanha, a skill envia `is_adset_budget_sharing_enabled=false` por padrão. A opção `--share-adset-budget` autoriza o compartilhamento quando o conjunto for elegível.
- Em [Insights](https://developers.facebook.com/docs/graph-api/reference/adaccount/insights/), use `--level campaign` para comparar campanhas de uma conta. Para uma campanha específica, use `insights.py campaign --id 123`. Combine `--since` e `--until` ou escolha `--time-range` ou `--time-ranges`. Datas explícitas têm prioridade sobre o período relativo. Em relatórios assíncronos, ajuste `--timeout` em segundos se precisar de mais de 15 minutos.

## Objetivos de campanha (--objective)

| Valor | Descricao |
|---|---|
| `OUTCOME_LEADS` | Geracao de leads |
| `OUTCOME_TRAFFIC` | Trafego para site |
| `OUTCOME_SALES` | Conversoes/vendas |
| `OUTCOME_AWARENESS` | Reconhecimento de marca |
| `OUTCOME_ENGAGEMENT` | Engajamento |
| `OUTCOME_APP_PROMOTION` | Instalacao de app |

## Metas de otimizacao (--optimization-goal)

| Valor | Uso |
|---|---|
| `LINK_CLICKS` | Cliques no link |
| `LANDING_PAGE_VIEWS` | Visualizacoes da LP |
| `IMPRESSIONS` | Impressoes |
| `REACH` | Alcance |
| `LEAD_GENERATION` | Leads (formulario) |
| `OFFSITE_CONVERSIONS` | Conversoes no site |
| `VALUE` | Valor de conversao |
| `CONVERSATIONS` | Mensagens |

## Estrategias de lance (--bid-strategy)

| Valor | Descricao |
|---|---|
| `LOWEST_COST_WITHOUT_CAP` | Menor custo (sem limite) |
| `LOWEST_COST_WITH_BID_CAP` | Menor custo com teto |
| `COST_CAP` | Custo-alvo |

## Status possiveis (--status)

- `ACTIVE` -- ativo
- `PAUSED` -- pausado
- `DELETED` -- deletado
- `ARCHIVED` -- arquivado

## Tipos de CTA (--call-to-action-type)

LEARN_MORE, SHOP_NOW, SIGN_UP, DOWNLOAD, GET_OFFER, GET_QUOTE, SUBSCRIBE, WATCH_MORE, APPLY_NOW, BOOK_TRAVEL, CONTACT_US

## Estrutura de targeting (--targeting)

```json
{
  "geo_locations": {
    "countries": ["BR"],
    "regions": [{"key": "3847"}],
    "cities": [{"key": "2345678", "radius": 10, "distance_unit": "kilometer"}]
  },
  "age_min": 18,
  "age_max": 65,
  "genders": [0],
  "interests": [
    {"id": "6003139266461", "name": "Design"}
  ],
  "behaviors": [
    {"id": "6015235495172", "name": "Purchase behavior"}
  ],
  "custom_audiences": [
    {"id": "AUDIENCE_ID"}
  ],
  "excluded_custom_audiences": [
    {"id": "AUDIENCE_ID"}
  ],
  "publisher_platforms": ["facebook", "instagram"],
  "facebook_positions": ["feed", "story", "reels"],
  "instagram_positions": ["stream", "story", "reels"],
  "device_platforms": ["mobile", "desktop"]
}
```

Publico aberto (broad targeting): use apenas `geo_locations` + `age_min`/`age_max`, sem interests/behaviors.

## Estrutura de object_story_spec (--object-story-spec)

### Imagem simples
```json
{
  "page_id": "PAGE_ID",
  "instagram_user_id": "IG_USER_ID",
  "link_data": {
    "link": "https://seusite.com?utm_source=facebook",
    "message": "Texto do post",
    "name": "Titulo do link",
    "description": "Descricao",
    "image_hash": "HASH_DA_IMAGEM",
    "call_to_action": {"type": "LEARN_MORE"}
  }
}
```

### Carrossel
```json
{
  "page_id": "PAGE_ID",
  "link_data": {
    "message": "Texto do post",
    "link": "https://seusite.com",
    "child_attachments": [
      {
        "link": "https://seusite.com/produto1",
        "image_hash": "HASH1",
        "name": "Titulo card 1",
        "description": "Desc card 1",
        "call_to_action": {"type": "LEARN_MORE"}
      },
      {
        "link": "https://seusite.com/produto2",
        "image_hash": "HASH2",
        "name": "Titulo card 2"
      }
    ],
    "multi_share_end_card": false
  }
}
```

### Video
```json
{
  "page_id": "PAGE_ID",
  "video_data": {
    "video_id": "VIDEO_ID",
    "message": "Texto do post",
    "title": "Titulo",
    "link_description": "Descricao",
    "call_to_action": {"type": "LEARN_MORE", "value": {"link": "https://seusite.com"}}
  }
}
```

## Date presets para insights (--date-preset)

A CLI usa os períodos do SDK, incluindo `today`, `yesterday`, `last_7d`, `last_30d`, `this_month`, `last_month`, `last_quarter`, `last_year` e `maximum`. Confira todos em `insights.py account --help`.

## Breakdowns para insights (--breakdowns)

age, gender, country, region, publisher_platform, platform_position, device_platform, impression_device, dma, frequency_value, hourly_stats_aggregated_by_advertiser_time_zone, hourly_stats_aggregated_by_audience_time_zone, place_page_id, product_id

## Time increments para insights (--time-increment)

1 (diario), 7 (semanal), 14 (quinzenal), 28 (mensal), monthly, all_days

## Campos de insights mais usados (--fields)

impressions, clicks, spend, cpc, cpm, ctr, reach, frequency, actions, cost_per_action_type, conversions, cost_per_conversion, purchase_roas, video_avg_time_watched_actions, video_p25_watched_actions, video_p50_watched_actions, video_p75_watched_actions, video_p100_watched_actions, quality_ranking, engagement_rate_ranking, conversion_rate_ranking

## Orcamento: valores em centavos

| Valor real | Valor no parametro |
|---|---|
| R$ 20/dia | `--daily-budget 2000` |
| R$ 50/dia | `--daily-budget 5000` |
| R$ 100/dia | `--daily-budget 10000` |
| US$ 10/dia | `--daily-budget 1000` |

## Lookalike spec (--spec)

```json
{"ratio": 0.01}
```

- `ratio`: 0.01 = 1% (mais similar), 0.10 = 10% (mais amplo)
- Defina o país no conjunto em `targeting.geo_locations.countries`, por exemplo `["BR"]`. Omita `country` e `location_spec` do lookalike.

## Schemas de audiencia (--schema)

EMAIL, PHONE, FN (first name), LN (last name), MADID (mobile advertiser ID), GEN (gender), DOB (date of birth), CT (city), ST (state), ZIP, COUNTRY

Dados devem ser hasheados em SHA256 antes de enviar (o SDK faz isso automaticamente).
