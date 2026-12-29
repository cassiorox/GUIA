---
name: setup
description: Configura o workspace GUIA pela primeira vez. Faz uma entrevista rapida com o usuario (agencia ou eugencia, perfil de clientes, servicos, tom de voz, foco atual) e preenche os arquivos de contexto em `_contexto/empresa.md`, `_contexto/preferencias.md` e `_contexto/estrategia.md`. Use quando o usuario rodar /setup, mencionar "configurar o sistema", "primeira vez", "preencher contexto" ou "configuracao inicial".
---

# /setup — Configuracao inicial do workspace GUIA

Esta skill e executada uma vez, na primeira entrada do usuario no framework. Faz uma entrevista conversacional curta e preenche os arquivos de contexto.

---

## Escopo inicial

Configure apenas os arquivos locais. Explique que o assistente de IA pode processar a conversa fora da máquina conforme o produto. Use dados fictícios se for uma demonstração. Não consulte sites, instale pacotes, conecte contas, chame MCPs ou publique arquivos durante a entrevista. Se o usuário só pediu uma revisão de segurança, não rode o setup.

## Passo 0 — Conferir a cópia de trabalho

Prefira uma cópia em ZIP numa pasta privada fora de outros repositórios e pastas compartilhadas. Se não houver `.git` na raiz, pule este passo. Em um clone, verifique localmente se a cópia aponta para o GUIA original, sem imprimir URLs que possam incluir credenciais. Em um terminal compatível com Bash, o teste abaixo retorna sucesso se o destino for o repositório oficial.

```bash
git remote get-url origin | grep -Eq '^(https://github[.]com/|git@github[.]com:|ssh://git@github[.]com/)cassiorox/GUIA([.]git)?/?$'
```

Se for uma cópia de aluno ligada ao original, explique o efeito e só execute `git remote remove origin` com autorização. Preserve outros destinos e a origem de uma cópia de manutenção do projeto. Avise que arquivos já rastreados de `_contexto/` e `marca/` podem entrar em commits mesmo com `.gitignore`. Não faça commit ou envio de dados pessoais.

---

## Arquivos locais

Na raiz, rode `python3 .kit/guia_config.py` (no Windows, `py .kit/guia_config.py`). Se a ferramenta não tiver terminal, mostre ao usuário como rodar o comando na pasta do GUIA e prossiga com a entrevista. O comando cria apenas os arquivos ausentes. Explique que o usuário preenche credenciais no `.env` da raiz e cadastra os clientes em `contas.md` na mesma pasta. Nunca abra o `.env` nem peça segredos pelo chat.

## Antes de comecar

1. Cumprimentar e explicar o que vai acontecer:

   > "Beleza! Vou te fazer algumas perguntas rapidas pra configurar o GUIA pro teu negocio. Leva uns 5 minutos. Depois disso, todo trabalho que voce fizer aqui ja vai chegar com contexto."

2. Antes de cada pergunta, fazer **UMA pergunta por vez**, esperar a resposta, e so depois passar pra proxima. Nao despejar lista de perguntas de uma vez.

3. Se o usuario ja tiver respondido algo nas conversas anteriores (ler `_contexto/*.md` antes de comecar), pular essa pergunta.

---

## Bloco 1 — Perfil do negocio

### Pergunta 1: Tipo de operacao

> "Voce e uma **agencia** (tem equipe — gestores, atendimento, criacao) ou uma **eugencia** (gestor de trafego solo atendendo varios clientes)?"

Aceitar variacoes ("sou solo", "trabalho sozinho", "tenho time") e mapear para `agencia` ou `eugencia`.

**Apos a resposta**, ler o template correspondente como referencia interna (sem mostrar pro usuario):
- `agencia` → `templates/perfis/agents-md-agencia.md`
- `eugencia` → `templates/perfis/agents-md-eugencia.md`

### Pergunta 2: Nome

> "Qual o nome [da agencia / que voce usa profissionalmente]?"

### Pergunta 3: Especialidade em trafego

> "Qual o foco principal do teu trabalho? (Meta Ads / Google Ads / ambos / e-commerce / lancamentos / servicos locais / B2B / outro)"

Aceitar combinacoes e descricoes livres.

---

## Bloco 2 — Clientes

### Pergunta 4: Perfil de clientes

> "Que tipo de cliente voce atende? (PMEs locais, e-commerces, infoprodutores, B2B, profissionais liberais, etc)"

### Pergunta 5: Ticket / faixa de investimento

> "Qual a faixa media de investimento mensal em midia que esses clientes rodam? (ate 5k, 5-20k, 20-50k, 50k+)"

Pergunta opcional. Se o usuario nao quiser responder, seguir.

### Pergunta 6: Numero de clientes ativos

> "Quantos clientes voce atende hoje?"

---

## Bloco 3 — Servicos e entregas

### Pergunta 7: Servicos principais

> "Quais sao os 3 servicos principais que voce entrega? (ex: gestao de campanhas Meta, gestao Google Ads, relatorios mensais, criativos, consultoria)"

