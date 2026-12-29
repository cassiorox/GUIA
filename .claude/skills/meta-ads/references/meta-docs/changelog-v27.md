<!-- Fonte: https://developers.facebook.com/documentation/ads-commerce/marketing-api/marketing-api-changelog/version27.0 e https://developers.facebook.com/documentation/development/graph-api/changelog/version27.0 | Scrape: 2026-12-08 -->

# Changelog v27.0 — Graph API e Marketing API

**Lancamento:** 4 de novembro de 2026 | **Disponivel ate:** a confirmar
SDK testado em 24/12/2026: `facebook-business==27.0.2`. Histórico: `facebook-business` 27.0.0 (19/11/2026) e 27.0.1 (21/11/2026), pinado na v27.0.

## Marketing API

### Lookalike — `country` e `location_spec` nao sao mais aceitos
_Aplica a v27.0+. Todas as versoes ~90 dias apos o lancamento (data a confirmar)._

Na criacao de Lookalike, `lookalike_spec.country` e `lookalike_spec.location_spec` sao rejeitados de imediato na v27.0+. O lookalike entrega nos locais escolhidos no publico do conjunto de anuncios. So afeta criacao: lookalikes existentes seguem entregando e o `GET` ainda devolve `country` dos antigos.

Spec minimo: `{"ratio": 0.01}`. Tambem valem `type` (`similarity`/`reach`), `starting_ratio` e `allow_international_seeds`.

Endpoint: `POST /act_{ad-account-id}/customaudiences`

### Conjuntos — "Alcancar mais pessoas em outros dispositivos moveis" ligado por padrao
_Aplica a v27.0+. Todas as versoes ~90 dias apos o lancamento (data a confirmar)._

Conjunto elegivel criado sem `targeting.targeting_automation.individual_setting.device` passa a gravar `device = 1`. Elegivel = campanha de Vendas que nao usa o destino App e cujo targeting inclui `user_device` ou `user_os`. Indisponivel em Categoria Especial de Anuncio. Pra manter so os aparelhos/sistemas escolhidos: `device = 0`. Conjuntos existentes nao mudam.

Endpoints: `POST /act_{id}/adsets`, `POST /{adset-id}`, `GET /{adset-id}`, `GET .../delivery_estimate`

### Criativo — produtos do catalogo por padrao em match de alta confianca
_Aplica a v27.0+._

Criativo sem `product_extensions` explicito pode ter a extensao ligada pela Meta quando houver alta confianca de que um conjunto de produtos do catalogo bate com o anuncio (ex.: conjunto de colecao que bate com URL de colecao). A configuracao fica no criativo. Opt-out:

```json
"degrees_of_freedom_spec": {"creative_features_spec": {"product_extensions": {"enroll_status": "OPT_OUT", "action_metadata": {"type": "MANUAL"}}}}
```

Previa do conjunto que a Meta usaria: `GET /{ad-account-id}/product_extensions/catalog_suggestions_preview`.

### Lead Ads — verificacao de telefone por OTP
_Aplica a v27.0+._

Novo campo `phone_otp_verification_type` (`NOT_ENABLED`, `OTP_REQUIRED`, `OTP_OPTIONAL`) em `GET /{lead-gen-form-id}` e `POST /{page-id}/leadgen_forms`. `OTP_OPTIONAL` so pra contas elegiveis e exige `ad_account_id`. O legado `is_phone_sms_verify_enabled` segue funcionando quando o enum nao e enviado. Formulários antigos sem política explícita podem devolver `null`.

### `meta_moment_maker_spec` descontinuado
_Aplica a v27.0+. Todas as versoes quando a v26.0 expirar._

Para inventario Burst, usar `product_type` (`ADS_BURST` / `ADS_SUPER_BURST`) em `POST /{ad-account-id}/reachfrequencypredictions`. Na v27.0+ enviar o campo em conjunto retorna erro de versao.

### Catalog Batch API descontinuada
_Aplica a v27.0+._ `POST /{catalog-id}/batch` → migrar para Catalog Items Batch API (`/items_batch`).

### Anuncios no Status do WhatsApp
Disponiveis via Marketing API.

## Graph API

- **`total_video_consumption_rate`** (video insights) deixou de ser retornado em **todas** as versoes desde o inicio de nov/2026. Sem substituto. Endpoint: `GET /{video-id}/video_insights`.
- **`is_ai_generated`** (opcional, booleano) em `POST /{post-id}` e `POST /{page-post-id}` para adicionar ou tirar o selo de conteudo gerado por IA ao editar um post.

## Datas a observar

- **21/01/2027:** Graph API v21.0 removida.
- **Estimativa para fevereiro de 2027, sem data confirmada:** regras de lookalike e de device da v27.0 passam a valer em todas as versoes.
- **20/05/2027:** Graph API v22.0 removida.
