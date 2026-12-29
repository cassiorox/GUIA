# Meta Ads GUIA

Skill de Meta Ads do GUIA. Gerencia campanhas no Facebook e Instagram via SDK oficial da Meta (`facebook-business`).

A skill tem oito scripts de operação.
- **read.py** - 21 operações de leitura (campanhas, ad sets, ads, criativos, audiências)
- **insights.py** - 5 operações de métricas e relatórios
- **targeting.py** - 9 operações de busca de interesses, comportamentos e geolocalização
- **create.py** - 8 operações de criação (campanhas, ad sets, ads, criativos, imagens, vídeos, audiências)
- **update.py** - 4 operações de edição
- **delete.py** - 2 operações de exclusão
- **advanced.py** - 4 operações avançadas (duplicação, swap de url_tags)
- **dataset.py** - diagnóstico e gestão de pixels

## Instalação rápida

```bash
# 1. Na raiz do GUIA
python3 .kit/guia_config.py

# 2. Instalar o SDK da Meta
python3 -m venv .claude/skills/meta-ads/.venv
source .claude/skills/meta-ads/.venv/bin/activate
python3 -m pip install facebook-business==27.0.2
python3 .claude/skills/meta-ads/scripts/setup.py --check-version

# 3. No editor, preencha META_ADS_TOKEN e META_APP_ID no .env da raiz.
# Cadastre as contas dos clientes em contas.md na mesma pasta.

# 4. Teste online opcional. Pode exibir nomes, IDs e status de até dez contas.
# Execute em uma tela privada, quando quiser consultar a Meta.
python3 .claude/skills/meta-ads/scripts/setup.py
```

Em cada novo terminal, ative o ambiente com o comando `source` acima. A opção `--check-version` compara a versão padrão do SDK com a Marketing API v27.0 da skill sem acessar a conta. O setup completo testa a conexão.

## Como obter o token

1. Acesse [Meta for Developers](https://developers.facebook.com/)
2. Crie um App do tipo "Business"
3. Adicione o produto "Marketing API"
4. No Business Manager, restrinja os ativos do usuário do sistema e selecione as [permissões necessárias](https://developers.facebook.com/documentation/ads-commerce/marketing-api/get-started/authorization). Para relatórios, use `ads_read`. Para gerenciar campanhas, use `ads_management`.

Documentacao oficial Meta Marketing API: https://developers.facebook.com/docs/marketing-api/get-started

## Uso

Use `/meta-ads` ou peça à IA que siga `.claude/skills/meta-ads/SKILL.md`. Experimente um destes pedidos.

- "lista as campanhas ativas da minha conta"
- "cria uma campanha de leads com orçamento de R$50/dia"
- "pega as métricas dos últimos 7 dias da campanha X"
- "duplica essa campanha e troca os url_tags"

## Validar campanhas e consultar resultados

Ative o ambiente e use a pasta de scripts a partir da raiz do GUIA. Substitua os IDs de exemplo pelos de uma conta autorizada.

```bash
scripts=.claude/skills/meta-ads/scripts
python3 "$scripts/create.py" campaign --account act_123 --name "Tráfego" --objective OUTCOME_TRAFFIC --daily-budget 5000 --validate-only
python3 "$scripts/read.py" campaigns --account act_123 --status ACTIVE,PAUSED
python3 "$scripts/insights.py" account --id act_123 --level campaign --date-preset last_7d --default-summary
```

A validação consulta a Meta sem criar o objeto. Sem `--validate-only`, o comando gera uma prévia antes da gravação. O mesmo argumento funciona para `adset`, `creative` e `ad` com os IDs reais dos objetos necessários. A permissão de escrita é `ads_management`. Para consultas, use `ads_read` ou `ads_management` com acesso à conta.

Para testar o código offline, execute `python3 -m unittest discover -s .claude/skills/meta-ads/tests`. Os testes simulam o transporte HTTP do SDK. A elegibilidade da conta, os ativos, as permissões e a aprovação dos anúncios dependem da Meta.

## Antes de alterar uma conta

1. Confira o cliente e informe a conta com `--account act_ID` em cada operação. O dono pode restringir a escrita a uma conta pelo campo opcional `GUIA_META_WRITE_ACCOUNT_ID` no `.env` local. Em branco, os scripts aceitam as contas autorizadas pela Meta.
2. Rode o comando sem `--aplicar`. A prévia consulta a Meta e mostra a conta, a moeda, a ação, os objetos e os parâmetros. Para editar a verba, compare os valores em unidades mínimas da moeda.
3. Depois de aprovar, repita o comando com `--aplicar CODIGO`. Se o plano mudar, refaça a prévia. O código verifica a correspondência do plano. A permissão de escrita depende das credenciais e dos acessos concedidos na plataforma.
4. Confira os resultados. Repetir o comando pode duplicar criações. Operações com vários objetos podem concluir parcialmente.

Mantenha listas de contatos fora do chat, do Git e dos argumentos do terminal. Use [entrada padrão privada](SKILL.md#edicao-updatepy). Para imagens, use endereço HTTPS público direto, sem credenciais nem redirecionamentos. O SDK usa um cabeçalho de autorização e o GUIA desativa o relatório automático de falhas do SDK.

## Uso responsável

Campanhas, conjuntos e anúncios são criados pausados. Revise o orçamento, a moeda, os destinos e as prévias antes de autorizar a ativação. Edições e exclusões afetam a conta imediatamente. Consulte as [políticas de anúncios](https://www.facebook.com/policies/ads/) e os [limites da API](https://developers.facebook.com/docs/marketing-api/overview/rate-limiting/).

A integração usa a [Marketing API v27.0](https://developers.facebook.com/docs/marketing-api/reference/v27.0/) e o [SDK Python 27.0.2](https://github.com/meta/facebook-python-business-sdk/releases/tag/27.0.2). As regras da plataforma podem mudar.
