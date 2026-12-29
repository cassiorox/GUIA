# Como conectar o Google Ads à sua IA pelo MCP

## 1. Confira as permissões antes de conectar

O MCP é uma forma de a sua ferramenta de IA usar serviços externos. Este guia mostra a configuração opcional do servidor do Google Ads com o Claude Code. Você pode usar os scripts da skill `/google-ads` sem instalar o MCP.

**O conector pode alterar dados.** Conforme a versão, as ferramentas habilitadas e as permissões da sua conta, ele pode criar recursos, enviar vídeos, gerenciar rótulos e alterar palavras-chave negativas e listas compartilhadas. Essas ações usam a confirmação do próprio conector. Alterar o orçamento ou o status de uma campanha pelo GUIA continua sendo uma tarefa da skill `/google-ads`. [Confira as operações disponíveis na documentação do Google](https://developers.google.com/google-ads/api/docs/developer-toolkit/mcp-server).

Se você pretende apenas consultar, confira o [acesso efetivo no Google Ads](https://developers.google.com/google-ads/api/docs/oauth/access-model), incluindo o que vem da conta administradora. Confira também as ferramentas que aparecem na IA. O inicializador do GUIA não força o modo de leitura nem repassa automaticamente a configuração `GOOGLE_ADS_MCP_TOOLS_CONFIG` do seu terminal. Se precisar de um modo estritamente de consulta, use um usuário com esse nível de acesso e siga a configuração de leitura do servidor oficial.

**O que pode sair do seu computador?** Nesta configuração, o processo local recebe pedidos do Claude Code por `stdio` e acessa a API do Google pela internet. Os resultados que entram na conversa podem ser processados pelo provedor de IA. O mesmo vale para um arquivo CSV anexado ao chat. [Confira como o Claude Code trata os dados](https://code.claude.com/docs/en/data-usage).

## 2. Peça uma conferência antes de instalar

```text
Quero avaliar o conector do Google Ads. Confira a versão e a origem do pacote,
os acessos que ele precisa, as ferramentas que podem alterar dados e a pasta
de instalação. Mostre o plano antes de instalar ou conectar. Não mostre
credenciais nem consulte contas nesta etapa.
```

## 3. Pré-requisitos

| Item | Como conferir | Como resolver |
|---|---|---|
| Python 3.12 ou maior | `python3 --version` | Instalar pelo site oficial ou `brew install python` |
| pipx | `pipx --version` | macOS: `brew install pipx && pipx ensurepath`. Linux: `sudo apt install pipx && pipx ensurepath`. Windows: `pip install pipx && pipx ensurepath` |
| Claude Code | `claude --version` | claude.com/code |
| Acesso de saída HTTPS | | Liberar `googleads.googleapis.com` e PyPI na rede |

Depois de rodar `pipx ensurepath`, **feche e abra o terminal**. O `PATH` novo não vale na sessão que já
estava aberta.

---

## 4. As credenciais

> **Mudou em setembro de 2026.** O Google aposentou os developer tokens em 09/09/2026. Quem manda agora no
> nível de acesso é o **projeto do Google Cloud** que gerou as credenciais OAuth, não mais o token. Você
> também **não precisa mais de conta MCC** para usar a API. Quem já tinha integração rodando não precisa
> mexer em nada: o token continua sendo aceito no header, só que ignorado.
> Fonte: https://developers.google.com/google-ads/api/docs/api-policy/developer-token

São três valores, mais um opcional:

1. **Client ID** (OAuth2, tipo Desktop) — Google Cloud Console, projeto com a Google Ads API ativada.
2. **Client secret** — mesma tela do Client ID.
3. **Refresh token** — gerado pelo fluxo OAuth uma única vez.
4. **Login customer ID** (opcional) — só preencha se for consultar contas através de um MCC.
   **Só dígitos, sem hífen** (`1234567890`, não `123-456-7890`).

O ID da conta que você vai consultar (customer ID) também é sempre sem hífen.

**Se você já rodou `/google-ads setup`, esses três valores já estão no `.env` da raiz do GUIA.** Pule para a
seção 5.

### Do zero: a sequência completa, em nove passos

Testado de ponta a ponta em 20/09/2026, com projeto novo. Três destes passos não aparecem na documentação
oficial nem nos tutoriais, e são justamente os que quebram tudo: o **2**, o **5** e o **7**.

1. **Criar o projeto** no [Google Cloud Console](https://console.cloud.google.com/).
2. **Entrar no projeto criado.** O seletor de projeto no topo da tela **não muda sozinho** depois de criar.
   Se você seguir direto, vai ativar a API, pedir acesso e criar credenciais tudo no projeto anterior, sem
   nenhum aviso. Confirme o nome no seletor antes de continuar.
3. **Ativar a Google Ads API** no projeto.
4. **Configurar a tela de consentimento** (tipo Externo, nome do app, e-mail de contato).
5. **Publicar o app.** Em *Google Auth Platform > Público-alvo*, botão **Publicar app**. Enquanto o status
   for "Testes", o refresh token **expira em 7 dias** e a integração morre sozinha na semana seguinte.
   Publicar exige uma página inicial e links de termos de uso e privacidade de um domínio seu.
6. **Criar as credenciais OAuth** do tipo **App para computador**. Guarde Client ID e Client secret.
7. **Pedir Explorer** na
   [Google Ads API Overview](https://console.cloud.google.com/google/ads-apis/overview), com o projeto
   certo selecionado. Sem isso o projeto fica em **Test**: a autenticação funciona, e **toda chamada a
   conta de produção falha**.
8. **Gerar o refresh token** pelo fluxo OAuth:
   `python3 .claude/skills/google-ads/scripts/setup.py oauth`
9. **Testar** uma leitura real:
   `python3 .claude/skills/google-ads/scripts/setup.py test`

A ordem importa: **publique o app (5) antes de gerar o token (8)**. O prazo de 7 dias é carimbado no
momento em que o token é emitido, e publicar depois não estende um token que já existe. Se você gerou
antes, gere de novo.

> **Erro 500 na tela de consentimento?** Acontece nos minutos seguintes à publicação do app: o backend do
> consentimento ainda está alcançando a mudança de status. Não é erro de configuração. Espere de 10 a 15
> minutos e repita. Se insistir, confirme em *Público-alvo* se o status ficou mesmo "Em produção".

### Por que esses três passos enganam

O erro acontece num passo e só aparece muito depois, num lugar que não aponta para a causa:

| Passo pulado | Quando você descobre | O que parece ser |
|---|---|---|
| 2, projeto errado | ao pedir acesso ou gerar token | credencial inválida |
| 5, app não publicado | 7 dias depois, do nada | "quebrou sozinho" |
| 7, sem Explorer | na primeira chamada real | problema de permissão na conta |

### O nível de acesso do projeto

Antes de a primeira chamada funcionar numa conta de produção, o projeto Cloud precisa estar em **Explorer**
ou acima. Confira e peça o upgrade na página nova:
[Google Ads API Overview](https://console.cloud.google.com/google/ads-apis/overview). O pedido de Explorer
é revisado automaticamente, em minutos, na maioria dos casos.

Projeto em **Test** chamando conta de produção devolve `CLOUD_PROJECT_NOT_APPROVED_FOR_PRODUCTION` na v25
(`ACTION_NOT_PERMITTED` em versões anteriores).

**Projeto em Free Trial do Cloud, ou com billing suspenso, é rejeitado** no Explorer e no Basic, mesmo com
tudo o resto correto. Ou você migra o projeto para o tier pago, ou remove o billing dele. A Google Ads API
em si não cobra nada.

---

## 5. Instalação do servidor

Escolha uma versão publicada no [projeto oficial](https://github.com/googleads/google-ads-mcp). Confira a procedência e os requisitos. Para instalar com `pipx`, substitua `X.Y.Z` pela versão escolhida. Anote essa versão para poder repetir a instalação.

```bash
pipx install "google-ads-mcp==X.Y.Z"
```

### Conferir a instalação

```bash
google-ads-mcp --help
```

Se der "command not found", o `pipx` instalou certo mas o `PATH` não recarregou. Teste com o caminho
absoluto:

```bash
~/.local/bin/google-ads-mcp --help
```

Se esse funcionar, é só reabrir o terminal (ou `source ~/.zshrc`).

---

## 6. Autenticação do servidor local

No fluxo deste guia, o servidor usa as credenciais padrão do Google, conhecidas como Application Default Credentials (ADC). O inicializador local prepara o arquivo temporário antes de abrir o servidor. Não cole credenciais no chat nem as inclua nos argumentos de um comando.

### Usar as credenciais da skill pelo inicializador local

O script abaixo confere a presença dos campos necessários. Ele não exibe os valores nem gera uma cópia permanente.

```bash
python3 -I .claude/skills/google-ads/mcp/criar-adc.py
```

O `servidor.sh` chama esse mesmo programa em modo servidor. Para cada sessão, ele cria um diretório temporário privado e fornece ao MCP o caminho de um arquivo `adc.json` pelo `GOOGLE_APPLICATION_CREDENTIALS`. No macOS e Linux, o arquivo é criado com permissão `600`. Ele contém credenciais em texto e é removido quando o processo termina normalmente. Uma interrupção forçada ou queda de energia pode deixar uma cópia. O servidor autorizado pode ler as credenciais.

Preencha `GOOGLE_CLOUD_PROJECT` no editor se o servidor exigir o ID do projeto. Para acessar uma conta por uma administradora, confira também `GOOGLE_ADS_LOGIN_CUSTOMER_ID`. O [guia oficial do Google](https://developers.google.com/google-ads/api/docs/developer-toolkit/mcp-server) detalha os requisitos.

Se já existia um `mcp/adc.json` de uma instalação anterior, o inicializador não o sobrescreve nem apaga. Confira se outra configuração depende dele e retire a cópia antiga pelo gerenciador de arquivos quando ela não for mais necessária. Se foi compartilhada, revogue o acesso e gere novas credenciais.

## 7. Registrar no Claude Code

Registre apenas o caminho do inicializador. Deixe os segredos fora do chat e do arquivo de configuração do assistente. Os controles de escrita dos scripts do GUIA não se aplicam ao MCP ou a outros conectores.

```bash
chmod +x .claude/skills/google-ads/mcp/servidor.sh
claude mcp add google-ads-local --scope local -- /caminho/absoluto/.claude/skills/google-ads/mcp/servidor.sh
```

Use caminho absoluto. O Claude Code pode subir o servidor a partir de outro diretório de trabalho.

### Qual escopo escolher

| Escopo | Onde grava | Quando usar |
|---|---|---|
| `local` | `~/.claude.json`, atrelado a este projeto | Padrão. Vale só pra você, neste projeto. É o certo quando envolve credencial |
| `project` | `.mcp.json`, versionado com o repo | Só quando o servidor não precisa de segredo e todo mundo do time deve ter |
| `user` | Sua configuração global | Quando você quer o servidor em todos os projetos da máquina |

### Conferir

```bash
claude mcp list
```

Você deve ver:

```
google-ads-local: /caminho/.../servidor.sh - ✔ Connected
```

Se estiver como `Failed to connect`, rode o `servidor.sh` direto no terminal: o erro real aparece na tela,
coisa que o Claude Code esconde.

Depois de registrar, **reinicie o Claude Code**. Servidor MCP só carrega na inicialização.

---

## 8. Verifique as ferramentas disponíveis

No Claude Code, abra `/mcp` e confira a lista completa antes da primeira consulta. Os três exemplos abaixo são de leitura. Outros itens podem alterar dados. Os nomes e prefixos dependem da versão e da configuração.

### `customers_list_accessible_customers`
Sem argumentos. Devolve os IDs de todas as contas que suas credenciais alcançam. É a primeira a chamar
quando você não sabe o ID.

### `metadata_get_resource_metadata`
Argumento: `resource_name` (por exemplo `campaign`, `ad_group`, `keyword_view`).
Devolve quais campos, métricas e segmentos existem naquele recurso. Serve pro Claude não chutar nome de
campo.

### `search_search`
É a ferramenta principal. Argumentos:

- `customer_id` (obrigatório): 10 dígitos, sem hífen
- `resource` (obrigatório): o recurso, por exemplo `campaign`
- `fields` (obrigatório): lista de campos, por exemplo `["campaign.name", "metrics.cost_micros"]`
- `conditions`: lista de filtros combinados com AND, por exemplo `["segments.date DURING LAST_7_DAYS"]`
- `orderings`: ordenação
- `limit`: máximo de linhas

Confira os parâmetros exibidos pelo seu cliente MCP. Se um valor vier em micros, divida por 1.000.000 e confira a moeda da conta antes de apresentar os resultados.

---

## 9. Primeiros prompts de uso

Depois de conectado, você fala normal. Exemplos que funcionam bem (troque os IDs pelos seus):

```
Confira quais ferramentas de consulta estão disponíveis no MCP. Não acesse contas ainda.
```

```
Na conta 1234567890, me traga as campanhas ativas dos últimos 7 dias com
custo, cliques e conversões. Converta os valores de micros pra reais e
ordene por gasto.
```

```
Na conta 1234567890, quais termos de busca gastaram mais de R$ 50 nos
últimos 30 dias sem gerar conversão? Sugira negativas.
```

```
Compare o CPA das campanhas de Search da conta 1234567890 entre os últimos
7 dias e os 7 anteriores, e me diga onde piorou.
```

Duas manias que valem a pena:

- **Sempre diga o ID da conta.** Com várias contas acessíveis, sem o ID o Claude vai listar tudo e gastar
  contexto à toa.
- **Peça o recorte de data explícito.** Sem `WHERE segments.date`, a API devolve o período padrão e você
  compara coisas diferentes sem perceber.

---

## 10. Quando usar o MCP e quando usar a skill

| Situação | Use |
|---|---|
| Pergunta solta sobre desempenho | MCP |
| Explorar uma conta que você não conhece | MCP |
| Descobrir que campos existem num recurso | MCP |
| Criar campanha, ad group, RSA | Skill `google-ads` |
| Pausar, alterar orçamento, mexer em lance | Skill `google-ads` |
| Relatório recorrente com formato fixo | Skill própria |
| Auditoria completa de conta | Skill própria |

Para acompanhar o processo de prévia e aplicação do GUIA, use os scripts da skill. Um conector segue suas próprias regras e pode ter permissões diferentes.

---

## 11. Troubleshooting

| Sintoma | Causa | Solução |
|---|---|---|
| `ModuleNotFoundError` | Dependência ausente ou incompatível | Confira os requisitos da versão instalada antes de reinstalar. |
| `DefaultCredentialsError` | Falta o ADC | Confira os campos com `criar-adc.py` e inicie pelo `servidor.sh` |
| `command not found: google-ads-mcp` | `PATH` sem `~/.local/bin` | `pipx ensurepath` e reabra o terminal |
| `spawn ... ENOENT` | Caminho relativo na configuração | Registre com caminho absoluto |
| Ferramentas não aparecem | Claude Code não foi reiniciado | Feche e abra o Claude Code, depois `/mcp` |
| `PERMISSION_DENIED` ou `USER_PERMISSION_DENIED` | A conta do OAuth não tem acesso ao customer ID, ou falta o login customer ID do MCC | Confira o `GOOGLE_ADS_LOGIN_CUSTOMER_ID` e o acesso da conta no MCC |
| `CLOUD_PROJECT_NOT_APPROVED_FOR_PRODUCTION` (v25) ou `ACTION_NOT_PERMITTED` | O projeto Cloud está em Test e só alcança contas de teste | Peça Explorer na [Google Ads API Overview](https://console.cloud.google.com/google/ads-apis/overview), não na Central de API |
| Pedido de Explorer recusado | Projeto vinculado a billing em Free Trial ou suspenso | Migre pro tier pago ou remova o billing do projeto |
| `DEVELOPER_TOKEN_NOT_APPROVED` | Erro do fluxo antigo, praticamente extinto desde 09/09/2026 | Trate como nível de acesso do projeto Cloud |
| Servidor "Connected" mas toda query falha | Refresh token revogado | Gere outro com `/google-ads setup` e reinicie o servidor |
| `Acesso bloqueado: o app não concluiu o processo de verificação` / `Erro 403: access_denied` | App externo em status "Testes" e seu e-mail não está na lista de testadores | Adicione-se em *Público-alvo > Usuários de teste*, ou melhor: publique o app |
| `Erro 500` na tela de consentimento do Google | Propagação: o app foi publicado há poucos minutos | Espere de 10 a 15 minutos e repita |
| Funcionava e parou exatamente 7 dias depois | O token foi emitido com o app em status "Testes" | Publique o app e **gere o refresh token de novo** |
| `The customer account can't be accessed because it is not yet enabled or has been deactivated` | A conta do Google Ads em si está desativada | Não é problema de API. Confira a conta no painel do Google Ads |

Pra depurar de verdade, rode o launcher direto no terminal. O servidor manda log pro `stderr` (o `stdout` é
reservado pro protocolo), então o erro aparece na tela.

---

## 12. Manutenção

Para atualizar, confira as mudanças de permissões da versão desejada, registre a versão anterior e repita a instalação da seção 5 com a versão escolhida. Reinicie o Claude Code e confira em `/mcp` quais ferramentas ficaram disponíveis antes de autorizar novas ações.

Remover:

```bash
claude mcp remove google-ads-local
pipx uninstall google-ads-mcp
```

---

## 13. Compare as formas de acesso

| Caminho | Onde conferir os dados e as permissões |
|---|---|
| Scripts do GUIA ou MCP local | Confira o projeto Google Cloud, o usuário autorizado e as contas acessíveis. Resultados exibidos no chat podem chegar ao provedor da IA. |
| Conector hospedado por outra empresa | Verifique também as permissões, o armazenamento e a política de privacidade do serviço intermediário. |
| CSV anexado ao chat | Confira o conteúdo antes de enviar. Retire dados pessoais, identificadores desnecessários e colunas ocultas. Prefira um resumo por campanha. |

Para a Meta, revise separadamente as permissões do conector que estiver usando. A skill [`/meta-ads`](../../meta-ads/README.md) tem seu próprio fluxo de prévia e aplicação.