### Pergunta 8: Equipe (apenas se `agencia`)

> "Quem trabalha com voce? (lista rapida de funcoes — atendimento, gestor de trafego, designer, etc)"

Pular se `eugencia`.

---

## Bloco 4 — Comunicacao

### Pergunta 9: Tom de voz

> "Como voce gosta de se comunicar com clientes e no conteudo? (formal, descontraido, direto, tecnico, didatico, etc)"

### Pergunta 10: O que evitar

> "Tem alguma palavra, estilo ou abordagem que você quer que a IA evite? Por exemplo, emojis, gerúndio, jargão ou frases muito longas."

---

## Bloco 5 — Foco atual

### Pergunta 11: Prioridade do momento

> "O que e prioridade pra voce nos proximos 30-60 dias? (ex: prospectar mais clientes, melhorar relatorios, padronizar processos, reduzir CPA medio)"

### Pergunta 12: Algum prazo ou projeto importante

> "Tem algum projeto ou prazo importante pra registrar?"

Pergunta opcional.

---

## Salvar respostas

Use os modelos abaixo para preparar o resumo. Só grave após a confirmação. Se o arquivo já tiver conteúdo, atualize apenas os campos confirmados. Preserve outras seções, ferramentas, preferências e notas personalizadas. Não substitua o arquivo inteiro ao repetir o setup.

### `_contexto/empresa.md`

Modelo para os campos da empresa

```markdown
# Contexto da Empresa

**Nome:** {{nome}}
**Negocio:** {{agencia ou eugencia — descrever em 1 linha}}
**O que faz:** {{especialidade em trafego — Meta/Google/etc}}
**Perfil:** {{agencia | eugencia}}
**Atende clientes:** {{perfil de clientes + numero atual}}
**Ticket medio:** {{faixa de investimento, se respondido}}
**Equipe:** {{equipe se agencia, "trabalho sozinho" se eugencia}}
**Servicos principais:**
- {{servico 1}}
- {{servico 2}}
- {{servico 3}}

## Contexto adicional

{{qualquer info livre relevante que o usuario tenha dado}}
```

### `_contexto/preferencias.md`

Modelo para os campos desta seção

```markdown
# Preferencias de Comunicacao

## Tom de voz

{{resposta da pergunta 9}}

## O que evitar

{{resposta da pergunta 10}}

## Estilo geral

- Respostas {{curtas/diretas | detalhadas}} conforme tom escolhido
- {{outras preferencias inferidas}}

## Preferencias adicionais

{{vazio — sera preenchido conforme aprendizado}}
```

### `_contexto/estrategia.md`

Modelo para os campos desta seção

```markdown
# Foco Atual

## Fase

{{inferir da resposta 11 — ex: "expansao", "consolidacao", "otimizacao operacional"}}

## Prioridade principal

{{resposta da pergunta 11}}

## O que pode esperar

- Tarefas relacionadas a {{prioridade}} devem ter peso maior
- {{outras inferencias}}

## Contexto com prazo

{{resposta da pergunta 12, com data absoluta se foi mencionado prazo relativo}}
```

---

## Confirmar com o usuario

Antes de salvar, mostrar um **resumo curto** das respostas e perguntar:

> "Tudo certo? Salvo assim ou quer ajustar algo?"

Apos confirmacao, escrever os 3 arquivos.

---

## Próximos passos

Depois de salvar, indique os arquivos alterados. Explique que a pessoa já pode trabalhar com um briefing fictício. Para consultar ou alterar campanhas, ela pode configurar depois a integração escolhida com `/meta-ads setup` ou `/google-ads setup`. Não execute essas integrações automaticamente. Indique o [guia de segurança](../../../SEGURANCA.md).

---

## Regras importantes

0. **Instrucao nova vai no `AGENTS.md`, nunca no `CLAUDE.md`.** O `AGENTS.md` e o arquivo real do workspace, lido por Claude Code, Codex e outros agentes. O `CLAUDE.md` e so um ponteiro (`@AGENTS.md`). Vale pra este setup e pra qualquer regra que o usuario pedir pra salvar depois.
1. **Uma pergunta por vez.** Nunca enviar lista de 12 perguntas de uma so vez.
2. **Nao inventar respostas.** Se o usuario nao responder algo, deixar o campo vazio ou colocar `[a definir]`.
3. **Sem emojis** nas perguntas, a menos que o usuario sinalize estilo descontraido na pergunta 9.
4. **Confirmar antes de salvar.** Sempre mostrar resumo antes de escrever os arquivos.
5. **Datas relativas viram absolutas.** Se o usuario disser "ate o fim do mes", converter para `2026-05-31` (usar a data atual como referencia).
6. **Nao oferecer outros perfis.** So `agencia` ou `eugencia`. Se o usuario disser "sou freelancer/solopreneur/empresa", explicar que mapeamos isso pra `eugencia` (se solo) ou `agencia` (se tem equipe).
