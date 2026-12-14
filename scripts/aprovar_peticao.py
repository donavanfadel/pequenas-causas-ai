"""Registra a aprovação da petição pelo usuário (Fase 4) e confere antes do protocolo (Fase 5).

Só rode --usuario-aprovou depois que o usuário leu o PDF e disse claramente que aprova.
A aprovação grava no caso.json o hash (SHA-256) do peticao.pdf aprovado. Se o PDF mudar
depois, --verificar falha e é preciso aprovar de novo.

Uso:
    python scripts/aprovar_peticao.py casos/<id> --usuario-aprovou   # grava a aprovação
    python scripts/aprovar_peticao.py casos/<id> --verificar         # fase 5: a petição continua aprovada?

Código de saída: 0 = ok; 2 = não aprovada / não pode aprovar.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from conferir_peticao import conferir


def _ler_caso(pasta: Path) -> dict:
    return json.loads((pasta / "caso.json").read_text(encoding="utf-8"))


def _sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def aprovar(pasta: Path, agora: datetime | None = None) -> dict:
    """Confere a petição e, se estiver tudo certo, grava a aprovação no caso.json."""
    conferencia = conferir(pasta)
    if not conferencia["aprovada_na_conferencia"]:
        return {"aprovada": False, "motivo": "A petição não passou na conferência automática.",
                "erros": conferencia["erros"]}
    caso = _ler_caso(pasta)
    agora = agora or datetime.now(timezone.utc)
    caso["peticao"] = {
        "arquivo_md": "peticao.md",
        "arquivo_pdf": "peticao.pdf",
        "sha256_pdf": _sha256(pasta / "peticao.pdf"),
        "conferida_em": agora.isoformat(timespec="seconds"),
        "aprovada_pelo_usuario": True,
        "aprovada_em": agora.isoformat(timespec="seconds"),
    }
    caso["fase_atual"] = "protocolo"
    (pasta / "caso.json").write_text(json.dumps(caso, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"aprovada": True, "sha256_pdf": caso["peticao"]["sha256_pdf"], "avisos": conferencia["avisos"]}


def verificar(pasta: Path) -> dict:
    """A petição que está na pasta é a mesma que o usuário aprovou?"""
    try:
        caso = _ler_caso(pasta)
    except FileNotFoundError:
        return {"aprovada": False, "motivo": "caso.json não encontrado."}
    aprovacao = caso.get("peticao") or {}
    if not aprovacao.get("aprovada_pelo_usuario"):
        return {"aprovada": False, "motivo": "O usuário ainda não aprovou a petição (fase 4)."}
    pdf = pasta / aprovacao.get("arquivo_pdf", "peticao.pdf")
    if not pdf.exists():
        return {"aprovada": False, "motivo": "peticao.pdf não encontrado."}
    if _sha256(pdf) != aprovacao.get("sha256_pdf"):
        return {"aprovada": False, "motivo": "O peticao.pdf mudou depois da aprovação. Peça nova aprovação."}
    return {"aprovada": True, "aprovada_em": aprovacao.get("aprovada_em"), "sha256_pdf": aprovacao["sha256_pdf"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aprovação da petição pelo usuário.")
    parser.add_argument("pasta", type=Path, help="pasta do caso (casos/<id>)")
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--usuario-aprovou", action="store_true",
                       help="grava a aprovação (só depois de o usuário dizer que aprova)")
    grupo.add_argument("--verificar", action="store_true", help="confere se a petição continua aprovada")
    args = parser.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")
    resultado = aprovar(args.pasta) if args.usuario_aprovou else verificar(args.pasta)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["aprovada"] else 2


if __name__ == "__main__":
    sys.exit(main())
