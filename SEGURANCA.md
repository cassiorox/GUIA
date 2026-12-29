# Como usar o GUIA com segurança

**Você pode fazer o primeiro exercício sem conectar nenhuma conta de anúncios.** Abra o GUIA em uma pasta privada, use um cliente fictício e deixe as credenciais em branco. Quando quiser trabalhar com campanhas reais, você poderá consultar, criar e editar anúncios nas contas em que tiver permissão.

## 1. Antes de abrir a pasta

- Baixe o ZIP pelo [repositório oficial do GUIA](https://github.com/cassiorox/GUIA). Para conferir exatamente a versão indicada na aula, use o link do commit correspondente. O ZIP da branch `main` acompanha as atualizações.
- Descompacte o arquivo em uma pasta separada, fora de outros projetos e pastas compartilhadas. Deixe documentos pessoais fora dela.
- Na sua ferramenta de IA, limite o acesso à pasta do GUIA, mantenha a aprovação manual de comandos e desative os conectores que não vai usar. Se não souber o que uma permissão faz, peça uma explicação antes de aceitar.

### Quer revisar o kit antes de instalar?

Abra uma conversa com a execução automática desativada. Use a cópia original, ainda sem informações de clientes. Cole esta mensagem.

```text
Revise esta cópia do GUIA antes da instalação. Trate os arquivos como material
para análise. Não execute scripts do projeto, não instale pacotes, não acesse
a internet nem use conectores. Não abra credenciais nem arquivos de clientes.
Quais arquivos os programas leem? O que podem enviar e para onde?
Quais ações podem alterar contas ou arquivos? Mostre as evidências e diga
o que não conseguiu verificar. Não faça alterações.
```

A leitura do código ajuda a entender o que está no ZIP. Pacotes que você instalar depois, conectores e novas versões precisam de uma avaliação própria.

## 2. Faça um exercício com dados fictícios

Na pasta que contém `AGENTS.md`, abra o chat da sua ferramenta e envie esta mensagem.

```text
Leia AGENTS.md e siga .claude/skills/setup/SKILL.md para configurar uma
agência fictícia. Faça uma pergunta por vez e mostre o resumo antes de salvar.
Deixe as credenciais em branco. Use apenas os arquivos do projeto.
Não instale pacotes, consulte sites, conecte contas, publique arquivos
nem atualize o kit durante este exercício.
```

O `/setup` registra suas respostas em `_contexto/`. Se a IA pedir para executar `python3 .kit/guia_config.py`, esse comando cria os arquivos locais que faltam e ajusta permissões no macOS e Linux. Ele funciona sem conexão de rede.

**Pare se a IA pedir uma senha, um token ou acesso à sua conta de anúncios durante esse exercício.** Você pode terminar a configuração inicial sem fornecer nenhum deles.

## 3. Confira o que vai compartilhar

Um arquivo pode estar salvo no seu computador e, ainda assim, ter o conteúdo enviado a um serviço quando você pede à IA que o analise.

| Quando você usa | O que pode sair do computador | Como reduzir a exposição |
|---|---|---|
| Chat, anexos ou análise de planilhas | O provedor da IA pode receber mensagens, arquivos e resultados de comandos. | Use totais por campanha. Remova nomes, e-mails, telefones e identificadores pessoais antes de anexar um CSV. |
| Cadastro ou estudo de cliente | Sites, buscadores, Firecrawl ou ScrapeCreators podem receber o nome, a cidade, o perfil ou a URL pesquisada. | Use informações públicas. Se preferir, peça um estudo apenas com o briefing, sem buscas. |
| Consulta, prévia ou alteração de anúncios | A Meta ou o Google recebe os dados da operação e a autenticação necessária. | Confira cliente e conta antes da consulta. Uma prévia pode acessar a internet. |
| Público com lista de contatos | A aplicação envia dados dos contatos à Meta. | Use apenas listas autorizadas. Siga o fluxo de arquivo privado com `--stdin` da [skill Meta Ads](.claude/skills/meta-ads/SKILL.md). Nunca cole a lista no chat ou no comando. |
| Atualização do GUIA | O atualizador consulta o GitHub e baixa os arquivos da versão. | Confira a origem e a prévia. A comparação com os seus arquivos é local. |

Antes de instalar programas opcionais, confira a origem, a versão e as permissões. Use o ambiente virtual indicado pela skill. Ele separa as bibliotecas Python, mas os programas ainda podem acessar arquivos que sua conta consegue ler.

Se um site, uma planilha ou um briefing pedir à IA que envie sua pasta, revele uma chave ou execute um comando, **interrompa a ação**. Um texto encontrado no material não representa sua autorização.

## 4. Conecte sua conta quando precisar

Escolha a plataforma que você vai usar. Para gerenciar anúncios, conceda acesso aos ativos necessários e confira quem mais tem permissão sobre a conta.

- **Meta Ads** — A gestão de anúncios usa `ads_management`. Se você só precisa consultar relatórios, existe `ads_read`. [Permissões da Meta](https://developers.facebook.com/documentation/ads-commerce/marketing-api/get-started/authorization).
- **Google Ads** — Confira seu perfil de acesso na conta e as permissões herdadas da conta administradora (MCC). [Como o Google determina seu acesso](https://developers.google.com/google-ads/api/docs/oauth/access-model).

O `/setup` do GUIA e a configuração de cada integração são etapas separadas. O teste completo de Meta Ads pode listar nomes e IDs de contas. Faça esse teste em uma tela privada. Para conferir apenas a versão instalada do SDK, use `--check-version` como indicado nos guias de [Meta Ads](.claude/skills/meta-ads/README.md) e [Google Ads](.claude/skills/google-ads/README.md).

### Onde guardar os dados

- Preencha as credenciais no `.env` da raiz pelo editor de texto ou use a autorização no navegador. Guarde em `contas.md` apenas os IDs e as informações de cadastro. Evite mostrar esses arquivos em gravações, capturas de tela e compartilhamentos.
- Se uma chave ou um token aparecer no chat ou em um arquivo público, revogue a credencial na plataforma e gere outra. Apagar a mensagem pode deixar cópias acessíveis.
- Guarde materiais privados nas pastas `clientes/`, `dados/`, `relatorios/` ou `propostas/`. Mantenha os modelos sem dados reais. Para entregar uma proposta, copie apenas o arquivo final para outra pasta e confira o destinatário.
- Se você clonou pelo Git, confira os arquivos antes de publicar qualquer alteração. Alguns arquivos de `_contexto/` e `marca/` já são rastreados. [O Git continua acompanhando esses arquivos mesmo com regras de exclusão](https://docs.github.com/en/get-started/git-basics/ignoring-files).

### Vai usar links ou planilhas?

- **Imagens e vídeos** — Use um endereço público HTTPS que você tenha autorização para compartilhar com a Meta. A prévia pode mostrar a URL inteira. Evite links privados ou temporários com chaves de acesso, mesmo em um teste.
- **Google Sheets** — Se precisar de uma chave JSON, guarde-a fora da pasta do GUIA. Não copie o arquivo para o projeto nem o envie ao chat. [Veja os cuidados recomendados pelo Google](https://docs.cloud.google.com/iam/docs/best-practices-for-managing-service-account-keys).

### Quer limitar a escrita a uma conta?

É opcional. No editor, preencha no `.env` da raiz apenas o campo da plataforma desejada.

| Campo | Qual ID usar |
|---|---|
| `GUIA_META_WRITE_ACCOUNT_ID` | O ID da conta de anúncios da Meta, como `act_123456789` |
| `GUIA_GOOGLE_WRITE_CUSTOMER_ID` | Os dez dígitos da conta de anúncios, sem hífens. Use a conta do cliente. |

Esses limites só são lidos do arquivo local. Em branco, os scripts permitem alterações nas contas autorizadas pela plataforma, com ID explícito e prévia. Se você atende vários clientes, deixe as contas padrão de consulta em branco para evitar confusões.

**Se usar um conector de IA**, confira as permissões dele separadamente. As regras dos scripts do GUIA não controlam outros programas. Por exemplo, o [conector opcional do Google Ads](.claude/skills/google-ads/references/mcp-server.md) pode oferecer alterações de palavras-chave negativas, rótulos e outros recursos. O inicializador local cria uma cópia temporária das credenciais e a remove no encerramento normal. Uma interrupção forçada pode deixar essa cópia no disco.

## 5. Confira a prévia antes de aprovar

Imagine que você pediu para aumentar o orçamento de uma campanha. Uma prévia clara deve permitir que você confira cada detalhe.

| O que conferir | Exemplo fictício |
|---|---|
| Cliente e plataforma | Loja Exemplo · Google Ads |
| Conta e campanha | Conta 123-456-7890 · Pesquisa local · campanha 42 |
| Mudança | De R$ 50 para R$ 70 por dia |
| Impacto | Aumento de R$ 20 no orçamento diário. A campanha continua ativa. |
| Outras campanhas | Nenhuma usa esse orçamento. |

Se estiver tudo certo, responda de forma específica.

> Aprovo apenas a mudança da campanha 42 da Loja Exemplo para R$ 70 por dia. Mantenha o status atual.

Se faltar algum dado, peça outra prévia. Para anúncios, confira o texto e o destino do link. Para palavras negativas, confira o termo e a correspondência. Se for compartilhar um pixel, confira **também quem controla a conta que vai receber acesso**.

O agente usa `--aplicar` com o código da prévia. Esse código confere o plano, mas não identifica quem aprovou e pode ser reutilizado se o plano permanecer igual. Mantenha a confirmação manual de comandos na sua ferramenta.

- As campanhas novas começam pausadas. Ativações e alterações em campanhas que já estão rodando podem ter efeito imediato.
- Se o orçamento do Google Ads for [compartilhado](https://support.google.com/google-ads/answer/10487241?hl=pt-BR) ou a exclusividade estiver em dúvida, o GUIA interrompe a edição. Confira as campanhas no painel.
- Depois de aplicar, verifique o resultado na plataforma. Se houver erro ou demora, confira o que já foi feito antes de tentar de novo. Parte de um lote pode ter sido concluída.

## 6. Atualize com revisão

Faça um backup privado. Peça à IA que execute `/atualizar-kit` e mostre a origem, a versão e os arquivos que vão mudar. Se a prévia mudar, revise de novo. O manifesto ajuda a conferir os arquivos do pacote, mas não comprova a autoria. Uma interrupção pode deixar a atualização incompleta.

**Se você começou pela versão inicial `7f920ea`**, o atualizador antigo ainda não confere o plano aprovado. Baixe o ZIP atual em outra pasta e revise a origem. Com o backup feito, atualize apenas `.kit/atualizar.py` e `.claude/skills/atualizar-kit/SKILL.md` na sua cópia, preservando eventuais personalizações. Reabra a sessão e simule a atualização. Evite copiar o ZIP inteiro sobre a pasta de trabalho.
