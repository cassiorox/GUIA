# GUIA — Kit de Boas-Vindas

O **GUIA** organiza as informações do seu negócio, dos seus clientes e do seu jeito de trabalhar para que a IA use esse contexto nas tarefas do dia a dia.

**Use a ferramenta que você já tem.** Pode ser [Claude Code](https://claude.com/product/claude-code), [Codex do ChatGPT](https://openai.com/codex/), [Google Antigravity com Gemini](https://antigravity.google/), [VS Code](https://code.visualstudio.com/) com uma extensão de IA, [T3 Code](https://t3.codes/) ou outra opção da sua preferência.

Para configurar o GUIA, escolha uma IA que consiga ler e editar os arquivos da pasta. Para rodar os scripts do kit, você também vai precisar de Python e acesso ao terminal, por conta própria ou pela ferramenta.

## Antes da primeira aula

[Confira o guia de segurança](SEGURANCA.md) para revisar o kit e começar com um cliente fictício. Você pode configurar o contexto sem conectar contas. Ao trabalhar com campanhas reais, os scripts mostram uma prévia antes da escrita. Confira conta, ação e valores antes de aprovar no chat.

## Como começar

### 1. Baixe sua cópia

[Baixe o GUIA em ZIP](https://github.com/cassiorox/GUIA/archive/refs/heads/main.zip) e descompacte o arquivo em uma pasta privada fora de outros projetos e pastas compartilhadas.

Se preferir usar Git, clone o projeto e desvincule sua cópia do repositório público antes de adicionar dados do seu negócio.

```bash
git clone https://github.com/cassiorox/GUIA.git
cd GUIA
git remote remove origin
```

### 2. Abra a pasta na ferramenta escolhida

Abra a pasta que contém o arquivo [`AGENTS.md`](AGENTS.md) e inicie uma conversa com a IA. Se baixou o ZIP, essa pasta geralmente se chama `GUIA-main`. Se você usa um agente pelo terminal, inicie a sessão dentro dessa pasta.

### 3. Configure o GUIA

Cole esta mensagem no chat da ferramenta.

```text
Leia o arquivo AGENTS.md e siga as instruções de .claude/skills/setup/SKILL.md
para configurar o GUIA para o meu negócio. Faça uma pergunta por vez.
```

Se a ferramenta reconhecer as skills do projeto, basta digitar `/setup` no chat. A IA vai perguntar sobre seu negócio, seus clientes e suas preferências. Antes de salvar, ela mostra um resumo para você revisar.

### Como usar as outras skills

Uma skill é um conjunto de instruções para realizar uma tarefa. Os nomes com `/` neste guia são atalhos. Se a sua ferramenta não reconhecer um deles, peça à IA que siga o arquivo correspondente em [`.claude/skills/`](.claude/skills/).

**Exemplo de cadastro de cliente**

```text
Leia AGENTS.md e siga .claude/skills/onboarding/SKILL.md para cadastrar um novo cliente.
Tenho um briefing e quero começar por ele.
```

## Configuração local

O `/setup` cria dois arquivos na raiz do GUIA. Para criá-los manualmente, rode na raiz com Python 3.9 ou superior:

```bash
python3 .kit/guia_config.py
```

O comando preserva o que já existe. No Windows, use `py` se necessário.

- **`.env`** reúne as credenciais. Abra em um editor e preencha só os serviços que usa. Os fluxos OAuth salvam os tokens automaticamente. Nunca envie credenciais pelo chat.
- **`contas.md`** reúne os cadastros e as listagens de contas na raiz, ao lado de `AGENTS.md`. Guarde os IDs confirmados de Meta Ads, Google Ads, GA4 e GTM na seção de cada cliente.

Ao pedir uma listagem completa, o comando `read.py accounts` de cada skill atualiza a tabela da plataforma no mesmo `contas.md`. No Google Ads, a lista cobre contas com acesso direto. Anote vínculos de administradoras (MCC) na seção do cliente. A próxima listagem preserva os cadastros e a outra plataforma. Use `--sem-salvar` para apenas consultar. Na Meta, consultas com `--limit` ou `--fields` também deixam o arquivo intacto.

O Git e o atualizador ignoram os dois arquivos locais. Só os modelos `.env.example` e `contas.example.md` são distribuídos. Variáveis de ambiente já definidas no processo têm prioridade para credenciais. Os [limites opcionais de escrita](SEGURANCA.md#quer-limitar-a-escrita-a-uma-conta) só valem quando preenchidos no arquivo `.env` da raiz. Para usar o MCP do Google Ads, o inicializador gera um `adc.json` temporário e o remove no encerramento normal.

## O que vem no kit

**Skills prontas pra usar:**
- `/setup` — configura o sistema pro seu negócio (comece por aqui)
- `/onboarding` — cadastro e onboarding de cliente novo: puxa site, Instagram e Google Meu Negócio, cria a pasta, o contexto.md e gera os estudos de persona e de mercado
- `/estudo-persona` — estudo de persona profundo (medos, dores, objeções, níveis de consciência), calibrado pelas reviews e redes do cliente
- `/estudo-mercado` — estudo de mercado do segmento: concorrentes, o que eles anunciam na Biblioteca de Anúncios, demanda de busca, canais e riscos
- `/meta-ads` — gerencia campanhas Meta Ads (Facebook/Instagram) via SDK oficial
- [`/publicos-meta-ads`](.claude/skills/publicos-meta-ads/SKILL.md) — cria públicos de engajamento do Instagram e do Facebook e de visualização de vídeos, com prévia antes de criar
- `/google-ads` — gerencia campanhas Google Ads via SDK oficial
- `/proposta-comercial` — cria propostas comerciais em PDF com a identidade visual da sua marca
- `/atualizar-kit` — traz as novidades do kit sem sobrescrever o que é teu (ver abaixo)

**Skills de terceiros (créditos em `CREDITOS.md`):**
- `/eli5` — explica qualquer assunto "como se eu tivesse 5 anos", com imagens grandes e poucas palavras. Por [Thariq Shihipar (Anthropic)](https://github.com/anthropics/claude-plugins-community/tree/main/eli5)

**Instruções do workspace:**
- [`AGENTS.md`](AGENTS.md) — instruções compartilhadas do projeto. Se a IA não carregar o arquivo automaticamente, peça que ela o leia no início da conversa.
- `CLAUDE.md` — só um ponteiro (`@AGENTS.md`) mais o que for exclusivo do Claude Code. Não escreva instrução nova aqui

**Materiais de apoio:**
- [Guia do servidor MCP do Google Ads](.claude/skills/google-ads/references/mcp-server.md) — conexão opcional, com exemplos no Claude Code. Confira as permissões do conector, que pode alterar alguns recursos da conta.

**Pastas geradas pelo `/setup`:**
- `_contexto/` — contexto do seu negócio e preferências
- `marca/` — guia de identidade visual da sua marca
- `templates/ferramentas/catalogo.md` — APIs, CLIs e MCPs disponíveis pra usar em skills

**Pasta `dados/`:**
- Drop zone pra arquivos que você quer analisar (CSV, XLSX, TXT, PDF)
- Útil quando você não tem MCP de Google Drive instalado

---

## Como atualizar o kit

Se você instalou a versão inicial, veja [como fazer a primeira transição](SEGURANCA.md#6-atualize-com-revisão). Confira as [novidades](NOVIDADES.md) e use `/atualizar-kit` no chat da sua ferramenta. Se o atalho não estiver disponível, cole a mensagem abaixo.

```text
Leia AGENTS.md e siga .claude/skills/atualizar-kit/SKILL.md.
Simule a atualização do GUIA e me mostre o que vai mudar antes de aplicar.
```

### O que o atualizador faz

- Adiciona as skills e os arquivos novos.
- Atualiza os arquivos que você nunca editou e guarda uma cópia em `.kit/backup/`.
- Preserva seu contexto, sua marca, os dados dos clientes e as credenciais.
- Mostra as diferenças nos arquivos que você personalizou, como `AGENTS.md`, para você decidir o que incorporar.

O atualizador funciona também em cópias baixadas em ZIP, sem precisar de Git.
Pra blindar um arquivo específico contra atualização, coloque o caminho em `.kit/protegidos-locais.txt`.

