# Arquitetura

O Processa Já é um **agente orquestrado por skills** rodando no Claude Code. Não há backend, banco de dados nem servidor próprio: tudo roda na máquina do usuário.

## Visão geral

```mermaid
flowchart LR
    U([Usuário]) -->|/processa-ja| CC[Claude Code<br/>CLAUDE.md]
    CC --> S1[triagem-jec]
    S1 --> S2[entrevista-caso]
    S2 -->|caso.json| S3[pesquisa-jurisprudencia]
    S3 -->|jurisprudencia.json| S4[redacao-peticao]
    S4 -->|peticao.pdf| S5[protocolo-eproc]
    S5 <-->|Playwright MCP| B[(Navegador<br/>eproc TJSP)]
    U -.->|login gov.br<br/>e clique final| B
```

## Decisões de projeto

**1. Skills por fase, não um prompt gigante.**
Cada fase tem uma skill com entrada e saída definidas. O Claude carrega só o que precisa naquele momento, e cada fase pode evoluir e ser testada separadamente.

**2. Contrato de dados explícito (`caso.json`).**
As fases se comunicam por um arquivo validado contra `schemas/caso.schema.json`. A petição e o preenchimento do eproc usam a mesma fonte, então não há divergência entre o que foi escrito e o que foi preenchido.

**2.1. Regras em código, conversa na skill.**
O que pode ser decidido por regra (cabe no JEC? qual comarca? qual o teto?) fica em `scripts/` e é coberto por testes. A skill conduz a conversa e chama o script. Assim, a mesma resposta sempre gera a mesma decisão, e a decisão não depende do modelo. Valores que mudam com o tempo (salário mínimo) são consultados na hora em fonte oficial; dados que mudam devagar (sistema da comarca) ficam em `dados/` com fonte e data de verificação.

**3. Navegação por leitura de tela, não por seletores fixos.**
O Playwright MCP entrega ao modelo um snapshot de acessibilidade da página. O agente decide o próximo passo pelo que vê, o que torna o fluxo mais tolerante a mudanças de layout do eproc.

**4. Humano no circuito nos pontos irreversíveis.**
| Ponto | Quem faz | Por quê |
|-------|----------|---------|
| Login (gov.br / certificado) | Usuário | Credencial nunca passa pelo agente |
| Aprovação da petição | Usuário | Responsabilidade pelo conteúdo |
| Clique em "Protocolar" | Usuário | Ação irreversível, em nome dele |

**5. Jurisprudência só com fonte.**
Modelos de linguagem inventam citações com facilidade. Aqui, a busca é feita por um MCP próprio (`scripts/mcp_jurisprudencia.py`, sobre a biblioteca `juscraper`) nas Turmas Recursais do TJSP, e cada resultado é gravado em `casos/<id>/jurisprudencia/buscas.json`. O validador só aceita em `jurisprudencia.json` decisões que estejam nesse registro, com os mesmos dados, trecho literal da ementa e link oficial que abre o PDF. Cache local e limite de consultas protegem o site do tribunal.

**5.1. Petição híbrida e conferida.**
O que precisa ser exato (partes, pedidos com valores, valor da causa, datas, documentos, jurisprudência) é montado por script a partir do `caso.json`; o agente escreve só os fatos e o direito, em `redacao.json`. Depois, `scripts/conferir_peticao.py` recusa qualquer valor, data, número, CPF/CNPJ, empresa, processo ou artigo de lei que não esteja no pacote do caso ou na lista conferida da skill `fundamentos-juridicos`, além de promessas de resultado. A aprovação do usuário grava o hash do PDF; a fase 5 só anexa o PDF aprovado.

**6. Privacidade por padrão.**
Dados pessoais ficam em `casos/`, que é ignorada pelo Git. Nenhum dado de caso é gravado em outro lugar do repositório.

## Riscos conhecidos

| Risco | Mitigação |
|-------|-----------|
| Mudança de layout do eproc | Leitura de tela + parada segura quando a tela diverge do mapa |
| Comarcas ainda no e-SAJ | Triagem identifica o sistema; protocolo manual com o PDF |
| Erro de fato ou valor na petição | Conferência automática contra o caso (`conferir_peticao.py`) + aprovação do usuário com hash do PDF, conferida na fase 5 |
| Uso como serviço pago a terceiros | Aviso legal explícito (Lei 8.906/1994) |
| Carga excessiva em sites públicos | Poucas consultas, cache local, sem raspagem em massa |
