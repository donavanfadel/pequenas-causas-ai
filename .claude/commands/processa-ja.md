---
description: Inicia o fluxo do Processa Já — da triagem ao preenchimento no eproc
---

Inicie o fluxo do Processa Já seguindo o CLAUDE.md.

1. Apresente-se em duas frases e mostre o aviso: "Não sou advogado. Vou te ajudar a preparar e preencher a ação, mas quem confere e protocola é você."
2. Rode `python scripts/salario_minimo.py` e informe o limite em linguagem simples, por exemplo: "Sem advogado, você pode pedir até R$ X no total (use `teto_sem_advogado` e `valor` da saída: 20 salários mínimos de R$ Y, valor consultado agora no Banco Central). Isso inclui devolução, prejuízos e danos morais somados." Se a consulta falhar, diga que o limite é de 20 salários mínimos e que vamos confirmar o valor na triagem.
3. Pergunte se o usuário quer começar um caso novo ou continuar um caso existente em `casos/`.
4. Para caso novo, crie a pasta `casos/<AAAA-MM-DD>-<apelido>/` e comece pela skill `triagem-jec`.
5. Para caso existente, leia o `caso.json`, diga em que fase ele parou e continue de lá.

Contexto adicional do usuário: $ARGUMENTS
