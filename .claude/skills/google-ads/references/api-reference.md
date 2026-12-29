# Referencia de GAQL Queries

Queries GAQL uteis para Google Ads, organizadas por caso de uso.

---

## API v26.3 e SDK 35.2.0

Verificação em 27/12/2026. A [v26.3](https://developers.google.com/google-ads/api/docs/release-notes) e a [biblioteca Python 35.2.0](https://pypi.org/project/google-ads/35.2.0/) saíram em 09/12/2026. A biblioteca reúne as atualizações menores no namespace `v26`. A v26.3 acrescentou relatórios de Lift e Partner Match, sem mudança incompatível na criação ou leitura de campanhas.

- Confira os [campos da campanha](https://developers.google.com/google-ads/api/fields/v26/campaign) e os [períodos GAQL](https://developers.google.com/google-ads/api/docs/query/date-ranges). Atributos de data da campanha usam `start_date_time` e `end_date_time`. Para métricas do período, filtre `segments.date`.
- Siga o [guia de criação](https://developers.google.com/google-ads/api/docs/campaigns/create-campaigns) e use [operações em lote](https://developers.google.com/google-ads/api/docs/mutating/bulk-mutate) para orçamento e campanha, com IDs temporários negativos distintos. Em [orçamento exclusivo](https://developers.google.com/google-ads/api/reference/rpc/v26/CampaignBudget), use `explicitly_shared = false` e omita o nome.
- Para [CPA desejado na estratégia padrão](https://developers.google.com/google-ads/api/docs/campaigns/bidding/strategy-types), use `campaign.maximize_conversions.target_cpa_micros` em Search e Performance Max e `campaign.target_cpa.target_cpa_micros` em Display. Aplicar o esquema de Display em Search causa `OPERATION_NOT_PERMITTED_FOR_CONTEXT`.
- Em [Search](https://developers.google.com/google-ads/api/reference/rpc/v26/Campaign.NetworkSettings), `target_search_network = true` inclui parceiros de pesquisa e requer `target_google_search = true`. A expansão para Display é controlada por `target_content_network`.
- Para [Performance Max](https://developers.google.com/google-ads/api/performance-max/create-campaign), respeite os lances compatíveis e os vínculos de marca exigidos na mesma operação de criação.
- Em relatórios [com segmentos](https://developers.google.com/google-ads/api/docs/reporting/zero-metrics), a ausência de linhas pode indicar métricas zeradas. Use a consulta de campanhas sem segmentos para verificar a existência e o status.
- Para validar a versão instalada sem autenticação, execute `.claude/skills/google-ads/.venv/bin/python .claude/skills/google-ads/scripts/setup.py --check-version` na raiz. Ao mudar a versão da API, alinhe o SDK no `requirements.txt`, os valores em `scripts/lib/__init__.py` e a suíte de testes.

**Nota critica sobre o developer token:** o Google aposentou os developer tokens em **09/09/2026**. O nivel de acesso passou a pertencer ao **projeto do Google Cloud** que gerou as credenciais OAuth, e conta MCC deixou de ser obrigatoria. O token continua aceito no header, porem ignorado, e sera rejeitado numa versao maior futura. Detalhe que pega muita gente: **ate a 31.4.0 a biblioteca Python recusava a configuracao sem o token**, mesmo com a API ja aceitando. Foi a 32.0.0 que removeu essa validacao. Fonte: https://developers.google.com/google-ads/api/docs/api-policy/developer-token

### Mudancas da v26 que importam pra gestor de trafego

- **Quebra:** `customer.conversion_tracking_setting.enhanced_conversions_for_leads_enabled` removido. Usar `conversion_tracking_setting.enablement_setting` (o que esta configurado) e `effective_enablement_setting` (o que vale de fato); enum `EnhancedConversionsConfig` = `ON`/`OFF`.
- **Quebra:** criterios de hotel no `AdGroupBidModifier` viraram genericos (`user_set_dates`, `advance_booking_window`, `length_of_booking`, `start_day_of_week`, `start_date_range`); `HotelDateSelectionType` → `DateSelectionType`.
- **Quebra:** Local Services Performance Max exige `country_code` e `listing_id` na criacao.
- Nos canais atendidos, a omissão de `contains_eu_political_advertising` depende de segmentação geográfica elegível no mesmo lote de criação. Como o script cria a campanha sem critérios geográficos, exige a declaração explícita do anunciante.
- Nova categoria de conversao `MESSAGE_LEAD` (conversa/mensagem que indica interesse, ex.: WhatsApp). Novo `ConversionAttributionEventType.CLICK`.
- Nova recomendacao `RAISE_BUDGET_PERFORMANCE_TOO_LOW` (Search) e, na v26.1, `OPTIMIZE_FOR_NEW_CUSTOMERS`.
- `CurrencyConstant.demand_gen_info.minimum_budget_per_day_micros`: orcamento minimo diario de Demand Gen por moeda.
- Search Lift (`SearchLiftKeywordBundle` + metricas `search_lift_*`) e `Campaign.lift_measurement_config`.
- **v26.1:** `CampaignBudget.budget_network_settings` (prioridade em cascata e teto por rede: Google, parceiros de pesquisa, Display); exclusao por faixa de renda em Performance Max (`CampaignCriterion` negativo com `income_range`); `LocalServicesEligibilityService`.
- **v26.2:** texto sobreposto em video no Demand Gen (`OVERLAY_TEXT_ON_VIDEOS`, ligado por padrao em anuncio novo); ajuste de sazonalidade (beta) em Demand Gen; alcance unico (`unique_users*`) no nivel da conta.

Deprecacoes relevantes pra gestor de trafego (consultar links oficiais abaixo): call-only ads deixam de servir em fev/2027; conversoes offline / Customer Match migrando para a Data Manager API.

A pasta `references/google-docs/` contém exemplos históricos da v24. Para campos da versão vigente, priorize as páginas oficiais acima.

Release notes oficiais: https://developers.google.com/google-ads/api/docs/release-notes
Sunset dates: https://developers.google.com/google-ads/api/docs/sunset-dates

---

## Account KPIs

```sql
SELECT
  metrics.cost_micros,
  metrics.impressions,
  metrics.clicks,
  metrics.conversions,
  metrics.conversions_value,
  metrics.ctr,
  metrics.average_cpc,
  metrics.cost_per_conversion,
  metrics.conversions_from_interactions_rate,
  metrics.search_impression_share
FROM customer
WHERE segments.date BETWEEN '{since}' AND '{until}'
```

## Campanhas

```sql
SELECT
  campaign.id,
  campaign.name,
  campaign.status,
  campaign.advertising_channel_type,
  campaign.bidding_strategy_type,
  campaign.maximize_conversions.target_cpa_micros,
  campaign.target_cpa.target_cpa_micros,
  campaign.network_settings.target_google_search,
  campaign.network_settings.target_search_network,
  campaign.network_settings.target_content_network,
  campaign.contains_eu_political_advertising,
  campaign.primary_status,
  campaign.primary_status_reasons,
  campaign.start_date_time,
  campaign.end_date_time,
  campaign_budget.amount_micros,
  campaign_budget.total_amount_micros,
  campaign_budget.period,
  campaign_budget.explicitly_shared,
  customer.currency_code,
  customer.time_zone,
  metrics.cost_micros,
  metrics.impressions,
  metrics.clicks,
  metrics.conversions,
  metrics.conversions_value,
  metrics.ctr,
  metrics.average_cpc,
  metrics.cost_per_conversion
FROM campaign
WHERE campaign.status != 'REMOVED'
  AND segments.date DURING LAST_30_DAYS
ORDER BY metrics.cost_micros DESC
```

## Ad Groups

```sql
SELECT
  ad_group.id,
  ad_group.name,
  ad_group.status,
  ad_group.type,
  ad_group.cpc_bid_micros,
  campaign.id,
  campaign.name,
  metrics.cost_micros,
  metrics.impressions,
  metrics.clicks,
  metrics.conversions
FROM ad_group
WHERE ad_group.status != 'REMOVED'
  AND campaign.id = {campaign_id}
ORDER BY metrics.cost_micros DESC
```

## Keywords com Quality Score

```sql
SELECT
  ad_group_criterion.keyword.text,
  ad_group_criterion.keyword.match_type,
  ad_group_criterion.quality_info.quality_score,
  ad_group_criterion.quality_info.creative_quality_score,
  ad_group_criterion.quality_info.post_click_quality_score,
  ad_group_criterion.quality_info.search_predicted_ctr,
  ad_group.name,
  campaign.name,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.conversions,
  metrics.ctr,
  metrics.average_cpc
FROM keyword_view
WHERE ad_group_criterion.status = 'ENABLED'
  AND campaign.status != 'REMOVED'
ORDER BY metrics.cost_micros DESC
LIMIT 50
```

## Search Terms

```sql
SELECT
  search_term_view.search_term,
  search_term_view.status,
  campaign.name,
  ad_group.name,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.conversions,
  metrics.ctr,
  metrics.average_cpc
FROM search_term_view
WHERE segments.date BETWEEN '{since}' AND '{until}'
  AND metrics.impressions > 0
ORDER BY metrics.cost_micros DESC
LIMIT 100
```

## Anuncios RSA

```sql
SELECT
  ad_group_ad.ad.id,
  ad_group_ad.ad.name,
  ad_group_ad.status,
  ad_group_ad.ad.type,
  ad_group_ad.ad.responsive_search_ad.headlines,
  ad_group_ad.ad.responsive_search_ad.descriptions,
  ad_group_ad.ad.final_urls,
  ad_group.name,
  campaign.name,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.conversions
FROM ad_group_ad
WHERE ad_group_ad.status != 'REMOVED'
  AND ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'
ORDER BY metrics.cost_micros DESC
```

## Evolucao Diaria

```sql
SELECT
  segments.date,
  campaign.name,
  metrics.cost_micros,
  metrics.impressions,
  metrics.clicks,
  metrics.conversions
FROM campaign
WHERE segments.date BETWEEN '{since}' AND '{until}'
  AND campaign.status != 'REMOVED'
  AND metrics.cost_micros > 0
ORDER BY segments.date
```

## Breakdown por Dispositivo

```sql
SELECT
  segments.device,
  metrics.cost_micros,
  metrics.impressions,
  metrics.clicks,
  metrics.conversions,
  metrics.ctr,
  metrics.average_cpc
FROM campaign
WHERE segments.date BETWEEN '{since}' AND '{until}'
  AND campaign.status != 'REMOVED'
  AND metrics.cost_micros > 0
```

## Breakdown por Hora

```sql
SELECT
  segments.hour,
  metrics.cost_micros,
  metrics.impressions,
  metrics.clicks,
  metrics.conversions,
  metrics.ctr
FROM campaign
WHERE segments.date BETWEEN '{since}' AND '{until}'
  AND campaign.status != 'REMOVED'
  AND metrics.impressions > 0
ORDER BY segments.hour
```

## Negativas (Campaign Level)

```sql
SELECT
  campaign_criterion.keyword.text,
  campaign_criterion.keyword.match_type,
  campaign_criterion.negative,
  campaign.name
FROM campaign_criterion
WHERE campaign_criterion.negative = TRUE
  AND campaign_criterion.type = 'KEYWORD'
```

## Negativas (Ad Group Level)

```sql
SELECT
  ad_group_criterion.keyword.text,
  ad_group_criterion.keyword.match_type,
  ad_group_criterion.negative,
  ad_group.name,
  campaign.name
FROM ad_group_criterion
WHERE ad_group_criterion.negative = TRUE
  AND ad_group_criterion.type = 'KEYWORD'
```

## Assets (Sitelinks, Callouts)

```sql
SELECT
  asset.id,
  asset.name,
  asset.type,
  asset.sitelink_asset.description1,
  asset.sitelink_asset.description2,
  asset.sitelink_asset.link_text,
  asset.callout_asset.callout_text
FROM asset
WHERE asset.type IN ('SITELINK', 'CALLOUT', 'STRUCTURED_SNIPPET')
```

---

## Periodos pre-definidos (date_range)

| Valor | Descricao |
|-------|-----------|
| `TODAY` | Hoje |
| `YESTERDAY` | Ontem |
| `LAST_7_DAYS` | Ultimos 7 dias |
| `LAST_14_DAYS` | Ultimos 14 dias |
| `LAST_30_DAYS` | Ultimos 30 dias |
| `THIS_MONTH` | Este mes |
| `LAST_MONTH` | Mes passado |
| `THIS_QUARTER` | Este trimestre |
| `LAST_QUARTER` | Trimestre passado |

## Tipos de campanha (advertising_channel_type)

| Tipo | Descricao |
|------|-----------|
| `SEARCH` | Rede de pesquisa |
| `DISPLAY` | Rede de display |
| `SHOPPING` | Shopping |
| `VIDEO` | YouTube |
| `PERFORMANCE_MAX` | Performance Max |
| `SMART` | Smart campaigns |

## Match Types

| Tipo | GAQL | Descricao |
|------|------|-----------|
| Exact | `EXACT` | [keyword] |
| Phrase | `PHRASE` | "keyword" |
| Broad | `BROAD` | keyword |
