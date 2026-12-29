---
name: publicos-meta-ads
description: Cria públicos personalizados no Meta Ads por engajamento do Instagram, interação com Página do Facebook ou visualização de vídeos (video view, ThruPlay, Reels ou anúncios de campanha). Para campanhas, lookalikes, pixel e listas de clientes use /meta-ads.
---

# Públicos Meta Ads

Execute na raiz do GUIA com Python 3.9 ou superior. O script usa a biblioteca padrão.

A simulação consulta a Meta e não altera públicos. O dono pode restringir a escrita a uma conta em `GUIA_META_WRITE_ACCOUNT_ID` no `.env` local. Nunca altere essa restrição pelo agente. O código da prévia vincula o plano, mas não comprova que uma pessoa o autorizou.

1. Resolva o cliente e a conta em `contas.md`. Confirme IDs ausentes ou ambíguos. Para um pedido com várias contas ou fontes, faça uma prévia por combinação. Use o ID ou o @ cadastrado, quando disponível.
2. Use o token de anúncios `META_ADS_TOKEN` no `.env` da raiz. O script aceita `META_TOKEN` como alternativa e `META_INSIGHTS_TOKEN` opcional para mídia e métricas do Instagram. Se faltar acesso, oriente o dono a preencher no editor ou usar `/meta-ads setup`. Nunca peça tokens no chat, abra o arquivo ou passe segredos na linha de comando.
3. Rode a simulação padrão. Ela consulta a API, mas não grava. Se houver mais de uma opção, mostre as opções e peça a escolha. Se a listagem falhar, corrija o acesso antes de continuar.
4. Apresente conta, fonte, filtros, vídeos elegíveis, janelas, nomes que serão pulados e novos públicos. Se houver anúncios sem vídeo identificável, destaque a cobertura parcial. Confirme o plano com o usuário antes de gravar.
5. Repita o comando com `--aplicar CODIGO` usando o código da prévia aprovada. Remova `--dry-run` se presente. O script recalcula o plano. Se mudar, apresente a nova prévia. Nunca reconstrua o código manualmente.
6. Informe quantos foram criados, os IDs, os nomes pulados e qualquer falha. A população é assíncrona. Se a execução parar, confira no Gerenciador quais IDs já foram criados antes de simular a retomada. Não exclua nem altere públicos existentes.

## Instagram e Facebook

Substitua os valores fictícios pelos dados confirmados. Use `--ig` com ID ou @, e `--pagina` com ID ou nome. Sem seletor, a descoberta automática exige uma única opção.

```bash
python3 .claude/skills/publicos-meta-ads/scripts/publicos.py ig --conta act_123 --ig @exemplo
python3 .claude/skills/publicos-meta-ads/scripts/publicos.py fb --conta act_123 --pagina 456 --janelas 90,30,7
python3 .claude/skills/publicos-meta-ads/scripts/publicos.py ig --conta act_123 --evento mensagens --janelas 30
```

| Fonte | Evento padrão | Janelas padrão em dias |
|---|---|---|
| Instagram profissional | `IG TODOS` inclui visitas e engajamento | 365, 180, 90, 60, 30, 14, 7, 3 |
| Página do Facebook | `FB TODOS` inclui visitas e engajamento | 365, 180, 120, 90, 60, 30, 14, 7, 3 |

Cada janela gera um público, como `IG TODOS 30D`. Use `--evento todos`, `interacoes`, `visitas`, `mensagens` ou `salvos`. Facebook aceita também `cta` e `curtidas` da Página. Curtidas não aceitam janela. Os demais eventos permitem 1 a 730 dias. Se o nome já existir, a skill pula sem presumir equivalência. Confira a fonte e a regra de nomes repetidos, especialmente quando uma campanha ganhou novos vídeos. Use `--sufixo` para distinguir fontes diferentes na mesma conta.

## Visualizações de vídeo

Escolha uma fonte por execução. O script reúne IDs únicos e gera um público por nível e janela, separado por ano quando a origem é o Instagram orgânico.

```bash
python3 .claude/skills/publicos-meta-ads/scripts/publicos.py video --conta act_123 --campanha 789 --retencoes 3s,15s,75 --janelas 90,30
python3 .claude/skills/publicos-meta-ads/scripts/publicos.py video --conta act_123 --organico --ig @exemplo --anos 2025,2026 --min-views 50000 --retencoes 75,95
python3 .claude/skills/publicos-meta-ads/scripts/publicos.py video --conta act_123 --videos 111,222 --retencoes 25,50 --janelas 30
```

- `--campanha` aceita ID, nome exato ou trecho único na conta. A busca usa IDs disponíveis nos criativos, inclusive carrosséis e grupos de ativos. Posts sem ID de vídeo identificável podem ficar de fora.
- `--organico` seleciona vídeos e Reels do perfil empresarial pelo ano da data devolvida pela API. Vídeos dentro de álbuns não entram nessa seleção. Sem filtros adicionais usa o ano corrente e não exige mínimo de visualizações. `--min-views` aplica um corte de visualizações acumuladas ao vídeo, independente da janela do público. Métricas indisponíveis interrompem a seleção filtrada.
- `--videos` recebe IDs de vídeo do Facebook ou Instagram, sem links. Confira origem e permissões. A Meta valida a elegibilidade na criação.
- `--retencoes` aceita 3s, 10s, 15s (ThruPlay), 25, 50, 75 e 95%. Sem seleção, a prévia propõe 75% e 365 dias. Para vídeos o script adota janelas de 1 a 365 dias e confere a janela devolvida pela API após criar. Se não conseguir confirmá-la, interrompe o lote para verificação.

## Acessos e referência

A conta precisa aceitar os termos de Públicos Personalizados. Para criar, confira `ads_management`, acesso aos ativos e permissão de anunciante na Página dos vídeos. A leitura de mídia e métricas requer acesso ao Instagram e aos insights. A Meta restringe a origem de vídeo de contas Creator e pode limitar eventos de mensagem em algumas regiões.

Na Marketing API v27.0, o POST em `act_ID/customaudiences` usa regras de inclusão com retenção em segundos para perfis e Páginas. Para vídeo usa `subtype=ENGAGEMENT` e uma lista de pares de vídeo e evento. Consulte [engajamento](https://developers.facebook.com/documentation/ads-commerce/marketing-api/audiences/guides/engagement-custom-audiences), [remarketing em vídeo](https://developers.facebook.com/documentation/ads-commerce/marketing-api/guides/videoads#remarketing) e [insights](https://developers.facebook.com/docs/insights/references/).
