---
name: redacao-peticao
description: Fase 4 do Processa Já. Redige a petição inicial do JEC a partir do caso.json e do jurisprudencia.json e gera o PDF. Use depois da pesquisa de jurisprudência.
---

# Redação da petição

> Status: rascunho (fase 0). Modelo completo na fase 4.

## Estrutura da petição
1. Endereçamento ao Juizado Especial Cível da comarca
2. Qualificação do autor e do(s) réu(s)
3. Dos fatos (cronológico, cada fato com referência ao documento anexo)
4. Do direito (curto e claro; só jurisprudência do jurisprudencia.json)
5. Dos pedidos (numerados, com valores)
6. Valor da causa
7. Local, data e nome do autor
8. Rol de documentos anexos

## Regras
- Linguagem clara; sem juridiquês desnecessário.
- Nenhum fato, valor ou citação que não esteja no pacote do caso.

## Saída
`casos/<id>/peticao.md` e `casos/<id>/peticao.pdf`
