---
name: pesquisa-jurisprudencia
description: Fase 3 do Processa Já. Busca decisões reais (TJSP, turmas recursais, STJ) que sustentem os pedidos do caso, sempre com link de fonte oficial. Use depois que o caso.json estiver completo.
---

# Pesquisa de jurisprudência

> Status: rascunho (fase 0). Integração com fonte definida na fase 3.

## Objetivo
Encontrar de uma a três decisões relevantes e verificáveis. No JEC, fato bem contado e prova pesam mais que volume de citação.

## Fontes candidatas
- Consulta de jurisprudência do TJSP
- `juscraper` (Python) para raspagem controlada
- `brlaw_mcp_server` para STJ

## Regras
- Só registrar decisão com número do processo, órgão julgador, data e link.
- Nunca citar de memória.
- Respeitar a carga nas fontes: poucas consultas, com cache.

## Saída
`casos/<id>/jurisprudencia.json`
