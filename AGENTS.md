# Processa Já — instruções para agentes de código

Este arquivo é para **qualquer agente** (Codex, Gemini CLI, Cursor, Claude Code e outros). As instruções completas estão em [`CLAUDE.md`](CLAUDE.md): **leia esse arquivo inteiro antes de começar**. Ele vale para você também, não só para o Claude.

## Como seguir o fluxo sem o Claude Code

As fases são definidas em arquivos Markdown comuns. Se o seu agente não carrega "skills" automaticamente, leia o arquivo da fase antes de executá-la:

| Fase | Instruções |
|------|-----------|
| Início | [`.claude/commands/processa-ja.md`](.claude/commands/processa-ja.md) |
| 1. Triagem | [`.claude/skills/triagem-jec/SKILL.md`](.claude/skills/triagem-jec/SKILL.md) |
| 2. Entrevista | [`.claude/skills/entrevista-caso/SKILL.md`](.claude/skills/entrevista-caso/SKILL.md) e [`tipos-de-caso.md`](.claude/skills/entrevista-caso/tipos-de-caso.md) |
| 3. Jurisprudência | [`.claude/skills/pesquisa-jurisprudencia/SKILL.md`](.claude/skills/pesquisa-jurisprudencia/SKILL.md) e [`fundamentos-juridicos`](.claude/skills/fundamentos-juridicos/SKILL.md) |
| 4. Petição | [`.claude/skills/redacao-peticao/SKILL.md`](.claude/skills/redacao-peticao/SKILL.md) e [`fundamentos-juridicos`](.claude/skills/fundamentos-juridicos/SKILL.md) |
| 5. Protocolo | [`.claude/skills/protocolo-eproc/SKILL.md`](.claude/skills/protocolo-eproc/SKILL.md) |

Os scripts em `scripts/` são Python puro e funcionam com qualquer agente: `pip install -r requirements.txt` na primeira vez.

Na fase 4, nunca edite `peticao.md` à mão: escreva `redacao.json`, rode `python scripts/gerar_peticao.py casos/<id>` e só registre a aprovação (`python scripts/aprovar_peticao.py casos/<id> --usuario-aprovou`) depois que o usuário disser que aprova.

## Servidores MCP

No Claude Code eles vêm de `.mcp.json`. Em outros agentes, cadastre-os na configuração de MCP do seu agente:

| Servidor | Comando | Para quê |
|---|---|---|
| `playwright` | `npx @playwright/mcp@latest` | Navegador (fase 5) |
| `processa-ja-jurisprudencia` | `python scripts/mcp_jurisprudencia.py` | Jurisprudência do TJSP com link oficial (fase 3) |
| `brlaw` (opcional) | ver `python scripts/instalar_brlaw.py` | STJ/STF/TST |

Exemplo no Codex: `codex mcp add processa-ja-jurisprudencia -- python scripts/mcp_jurisprudencia.py`. Sem MCP, use a linha de comando `python scripts/jurisprudencia.py` (mesmas regras).

## Regras invioláveis (repetidas aqui de propósito)

- **Nunca** peça, digite, leia ou armazene senha, código 2FA ou senha de certificado. O login é sempre feito pelo usuário.
- **Nunca** clique em "Protocolar", "Enviar", "Assinar" ou equivalente. Pare na tela de revisão.
- **Nunca** cite jurisprudência que não esteja em `jurisprudencia.json` com link de fonte oficial.
- **Nunca** invente fatos, datas, valores ou documentos. Se faltar algo, pergunte.
- **Nunca** prometa resultado.
- Dados do caso ficam só em `casos/` (ignorada pelo Git).

## Desenvolvendo o projeto

Leia [`docs/BRIEFING.md`](docs/BRIEFING.md). Testes: `pip install -r requirements-dev.txt && pytest`.
