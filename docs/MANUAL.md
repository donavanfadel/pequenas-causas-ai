# Manual do Processa Já

Este manual é para quem nunca entrou com uma ação na Justiça e nunca usou o Claude Code. Siga na ordem.

---

> [!IMPORTANT]
> **Para protocolar a ação, você precisa de um certificado digital A1.**
>
> - A conta **gov.br não serve**. No eproc do TJSP, quem entra com ação sem advogado usa o cadastro "Jus Postulandi", e esse cadastro só é feito com certificado digital ([manual oficial do TJSP](https://tjsp.jus.br/download/EPROC/ManuaisPublicoExterno/1.1-EPROC_CIDADAO-Cadastro_Jus_postulandi_04.04.25.pdf)).
> - O certificado é um **e-CPF ICP-Brasil do tipo A1**, um arquivo instalado no seu computador. Ele é comprado numa certificadora (Certisign, Serasa, Valid, Soluti e outras) e costuma ter validade de 1 ano.
> - Também é preciso um **app autenticador no celular** (por exemplo Microsoft Authenticator), porque o eproc exige verificação em duas etapas.
> - **Sem certificado**, o Processa Já ainda faz a triagem, a entrevista, a jurisprudência e a petição em PDF. Aí você leva a petição e os documentos ao Juizado Especial da sua cidade e protocola no balcão.

## 1. Antes de começar: seu caso cabe aqui?

O Processa Já serve para o **Juizado Especial Cível (JEC)** do **Tribunal de Justiça de São Paulo**, sem advogado. Em geral, cabe quando:

- o valor total que você pede é de **até 20 salários mínimos**;
- você é **pessoa física** ou **microempresa** (ou empresa de pequeno porte);
- o problema pode ser provado com **documentos, prints e testemunhas**, sem perícia técnica;
- a outra parte **não é** prefeitura, estado ou órgão público.

> [!IMPORTANT]
> **Quanto você pode pedir sem advogado: até R$ 32.420,00** (valor de dezembro de 2026).
>
> Esse limite é de 20 salários mínimos (20 × R$ 1.621,00). Some **tudo** o que você quer pedir: devolução do dinheiro, prejuízos e danos morais. Se a soma passar desse valor, você tem duas escolhas:
> - **pedir no máximo R$ 32.420,00 e abrir mão do resto** (depois não dá para voltar atrás); ou
> - **procurar um advogado ou a Defensoria Pública.**
>
> O limite muda quando o salário mínimo sobe, normalmente em janeiro. Não precisa fazer conta: na triagem o Processa Já consulta o valor do dia no Banco Central e te diz o limite certo.

Exemplos comuns: compra não entregue, cobrança indevida, produto com defeito sem troca, voo cancelado, serviço pago e não prestado.

Se não tiver certeza, não tem problema: a primeira etapa (triagem) verifica isso com você.

## 2. O que você precisa ter

| Item | Para quê |
|------|----------|
| Computador com Windows, macOS ou Linux | Rodar o Claude Code e o navegador |
| [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) instalado e logado | É o agente que conduz tudo |
| Node.js 18 ou superior | Necessário para o navegador automatizado |
| Git | Para baixar o projeto |
| **Certificado digital A1** (e-CPF ICP-Brasil) e um app autenticador no celular | Para se cadastrar e entrar no eproc (veja abaixo). A conta gov.br não serve. Sem certificado, dá para fazer tudo até a petição e levá-la ao Juizado |
| Documentos do caso em PDF | Notas, prints, contratos, protocolos de reclamação |

### Cadastro no eproc (só uma vez, feito por você)

Para entrar com a ação pela internet sem advogado, o TJSP usa o perfil **Jus Postulandi** do eproc. Pelo [manual oficial de cadastro](https://tjsp.jus.br/download/EPROC/ManuaisPublicoExterno/1.1-EPROC_CIDADAO-Cadastro_Jus_postulandi_04.04.25.pdf), o cadastro funciona assim:
1. No site do eproc (https://eproc1g.tjsp.jus.br/eproc), no menu à esquerda, clique em **"Cadastre-se AQUI!"** e depois em **"Cadastrar Jus Postulandi"**. O cadastro é feito **com certificado digital**.
2. O login e a senha chegam por e-mail.
3. A **verificação em duas etapas é obrigatória**: instale um app autenticador no celular (por exemplo Microsoft Authenticator) e ative em "Autenticação em dois fatores", na tela de login.

O agente não participa do cadastro nem do login. Se você não tem certificado digital, pode fazer as etapas 1 a 4 aqui e levar a petição e os documentos ao Juizado Especial da sua comarca.

## 3. Instalação

```bash
git clone https://github.com/donavanfadel/pequenas-causas-ai.git
cd pequenas-causas-ai
pip install -r requirements.txt
claude
```

Na primeira vez, o Claude Code vai perguntar se você confia na pasta e se autoriza o servidor `playwright` (o navegador). Aceite os dois.

## 4. Usando, passo a passo

Digite:

```
/processa-ja
```

### Etapa 1 — Triagem
O agente faz algumas perguntas rápidas: contra quem é, quanto você quer pedir, onde você mora. No final ele diz se cabe no JEC e em qual comarca. Se não couber, ele explica o motivo e para.

### Etapa 2 — Entrevista
Conte o que aconteceu com suas palavras. O agente pergunta o que faltar (seus dados, os dados da empresa, datas, valores, números de protocolo), uma coisa de cada vez.

**Seus documentos:** quando ele pedir, mande do jeito que você tiver: **foto, print ou PDF**. Você pode arrastar o arquivo para a janela do agente, colar o caminho do arquivo ou copiar para a pasta `casos/<seu-caso>/recebidos/`. O agente converte para PDF (o tribunal só aceita PDF), dá um nome organizado e guarda em `casos/<seu-caso>/provas/`. Seus arquivos originais não são apagados.

Além das provas do caso, você vai precisar de um **documento de identidade com foto** e de um **comprovante de endereço**.

Se faltar alguma coisa, o agente gera o arquivo `casos/<seu-caso>/pendencias.md` com a lista do que falta. Pode parar e voltar depois: ele continua de onde parou.

### Etapa 3 — Jurisprudência
O agente busca decisões das **Turmas Recursais do TJSP** (que julgam os recursos do próprio Juizado) parecidas com o seu caso, lê cada uma e escolhe no máximo três. Cada decisão vem com o link oficial do TJSP: abra se quiser conferir.

Ele também conta o que achou com honestidade: se as decisões se dividem sobre algum pedido (por exemplo, dano moral), ele avisa. Se não achar nada bom, a petição segue sem citação, o que é normal no Juizado.

**Opcional (STJ/STF):** quem quiser pesquisar também nos tribunais superiores pode instalar o `brlaw_mcp_server` com `python scripts/instalar_brlaw.py` (precisa de `uv` e Google Chrome).

### Etapa 4 — Petição
O agente escreve a petição e gera o PDF (`casos/<id>/peticao.pdf`). Antes de te mostrar, uma **conferência automática** compara o texto com os dados do seu caso: se aparecer um valor, uma data, um número de protocolo, um artigo de lei ou uma decisão que não estejam no caso, a petição é recusada e o agente corrige.

Mesmo assim, **leia inteira**. Confira nomes, CPF/CNPJ, datas, valores e pedidos. Peça ajustes à vontade: o agente gera de novo.

Quando estiver tudo certo, diga claramente que aprova. O agente registra a aprovação junto com uma "impressão digital" (hash) do PDF. Se a petição mudar depois, a etapa 5 pede sua aprovação de novo.

### Etapa 5 — Preenchimento no eproc
1. O agente faz duas perguntas que só você responde:
   - **Justiça gratuita.** No JEC você não paga nada para entrar com a ação; custas só aparecem se alguém recorrer. Quer pedir desde já?
   - **Juízo 100% Digital.** As audiências e os atos ficam todos online, por vídeo. Quer optar?
2. Ele confere tudo antes de abrir o navegador:
   - se a petição é a mesma que você aprovou;
   - se cada anexo é PDF de até 11 MB;
   - o **salário mínimo do dia**: o limite de 20 salários mínimos que vale é o da data do protocolo. Se o limite mudou desde a triagem, ele avisa. Se o seu valor ficou acima do limite, ele para.
3. Uma janela do navegador abre no site do eproc. O agente avisa: **faça o login você mesmo** (usuário e senha do eproc mais o código do app autenticador, ou certificado digital). Ele não vê nem digita sua senha nem o código.
4. Quando terminar, diga "pronto" no Claude Code.
5. O agente preenche as cinco telas:
   - informações do processo;
   - assuntos;
   - você como autor, com endereço, e-mail e celular;
   - a empresa ou pessoa ré;
   - os documentos, na mesma ordem dos "doc. 1, doc. 2…" da petição.
   Em cada tela, o agente explica em palavras simples o que está preenchendo e por quê. Nas opções que dependem de você, ele pergunta antes de marcar: justiça gratuita, Juízo 100% Digital, prioridade por doença grave ou deficiência, sigilo de algum documento.
6. Ele clica em "Finalizar", que só mostra o resumo. Ali ele para, tira um print e mostra o resumo para você.
7. **Confira tudo e clique você em "Confirmar ajuizamento".** O agente não consegue clicar nesse botão: uma trava no projeto bloqueia.
8. Vem a tela de custas. Os valores aparecem riscados, porque no JEC só se paga se houver recurso. Ao fechar, aparece o **número do processo** e a chave de consulta. Anote os dois e conte o número ao agente para ele registrar no seu caso.

Você recebe as intimações pelo próprio eproc e pelo e-mail cadastrado.

## 5. Depois de protocolar

- Normalmente o próximo passo é uma **audiência de conciliação**. Fique atento à data.
- Se a empresa propuser acordo, você decide se aceita.
- **Recurso exige advogado.** Se perder e quiser recorrer, procure um advogado ou a Defensoria.

## 6. Perguntas frequentes

**É seguro?** Sua senha nunca passa pelo agente. Os dados do caso ficam só no seu computador, na pasta `casos/`. A conversa com o Claude é processada pela Anthropic conforme os termos dela.

**Quanto custa?** O Processa Já é gratuito. No JEC não há custas na primeira instância. O Claude Code exige um plano da Anthropic.

**E se o eproc mudar de layout?** O agente lê a tela a cada passo e se adapta a mudanças pequenas. Se não reconhecer algo, ele para e te avisa.

**Minha comarca ainda usa e-SAJ.** Por enquanto o preenchimento automático é só para o eproc. As etapas 1 a 4 funcionam igual, e você protocola manualmente com o PDF gerado.

**Posso usar com o Codex ou outro agente em vez do Claude Code?** Sim. O arquivo `AGENTS.md` explica o fluxo para qualquer agente, e os scripts são Python comum. Cadastre na configuração de MCP do seu agente o navegador (comando `npx`, argumento `@playwright/mcp@latest`) e a jurisprudência (comando `python`, argumento `scripts/mcp_jurisprudencia.py`). No Codex: `codex mcp add processa-ja-jurisprudencia -- python scripts/mcp_jurisprudencia.py`. Sem MCP, o agente usa `python scripts/jurisprudencia.py`. O projeto é testado principalmente com o Claude Code.

**Posso usar para outra pessoa?** Só advogados podem peticionar em nome de terceiros. Use para o seu próprio caso.

## 7. Problemas comuns

| Sintoma | O que fazer |
|---------|-------------|
| `/processa-ja` não aparece | Confirme que abriu o `claude` dentro da pasta do projeto |
| Navegador não abre | Rode `node -v` (precisa ser 18+) e reinicie o Claude Code |
| Não tenho login no eproc | Faça o cadastro "Jus Postulandi" (precisa de certificado digital), como explicado em "Cadastro no eproc" |
| O eproc pede um código de 6 dígitos | É a verificação em duas etapas: abra o app autenticador no celular e digite o código você mesmo |
| Agente parou dizendo que a tela é diferente | Normal após atualizações do eproc; descreva o que vê ou termine manualmente |
| "Não foi possível consultar o Banco Central" | O site do Banco Central está fora do ar; tente de novo em alguns minutos (o limite precisa ser o do dia) |
| A trava bloqueou uma ação do agente | É de propósito: login e "Confirmar ajuizamento" são seus. Faça você essa parte |
| O eproc não encontrou seu CPF ou o da empresa | Confira o número; se a empresa não tiver CNPJ conhecido, o agente usa "Sem CPF/Sem CNPJ" |

---

Leia também o [AVISO LEGAL](../AVISO-LEGAL.md) e a [ARQUITETURA](ARQUITETURA.md).
