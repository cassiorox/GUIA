# Novidades do GUIA

## Contas na raiz do GUIA

As listagens completas da Meta e do Google agora ficam no mesmo `contas.md` dos cadastros. Cada plataforma atualiza sua própria tabela. Uma conta do Google ainda não habilitada ou desativada aparece pelo ID e a consulta continua com as demais. O arquivo fica privado em cada instalação.

## Antes de conectar uma conta

O [guia de segurança](SEGURANCA.md) traz um exercício com dados fictícios e um exemplo de aprovação de orçamento. Confira como proteger arquivos de clientes e quais permissões revisar antes de usar o [conector do Google Ads](.claude/skills/google-ads/references/mcp-server.md).

## Segurança na instalação e nas campanhas

- O [guia para a primeira aula](SEGURANCA.md) inclui um exercício com dados fictícios e explica quais integrações enviam dados a serviços externos.
- A escrita continua disponível. Os scripts de anúncios pedem o ID da conta, mostram uma prévia e usam `--aplicar CODIGO` para executar. Se você usa comandos em automações, adapte o fluxo para revisar o plano antes de gravar.
- O Google Ads confere a verba exclusiva, envia orçamento e status juntos e relê o valor antes de confirmar a mudança. Para verbas compartilhadas, revise as campanhas afetadas no painel.
- O atualizador confere a versão revisada, preserva as revisões anteriores e pede confirmação. Quem instalou a versão inicial deve conferir [as instruções de transição](SEGURANCA.md#6-atualize-com-revisão).

## 28 de dezembro de 2026 — Lançamento do GUIA

O GUIA reúne o contexto do seu negócio, as informações dos clientes e as instruções de trabalho em uma pasta que você pode abrir com a IA da sua escolha.

- **Configuração** — O `/setup` registra como você trabalha, suas preferências e suas prioridades.
- **Clientes** — O `/onboarding` organiza o briefing e prepara os estudos de persona e mercado. Para criar uma proposta em PDF, use `/proposta-comercial`.
- **Campanhas** — O `/meta-ads` e o `/google-ads` permitem consultar resultados, validar campanhas e criá-las pausadas.
- **Públicos** — O `/publicos-meta-ads` mostra uma prévia dos públicos de engajamento no Instagram e no Facebook e de visualização de vídeos antes da criação.

Veja [como começar](README.md#como-começar) com o download em ZIP ou com Git. Se a sua ferramenta não reconhecer os atalhos, o guia traz mensagens prontas para usar no chat.

Para receber as próximas versões, use `/atualizar-kit` ou siga o [passo a passo de atualização](README.md#como-atualizar-o-kit).
