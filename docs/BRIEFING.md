# Briefing de desenvolvimento

Documento para quem vai **desenvolver** o Processa Já (inclusive o Claude Code). Para **usar**, veja o [MANUAL](MANUAL.md).

## 1. O que estamos construindo

Um agente no Claude Code que leva uma pessoa sem advogado do relato do problema até a tela de revisão do peticionamento no eproc do TJSP, com a petição pronta e todos os campos preenchidos. O usuário só faz duas coisas no navegador: **login** e **clique em Protocolar**.

**Barra de qualidade:** este repositório é uma vitrine técnica. Código, skills e documentação precisam ter nível de produto: decisões justificadas, testes, README atualizado, nada de "TODO" esquecido nas fases concluídas.

## 2. Escopo

| Dentro | Fora (por enquanto) |
|--------|---------------------|
| JEC do TJSP, sem advogado, até 20 salários mínimos | Causas acima de 20 SM, JEFAZ, trabalhista, família |
| Autor pessoa física ou microempresa | Peticionar em nome de terceiros |
| Peticionamento inicial no **eproc** | Petições intermediárias e recursos |
| Comarcas no e-SAJ: fases 1–4 + PDF para protocolo manual | Automação do e-SAJ |
| Gratuito e open source | Qualquer cobrança por petição |

## 3. Decisões já tomadas (não reabrir sem motivo forte)

1. **Navegador: Playwright MCP** (`@playwright/mcp`, configurado em `.mcp.json`), janela visível. Motivo: reproduzível para quem clonar o repositório e permite navegar por snapshots de acessibilidade em vez de seletores fixos. Claude in Chrome serve para testes pessoais, mas não é o padrão do projeto.
2. **Login sempre humano.** O agente abre a página, pede o login e espera o "pronto". Nunca lê, digita ou guarda credencial.
3. **Clique final sempre humano.** O agente para na tela de revisão, salva print em `casos/<id>/revisao.png` e pede conferência.
4. **Jurisprudência só com fonte verificável.** Candidatas: consulta de jurisprudência do TJSP, `juscraper` (Python, ABJ) e `brlaw_mcp_server` (STJ/STF/TST). Cada decisão precisa de número, órgão, data e link. Poucas consultas, com cache.
5. **Rejeitado:** MCPs que guardam senha de certificado digital em `.env` ou similar (ex.: "PJE MCP Server"). Conectores remotos de terceiros (ex.: Elden) só como opcionais, nunca obrigatórios.
6. **Contrato de dados:** `schemas/caso.schema.json`. Toda fase lê e escreve no `caso.json`. Mudou o schema, atualize o exemplo e os testes.
7. **Privacidade:** dados reais só em `casos/` (ignorada pelo Git).
8. **Autonomia do agente:** quem clona o repositório abre o agente e ele conduz tudo: pergunta, recebe arquivos (foto, print ou PDF), converte, organiza, valida e gera as pendências. O usuário só conta o caso, entrega documentos, faz login e clica em Protocolar.
9. **Multiagente:** Claude Code é o padrão, mas `AGENTS.md` permite seguir o fluxo com Codex e outros agentes. Scripts em Python puro, sem depender do Claude.
10. **Tom:** chamativo no marketing, honesto no conteúdo. Nunca prometer vitória, nunca usar "advogado IA", sempre exibir o aviso legal.

## 4. Critério de pronto por fase

**Fase 1 — Triagem**
- Perguntas curtas; decide `cabe_no_jec` com motivo claro.
- Identifica a comarca competente e se ela está no eproc ou no e-SAJ.
- Valor do salário mínimo consultado na hora, nunca fixo no código.
- Testada com pelo menos 5 cenários (cabe, valor alto, perícia, ente público, trabalhista).

**Fase 2 — Entrevista**
- Gera `caso.json` válido contra o schema.
- Todo fato com data; todo fato relevante ligado a uma prova.
- Lista de documentos faltantes.
- Script de validação do `caso.json` (ex.: `scripts/validar_caso.py`).

**Fase 3 — Jurisprudência**
- Gera `jurisprudencia.json` com 1 a 3 decisões, todas com link.
- Cache local para não repetir consultas.
- Se não achar nada bom, segue sem citação (no JEC isso é aceitável).
- MCPs de jurisprudência configurados no projeto (ex.: `brlaw_mcp_server`), testados e documentados, com alternativa para outros agentes.
- Skill de conhecimento jurídico do projeto (legislação e teses comuns do JEC, só com fonte verificável), usada nas fases 3 e 4.

**Fase 4 — Petição**
- `peticao.md` e `peticao.pdf` com a estrutura da skill.
- Nenhum fato, valor ou citação fora do pacote do caso (checagem automática).
- Revisão explícita do usuário antes de liberar a fase 5.

**Fase 5 — Protocolo no eproc**
- Abre `https://eproc1g.tjsp.jus.br/eproc`, pede login, espera.
- Preenche: comarca, valor da causa, rito Juizado Especial, área, classe, sigilo, renúncia do excedente, partes, anexos.
- Mapa de telas documentado na skill, baseado no manual oficial "Eproc para o Cidadão — Ajuizamento de Ações".
- Antes de preencher, consulta o salário mínimo de novo (vale o da data do protocolo). Se o teto mudou desde a triagem e o caso tem renúncia ao excedente, avisa o usuário.
- Para na revisão com print. Testado de ponta a ponta com `exemplos/caso-exemplo.json` **sem protocolar**.

## 5. Como desenvolver

Uma fase por vez, sempre neste ciclo:

1. **Plano:** explicar o que será feito e quais arquivos mudam.
2. **Aprovação:** esperar o autor aprovar.
3. **Implementação** e **testes.**
4. **Validação:** o autor confere o resultado.
5. Atualizar a tabela de Status no README e fazer commit (`Fase N: ...`).

## 6. Riscos para ter em mente

- O eproc muda de layout: o mapa de telas precisa de data de verificação.
- O login do cidadão é o perfil Jus Postulandi (cadastro com certificado digital, 2FA obrigatório), documentado no MANUAL em 14/12/2026.
- Nunca gerar processo real em testes.
