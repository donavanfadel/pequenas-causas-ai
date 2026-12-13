---
name: triagem-jec
description: Fase 1 do Processa Já. Verifica se um caso pode ir ao Juizado Especial Cível do TJSP sem advogado. Use no início de todo caso novo, antes de qualquer coleta detalhada.
---

# Triagem JEC

> Status: rascunho (fase 0). Regras completas na fase 1.

## Objetivo
Decidir, com poucas perguntas, se o caso cabe no JEC sem advogado e em qual comarca e sistema ele será ajuizado.

## Checklist mínimo
- Valor: até 20 salários mínimos sem advogado (teto do JEC é 40; acima de 20 exige advogado). Consultar o salário mínimo vigente.
- Autor: pessoa física capaz ou microempresa (com comprovação).
- Matéria: sem perícia complexa; não trabalhista, não família, não contra ente público (isso é JEFAZ).
- Foro: comarca competente (em relação de consumo, em regra o domicílio do autor).
- Sistema: a comarca já está no eproc ou ainda no e-SAJ?

## Saída
Bloco `triagem` do `caso.json`. Se `cabe_no_jec` for falso, explicar o motivo e sugerir Defensoria ou advogado.
