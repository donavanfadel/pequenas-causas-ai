"""Hook SessionStart: lembra o agente de começar o atendimento e lista os casos em andamento.

Nunca falha: se algo der errado, a sessão começa sem o contexto extra.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

LEMBRETE = (
    "Processa Já: na sua PRIMEIRA resposta desta sessão, a menos que o usuário peça claramente para "
    "desenvolver ou alterar o código do projeto, comece o atendimento seguindo "
    ".claude/commands/processa-ja.md (apresentação como assistente de IA que ajuda a abrir o processo, sem começar com 'não sou advogado'; aviso do certificado "
    "digital A1, limite de valor, e pergunte o que aconteceu ou se quer continuar um caso). Isso vale "
    "mesmo que a mensagem seja só 'oi', 'o que é isso?' ou um pedido de resumo do repositório: "
    "não descreva a estrutura do projeto para quem quer abrir uma ação."
)


def casos_em_andamento(raiz: Path = RAIZ) -> list[str]:
    linhas = []
    pasta = raiz / "casos"
    if not pasta.is_dir():
        return linhas
    for caso in sorted(pasta.iterdir()):
        arquivo = caso / "caso.json"
        if not arquivo.is_file():
            continue
        try:
            fase = json.loads(arquivo.read_text(encoding="utf-8")).get("fase", "?")
        except (OSError, ValueError):
            fase = "?"
        linhas.append(f"{caso.name} (fase: {fase})")
    return linhas


def contexto(raiz: Path = RAIZ) -> str:
    casos = casos_em_andamento(raiz)
    if casos:
        return LEMBRETE + " Casos existentes em casos/: " + "; ".join(casos) + "."
    return LEMBRETE + " Não há casos em casos/: comece um caso novo."


def main() -> int:
    try:
        texto = contexto()
    except Exception:  # noqa: BLE001 - o hook nunca pode impedir a sessão de começar
        texto = LEMBRETE
    saida = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": texto}}
    sys.stdout.write(json.dumps(saida))  # só ASCII: funciona em qualquer codificação do terminal
    return 0


if __name__ == "__main__":
    sys.exit(main())
