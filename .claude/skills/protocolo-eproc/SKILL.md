---
name: protocolo-eproc
description: Fase 5 do Processa Já. Abre o eproc do TJSP no navegador via Playwright MCP, espera o usuário fazer login, preenche o peticionamento inicial do JEC com os dados do caso.json e para antes de protocolar. Use somente com petição em PDF pronta e aprovada.
---

# Protocolo no eproc

> Status: rascunho (fase 0). Mapa de telas detalhado na fase 5.

## Pré-requisitos
- `caso.json` completo, `peticao.pdf` gerada e aprovada pelo usuário: `python scripts/aprovar_peticao.py casos/<id> --verificar` precisa responder `"aprovada": true` (o PDF é o mesmo que o usuário aprovou)
- Comarca com `sistema: "eproc"`
- Salário mínimo consultado de novo (`python scripts/salario_minimo.py`): o teto que vale é o da data do protocolo

## Fluxo
1. Abrir https://eproc1g.tjsp.jus.br/eproc (base 1º grau — Cível e Juizado Especial).
2. **Parar** e dizer: "Faça o login com gov.br ou certificado na janela que abriu. Me avise quando terminar." Não tocar em nenhum campo de login.
3. Após o "pronto" do usuário, confirmar pela tela que o login funcionou.
4. Ir em Petição Inicial e preencher, a partir do caso.json: comarca, valor da causa, rito Juizado Especial, área, classe, nível de sigilo e renúncia do excedente, se houver.
5. Cadastrar as partes (autor e réus).
6. Anexar `peticao.pdf` e as provas, com o tipo de documento correto.
7. Na tela de revisão: tirar print, salvar em `casos/<id>/revisao.png`, mostrar o resumo ao usuário.
8. **Parar.** "Confira tudo. Se estiver certo, clique você em Protocolar."

## Regras
- Ler a tela com snapshot a cada passo; não usar seletores fixos.
- Se algo divergir do esperado, parar e descrever a tela.
- Nunca clicar em Protocolar, Enviar ou Assinar.

## Referência
Manual oficial "Eproc para o Cidadão — Ajuizamento de Ações" (TJSP).
