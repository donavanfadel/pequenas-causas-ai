---
name: redacao-peticao
description: Fase 4 do Processa Já. Redige a petição inicial do JEC a partir do caso.json e do jurisprudencia.json, gera peticao.md e peticao.pdf, confere automaticamente que nada saiu de fora do caso e registra a aprovação explícita do usuário. Use depois da pesquisa de jurisprudência.
---

# Redação da petição

## Objetivo
Uma petição **curta, clara e fiel ao caso**, que o usuário entenda ao ler. No JEC, o juiz quer saber: o que aconteceu, qual a prova e o que se pede.

## Como funciona (redação híbrida)
- **O script escreve** o que precisa ser exato, direto do `caso.json`: endereçamento, qualificação das partes, nome da ação, pedidos com valores, renúncia ao excedente (se houver), valor da causa por extenso, local, data, nome e rol de documentos. Ele também escreve a jurisprudência a partir do `jurisprudencia.json`.
- **Você escreve** só dois trechos, em `casos/<id>/redacao.json` (formato em `schemas/redacao.schema.json`):
  - `fatos`: os parágrafos do "Dos fatos";
  - `direito`: os tópicos do "Do direito".
  Opcionalmente, `pedidos` reescreve o texto de cada pedido, **sem valores**.

## Regras de redação
- **Só fatos do `caso.json`.** Não acrescente nada: nem data, nem valor, nem número de protocolo, nem detalhe ("até hoje", "várias vezes", "ficou sem dormir") que o usuário não contou. Se faltar algo importante, **pergunte** e atualize o `caso.json` antes.
- **Ordem cronológica**, um parágrafo por fato (ou por grupo de fatos do mesmo dia). Comece pela data: "Em 05/10/2026, ...".
- **Marque a prova de cada fato** com o `id` entre colchetes, no fim da frase: `[p1]` ou `[p1, p2]`. O script troca por "(doc. 3)", na numeração do rol.
- **Partes:** escreva "a parte autora" e "a parte ré" (o script já qualifica as partes; não repita CPF, CNPJ ou endereço).
- **Lei:** só artigos da [legislacao.md](../fundamentos-juridicos/legislacao.md), e **sempre** no formato entre parênteses: `(CDC, art. 35, III)`, `(CDC, arts. 2º e 3º)`, `(Código Civil, arts. 186 e 927)`. Vários: `(CDC, art. 6º, VI; Código Civil, art. 927)`. Normas aceitas: CDC, Lei 9.099, Código Civil, CPC, Resolução ANAC 400.
- **Jurisprudência:** não escreva no texto. O script acrescenta o tópico "Da jurisprudência" com as decisões do `jurisprudencia.json`. Nada de súmula, enunciado, STJ ou STF de memória.
- **Sem promessas** nem certezas: nada de "certamente", "com certeza", "sem dúvida", "a lei garante", "será condenada". Use "a lei prevê", "pede-se".
- **Linguagem simples**, frases curtas, sem latim nem juridiquês.
- Siga a estrutura do "Do direito" da skill [fundamentos-juridicos](../fundamentos-juridicos/SKILL.md): relação de consumo → responsabilidade → um tópico por pedido → inversão do ônus da prova.
- `relacao_de_consumo: true` quando o autor é consumidor e o réu é fornecedor: o script acrescenta o pedido de inversão do ônus da prova.

## Passo a passo

1. Confira que o caso está pronto: `python scripts/validar_caso.py casos/<id>/caso.json` → `pronto`, e que existe `jurisprudencia.json` válido (fase 3).
2. Leia `caso.json`, `jurisprudencia.json` e a skill `fundamentos-juridicos`.
3. Escreva `casos/<id>/redacao.json`. Exemplo:
   ```json
   {
     "caso_id": "2026-12-01-loja-exemplo",
     "relacao_de_consumo": true,
     "fatos": [
       "Em 05/10/2026, a parte autora comprou um fone de ouvido no site da parte ré, pagando R$ 450,00, com entrega prevista para 15/10/2026 [p1].",
       "Em 15/10/2026, data prevista, o produto não foi entregue [p2]."
     ],
     "direito": [
       {"titulo": "Da relação de consumo", "paragrafos": ["... (CDC, arts. 2º e 3º)."]},
       {"titulo": "Da restituição do valor pago", "paragrafos": ["... (CDC, art. 35, III) ..."]}
     ],
     "pedidos": ["a condenação da parte ré a devolver o valor pago, com correção monetária e juros"]
   }
   ```
4. Gere e confira (um comando só):
   ```bash
   python scripts/gerar_peticao.py casos/<id>
   ```
   Ele grava `peticao.md`, `peticao.pdf` e `peticao.meta.json` e roda a conferência (`scripts/conferir_peticao.py`). Se vier `erros`, **corrija o `redacao.json`** (ou pergunte ao usuário e corrija o `caso.json`) e gere de novo. **Nunca edite `peticao.md` à mão**: a conferência recusa.
5. Leia os `avisos` (fato sem data na petição, documento não citado) e resolva o que fizer sentido.
6. **Mostre ao usuário** um resumo e peça que ele **abra o `peticao.pdf` e leia inteiro**:
   - quem processa quem;
   - o que está sendo pedido e quanto (valor da causa);
   - as decisões citadas, com link;
   - a lista de documentos anexos, na ordem.
   Explique que ele pode pedir qualquer mudança. Se pedir, ajuste, gere de novo e mostre outra vez.
7. **Só depois de um "aprovo" claro** (não vale "ok, continua" ambíguo; se houver dúvida, pergunte "Você leu a petição e aprova o texto para protocolar?"), registre:
   ```bash
   python scripts/aprovar_peticao.py casos/<id> --usuario-aprovou
   ```
   Isso grava no `caso.json` o hash do PDF aprovado e muda `fase_atual` para `"protocolo"`. Se a petição for gerada de novo com outro conteúdo, a aprovação cai e é preciso pedir de novo.
8. Pergunte: "Posso seguir para a próxima etapa?"

## Se algo der errado
- **"Valor/Data/Número que não está no caso"**: você escreveu algo que não está no `caso.json`. Tire do texto ou, se o usuário confirmar a informação, inclua no `caso.json` (com prova, se for fato) e gere de novo.
- **"Artigo fora da lista conferida"**: não cite esse artigo. Se ele for mesmo necessário, avise o usuário que o projeto ainda não conferiu esse artigo.
- **"Citação de artigo fora do padrão"**: reescreva no formato `(Lei, art. N)`.
- **reportlab ausente**: `pip install -r requirements.txt`.
