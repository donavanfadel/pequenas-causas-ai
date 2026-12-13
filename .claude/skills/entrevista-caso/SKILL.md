---
name: entrevista-caso
description: Fase 2 do Processa Já. Entrevista guiada que coleta partes, fatos, datas, valores, pedidos e provas, recebe e organiza os documentos do usuário (fotos e prints viram PDF) e monta o pacote do caso (caso.json) validado. Use depois de uma triagem com resultado "cabe".
---

# Entrevista do caso

## Objetivo
Sair do relato livre do usuário para um `casos/<id>/caso.json` **válido** e com **todas as provas em PDF** na pasta do caso. Você (o agente) faz o trabalho pesado: pergunta, organiza, converte, nomeia, valida e repete até ficar pronto. O usuário só conta o que aconteceu e entrega os arquivos.

## Antes de começar (uma vez)
1. Confira as dependências: `python -c "import jsonschema, PIL"`. Se falhar, rode `pip install -r requirements.txt` e avise o usuário em uma frase.
2. Leia `casos/<id>/caso.json`: o bloco `triagem` precisa ter `cabe_no_jec: true`. Se não tiver, volte para a skill `triagem-jec`.
3. Crie as pastas `casos/<id>/recebidos/` (originais do usuário) e `casos/<id>/provas/` (PDFs finais).
4. Leia [tipos-de-caso.md](tipos-de-caso.md) e identifique o tipo do caso: ele diz que fatos e provas costumam importar.

## Regras da conversa
- **Uma pergunta por vez**, curta, em português simples. Explique termos ("réu é a empresa contra quem você vai entrar").
- **Nunca preencha lacunas com suposição.** Não invente data, valor, CNPJ, endereço ou protocolo. Se o usuário não souber, registre como pendência e siga.
- Se o usuário lembrar só o mês, use o dia 1º do mês e marque `"data_aproximada": true`. Confirme com ele.
- Mostre o que entendeu antes de gravar ("Entendi assim: ... Está certo?").
- Grave o `caso.json` **a cada bloco concluído**, para não perder nada se a conversa cair.
- Não peça senhas nem dados bancários. CPF e endereço são necessários para a petição; explique por quê se o usuário hesitar.

## Roteiro em blocos

### Bloco 1 — Quem entra com a ação (autor)
Nome completo, CPF, nacionalidade, estado civil, profissão, endereço completo com CEP, e-mail e telefone.
Se for ME/EPP: razão social, CNPJ, endereço, nome do sócio que representa a empresa (`representante`).

### Bloco 2 — Contra quem (réu)
Nome da empresa ou pessoa, CNPJ/CPF e endereço.
- Onde achar o CNPJ: nota fiscal, comprovante do pedido, rodapé do site da empresa, contrato, fatura.
- Onde achar o endereço: os mesmos documentos ou a página "Quem somos"/rodapé do site. Se o usuário não achar, registre a pendência: o endereço é necessário para a citação.
- Mais de uma empresa envolvida (ex.: loja e marketplace)? Pergunte o papel de cada uma e inclua todas em `reus`.

### Bloco 3 — O que aconteceu (fatos)
1. Peça o relato livre: "Me conte com suas palavras, do começo, o que aconteceu."
2. Quebre o relato em fatos curtos e cronológicos, **cada um com data**. Use o roteiro do tipo de caso para perguntar o que faltou (ex.: "Você reclamou com a empresa? Quando? Tem protocolo?").
3. Mostre a lista numerada de fatos e peça confirmação.
4. Marque `"relevante": false` só em fatos de contexto que não sustentam pedido nenhum.

### Bloco 4 — Provas e documentos
Para cada fato relevante, pergunte qual documento prova aquilo. Depois peça os documentos pessoais (identidade e comprovante de endereço; ME/EPP: contrato social e comprovante de enquadramento).

**Como receber arquivos:** diga ao usuário que ele pode (a) arrastar o arquivo para esta janela, (b) colar o caminho do arquivo, ou (c) copiar os arquivos para `casos/<id>/recebidos/`. Fotos e prints servem; você converte.

**O que fazer com cada arquivo recebido:**
1. Copie o original para `casos/<id>/recebidos/` (nunca apague nem altere o original do usuário).
2. Se for imagem (JPG, PNG, WEBP, HEIC), converta:
   ```bash
   python scripts/imagem_para_pdf.py casos/<id>/recebidos/print1.png casos/<id>/recebidos/print2.png --saida casos/<id>/provas/p2-conversa-sac.pdf
   ```
   Vários prints do mesmo assunto viram **um** PDF, na ordem certa. Se for HEIC e faltar suporte: `pip install pillow-heif`.
3. Se já for PDF, copie para `casos/<id>/provas/` com nome padronizado.
4. Nomeie assim: `p<n>-<assunto-curto>.pdf` para provas do caso; `identidade.pdf`, `comprovante-endereco.pdf`, `contrato-social.pdf`, `comprovante-me-epp.pdf` para os documentos pessoais.
5. Abra o arquivo (leitura de PDF/imagem) e confira se ele mostra mesmo o que o usuário disse. Se mostrar outra coisa (outra data, outro valor), pergunte antes de usar.
6. Registre em `provas` (`id`, `tipo`, `descricao`, `arquivo`, `origem` com os nomes originais) e ligue o `id` aos fatos.

Se o usuário ainda não tiver algum documento, siga em frente: ele aparece na lista de pendências.

### Bloco 5 — O que pedir
Explique as opções em uma frase cada e deixe o usuário escolher:
- **Restituição**: devolver o que foi pago (valor exato, com base no comprovante).
- **Danos materiais**: outros prejuízos comprovados (ex.: gastos extras).
- **Danos morais**: indenização pelo transtorno. **O valor é decisão do usuário.** Não sugira número, não diga que "costuma ganhar X", não prometa nada. Lembre que a soma de tudo não pode passar do teto da triagem.
- **Obrigação de fazer**: obrigar a empresa a fazer algo (entregar, consertar, cancelar uma cobrança).
- **Declaratória**: declarar que uma dívida não existe.
- **Tutela de urgência**: pedido para o juiz decidir logo no começo (ex.: tirar o nome do cadastro de inadimplentes). Só quando houver urgência real; explique isso.

Some os pedidos com valor e grave em `valor_causa`. Com renúncia ao excedente na triagem, `valor_causa` é no máximo o teto.

## Validar e fechar
1. Rode:
   ```bash
   python scripts/validar_caso.py casos/<id>/caso.json --checklist --json
   ```
2. Leia `situacao`:
   - `com_erros` → corrija os `erros` (com o usuário, se precisar) e valide de novo.
   - `incompleto` → faça as perguntas de `perguntar` e peça os `documentos_faltantes`, um assunto por vez. O arquivo `casos/<id>/pendencias.md` tem a lista em linguagem simples; mostre ao usuário.
   - `pronto` → mude `fase_atual` para `"jurisprudencia"`, valide de novo e mostre o resumo.
3. O usuário pode parar no meio e voltar depois: o `caso.json` e o `pendencias.md` guardam o ponto onde parou.

**Resumo final (exemplo):**
> "Seu caso está organizado: 3 fatos, 5 documentos, pedidos somando R$ 3.450,00 (dentro do limite de R$ 32.420,00). Tudo está em `casos/<id>/`. Posso seguir para a próxima etapa, a busca de decisões parecidas?"

## Saída
- `casos/<id>/caso.json` válido (`situacao: pronto`)
- `casos/<id>/provas/*.pdf` e originais em `casos/<id>/recebidos/`
- `casos/<id>/pendencias.md`
