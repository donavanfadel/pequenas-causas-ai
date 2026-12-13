---
name: entrevista-caso
description: Fase 2 do Processa Já. Entrevista guiada para coletar partes, fatos, datas, valores, pedidos e provas, e montar o pacote do caso (caso.json). Use depois de uma triagem aprovada.
---

# Entrevista do caso

> Status: rascunho (fase 0). Roteiro completo na fase 2.

## Objetivo
Transformar o relato livre do usuário em um `caso.json` válido contra `schemas/caso.schema.json`.

## Regras
- Uma pergunta por vez, em linguagem simples.
- Todo fato precisa de data. Todo valor precisa de origem.
- Cada fato importante deve apontar para pelo menos uma prova.
- Provas em PDF, dentro de `casos/<id>/provas/`.
- Nunca preencher lacunas com suposição: perguntar.

## Saída
`casos/<id>/caso.json` e um checklist de documentos faltantes.
