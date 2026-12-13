"""Instala o brlaw_mcp_server (opcional): busca de precedentes do STJ, STF e TST.

Projeto de terceiros: https://github.com/pdmtt/brlaw_mcp_server (licença MIT).
Por que é opcional: exige git, uv, Python 3.12+ e Google Chrome, e no JEC pesam mais as decisões
das Turmas Recursais do TJSP (que o MCP do próprio projeto já busca).

O que este script faz:
  1. confere os pré-requisitos e diz o que falta;
  2. clona o projeto em ferramentas/brlaw_mcp_server (pasta ignorada pelo Git);
  3. instala o navegador que ele usa (`uv run patchright install`, como manda o README dele);
  4. mostra o comando para cadastrar o MCP no Claude Code ou no Codex.

Uso:
    python scripts/instalar_brlaw.py            # instala
    python scripts/instalar_brlaw.py --checar   # só confere os pré-requisitos
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "ferramentas" / "brlaw_mcp_server"
REPOSITORIO = "https://github.com/pdmtt/brlaw_mcp_server.git"

CAMINHOS_CHROME = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path("/Applications/Google Chrome.app"),
    Path("/usr/bin/google-chrome"),
    Path("/usr/bin/google-chrome-stable"),
]


def checar() -> list[str]:
    """Devolve a lista do que falta (vazia = tudo pronto)."""
    faltando = []
    if not shutil.which("git"):
        faltando.append("git: https://git-scm.com/downloads")
    if not shutil.which("uv"):
        faltando.append("uv: https://docs.astral.sh/uv/getting-started/installation/")
    if not (shutil.which("google-chrome") or shutil.which("chrome") or any(p.exists() for p in CAMINHOS_CHROME)):
        faltando.append("Google Chrome: https://www.google.com/chrome/")
    return faltando


def comandos_de_cadastro(destino: Path = DESTINO) -> dict[str, str]:
    caminho = str(destino.resolve())
    return {
        "Claude Code": f'claude mcp add brlaw -- uv --directory "{caminho}" run serve',
        "Codex": f'codex mcp add brlaw -- uv --directory "{caminho}" run serve',
    }


def _rodar(comando: list[str], cwd: Path | None = None) -> None:
    print("$", " ".join(comando))
    subprocess.run(comando, cwd=cwd, check=True)


def instalar() -> int:
    faltando = checar()
    if faltando:
        print("Faltam pré-requisitos para o brlaw_mcp_server:")
        for item in faltando:
            print("  -", item)
        return 1

    if DESTINO.exists():
        _rodar(["git", "pull", "--ff-only"], cwd=DESTINO)
    else:
        DESTINO.parent.mkdir(parents=True, exist_ok=True)
        _rodar(["git", "clone", "--depth", "1", REPOSITORIO, str(DESTINO)])
    _rodar(["uv", "run", "patchright", "install"], cwd=DESTINO)

    print("\nPronto. Para cadastrar o MCP, rode um destes comandos na pasta do projeto:")
    for agente, comando in comandos_de_cadastro().items():
        print(f"  {agente}: {comando}")
    print("Depois reinicie o agente. Ferramentas: StjLegalPrecedentsRequest, StfLegalPrecedentsRequest, "
          "TstLegalPrecedentsRequest.")
    return 0


def main(argv: list[str] | None = None) -> int:
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Instala o brlaw_mcp_server (opcional).")
    parser.add_argument("--checar", action="store_true", help="só confere os pré-requisitos")
    args = parser.parse_args(argv)
    if args.checar:
        faltando = checar()
        print("Tudo pronto para instalar." if not faltando else "Falta:\n  - " + "\n  - ".join(faltando))
        return 0 if not faltando else 1
    try:
        return instalar()
    except subprocess.CalledProcessError as erro:
        print(f"Falhou: {erro}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
