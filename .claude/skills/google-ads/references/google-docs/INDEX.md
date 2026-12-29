# Arquivo histórico da documentação da Google Ads API v24

A skill usa **v26.3** com o SDK Python **35.2.0**. Para criar ou consultar campanhas, comece pela [referência atual da skill](../api-reference.md). Os materiais abaixo foram baixados durante a v24 e podem conter campos, versões, exemplos e cronogramas desatualizados.

A documentação do [Google for Developers](https://developers.google.com/google-ads/api) está em formato Markdown para consulta offline. Salvo indicação em contrário, o texto usa [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) e os exemplos de código usam [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). Os links originais acompanham cada documento.

## Conceitos e estrutura

| Arquivo | Conteudo |
|---|---|
| [start-introduction.md](start-introduction.md) | Introducao / get started com a API |
| [concepts-overview.md](concepts-overview.md) | Visao geral dos conceitos da API |
| [best-practices-overview.md](best-practices-overview.md) | Boas praticas, rate limits, performance |
| [sunset-dates.md](sunset-dates.md) | Cronograma de deprecacao e sunset das versoes |
| [release-notes.md](release-notes.md) | Release notes completas (historico de versoes) |

## Campanhas e estrutura de conta

| Arquivo | Conteudo |
|---|---|
| [campaigns-create.md](campaigns-create.md) | Criar campanhas (guia completo e detalhado, ~53 KB) |
| [campaign-budgets.md](campaign-budgets.md) | Orcamentos de campanha |
| [ad-groups-create.md](ad-groups-create.md) | Criar grupos de anuncios |
| [responsive-search-ads.md](responsive-search-ads.md) | Anuncios responsivos de pesquisa (RSA) |
| [bidding-strategy-types.md](bidding-strategy-types.md) | Tipos de estrategia de lance |
| [assets-overview.md](assets-overview.md) | Assets/extensoes (sitelinks, callouts, snippets) |
| [conversions-overview.md](conversions-overview.md) | Acompanhamento de conversoes |
| [performance-max-overview.md](performance-max-overview.md) | Campanhas Performance Max |

## Keyword planning

| Arquivo | Conteudo |
|---|---|
| [keyword-planning-overview.md](keyword-planning-overview.md) | Visao geral do planejamento de keywords |
| [keyword-ideas.md](keyword-ideas.md) | Gerar ideias de keywords (volume, CPC, concorrencia) |

## GAQL (Google Ads Query Language)

| Arquivo | Conteudo |
|---|---|
| [gaql-overview.md](gaql-overview.md) | Visao geral da GAQL |
| [gaql-grammar.md](gaql-grammar.md) | Gramatica formal da GAQL |
| [gaql-structure.md](gaql-structure.md) | Estrutura das queries (SELECT/FROM/WHERE/ORDER/LIMIT) |
| [gaql-cookbook.md](gaql-cookbook.md) | Exemplos prontos de queries |
| [date-ranges.md](date-ranges.md) | Periodos pre-definidos e segmentacao por data |

## Fallbacks de URL no download (5 paginas)

Algumas URLs originais davam 404; foram substituidas pela canonica oficial (anotado no cabecalho de cada arquivo):
1. campaign-budgets → `/campaigns/budgets/overview`
2. ad-groups → `/campaigns/create-ad-groups`
3. RSA → `/responsive-search-ads/overview`
4. bidding → `/campaigns/bidding/strategy-types`
5. date-ranges → `/query/date-ranges`

## Versão do arquivo

Cópia de 21/06/2026, com exemplos e notas até a v24.1. Confira o [cronograma atual](https://developers.google.com/google-ads/api/docs/sunset-dates) e as [notas de versão](https://developers.google.com/google-ads/api/docs/release-notes) antes de migrar.
