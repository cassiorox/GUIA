# Aprendizados — Google Ads GUIA

Regras aprendidas durante o uso. O agente DEVE ler este arquivo antes de criar qualquer objeto.

---

## Criação de campanhas na v26.3 (SDK 35.2.0)

- Use os nomes do enum `EuPoliticalAdvertisingStatusEnum` para a declaração sobre propaganda política na UE.
- Campanha e orçamento exclusivo entram na mesma chamada de `GoogleAdsService.Mutate`. O orçamento usa o nome da campanha. Verifique o lote com `--validate-only` antes da criação.
- Em Search e Display, o padrão é `ManualCpc`. Maximizar conversões sem meta usa `MaximizeConversions` sem definir um CPA zero. Para CPA desejado, use `maximize_conversions.target_cpa_micros` em Search e Performance Max e `target_cpa.target_cpa_micros` em Display.
- Para Performance Max com diretrizes de marca, inclua as associações de nome da empresa e logotipo na criação. Complete os grupos de recursos antes de veicular.
- RSA exige de 3 a 15 títulos de até 30 caracteres e de 2 a 4 descrições de até 90 caracteres.

---

## Outros campos da API v26

- `customer.conversion_tracking_setting.enhanced_conversions_for_leads_enabled` **nao existe mais** na v26: a GAQL que pede esse campo da erro de campo invalido. Pra saber se as conversoes otimizadas estao ligadas, pedir `customer.conversion_tracking_setting.effective_enablement_setting` (valores `ON`/`OFF`; `enablement_setting` mostra o que foi configurado).
- Existe a categoria `MESSAGE_LEAD` pra conversao de conversa (WhatsApp, chat).
- Orcamento minimo do Demand Gen por moeda agora vem da API: `SELECT currency_constant.demand_gen_info.minimum_budget_per_day_micros FROM currency_constant WHERE currency_constant.code = 'BRL'`.

---

## Setembro/2026 — fim do developer token e acesso pelo projeto Cloud

Testado de ponta a ponta com projeto novo em 20/09/2026.

- O Google **aposentou os developer tokens em 09/09/2026**. O nivel de acesso passou a pertencer ao **projeto do Google Cloud** que gerou as credenciais OAuth. Conta MCC deixou de ser obrigatoria. O token ainda e aceito no header, porem ignorado.
- **A lib `google-ads` precisa ser 32.0.0 ou maior.** Ate a 31.4.0 ela recusava a configuracao sem o token, mesmo com a API ja aceitando sem.
- **O seletor de projeto do Cloud Console nao muda sozinho** depois de criar um projeto. Da pra ativar a API, pedir acesso e criar credenciais tudo no projeto errado, sem nenhum aviso. O sintoma aparece depois, e parece "credencial invalida".
- **App OAuth em status "Testes" emite refresh token que expira em 7 dias.** O prazo e carimbado no momento da emissao, entao publicar depois nao estende um token ja existente. Publicar o app ANTES de gerar o token. Sintoma classico: "funcionava e parou sozinho exatamente uma semana depois".
- **Sem o nivel Explorer o projeto fica em Test.** Autentica normalmente e toda chamada a conta de producao falha com `CLOUD_PROJECT_NOT_APPROVED_FOR_PRODUCTION`. Pedir Explorer na Google Ads API Overview do Cloud Console, nao na Central de API do Google Ads.
- **Projeto vinculado a conta de faturamento em Free Trial e recusado no Explorer**, mesmo com tudo certo. Ou migra o projeto pro tier pago, ou desvincula o billing dele. A Google Ads API em si nao cobra nada.
- **Erro 500 na tela de consentimento** nos minutos seguintes a publicacao do app e propagacao, nao erro de configuracao. Esperar de 10 a 15 minutos.
