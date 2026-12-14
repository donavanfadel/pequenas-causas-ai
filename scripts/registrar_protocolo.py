"""Registra no caso.json o andamento da Fase 5 (protocolo no eproc).

Dois momentos, sempre depois de o usuário falar:
1. O agente parou na tela de revisão e salvou o print:
       python scripts/registrar_protocolo.py casos/<id> --revisao casos/<id>/revisao.png
2. O usuário conferiu, clicou ele mesmo em "Confirmar ajuizamento" e informou o número do processo:
       python scripts/registrar_protocolo.py casos/<id> --usuario-protocolou --numero 0000000-00.0000.8.26.0000

O agente nunca protocola. O segundo comando só registra o que o usuário contou que fez.

Código de saída: 0 = registrado; 2 = recusado.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from aprovar_peticao import verificar

RE_CNJ = re.compile(r"^\d{7}-\d{2}\.\d{4}\.8\.26\.\d{4}$")


def _ler(pasta: Path) -> dict:
    return json.loads((pasta / "caso.json").read_text(encoding="utf-8"))


def _gravar(pasta: Path, caso: dict) -> None:
    (pasta / "caso.json").write_text(json.dumps(caso, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def registrar_revisao(pasta: Path, print_revisao: Path, agora: datetime | None = None) -> dict:
    agora = agora or datetime.now(timezone.utc)
    aprovacao = verificar(pasta)
    if not aprovacao["aprovada"]:
        return {"registrado": False, "motivo": aprovacao["motivo"]}
    if not print_revisao.exists():
        return {"registrado": False, "motivo": f"Print da revisão não encontrado: {print_revisao}."}
    caso = _ler(pasta)
    try:
        relativo = print_revisao.resolve().relative_to(pasta.resolve()).as_posix()
    except ValueError:
        return {"registrado": False, "motivo": "O print precisa ficar dentro da pasta do caso."}
    protocolo = caso.get("protocolo") or {}
    protocolo.update({
        "preenchido_em": agora.isoformat(timespec="seconds"),
        "print_revisao": relativo,
        "sha256_pdf_anexado": aprovacao["sha256_pdf"],
        "protocolado_pelo_usuario": False,
    })
    caso["protocolo"] = protocolo
    caso["fase_atual"] = "protocolo"
    _gravar(pasta, caso)
    return {"registrado": True, "protocolo": protocolo}


def registrar_protocolado(pasta: Path, numero: str, agora: datetime | None = None) -> dict:
    agora = agora or datetime.now(timezone.utc)
    numero = numero.strip()
    if not RE_CNJ.match(numero):
        return {"registrado": False, "motivo": "Número fora do padrão do TJSP (0000000-00.0000.8.26.0000). "
                                               "Copie o número que aparece na tela 'Processo distribuído'."}
    caso = _ler(pasta)
    protocolo = caso.get("protocolo") or {}
    if not protocolo.get("preenchido_em"):
        return {"registrado": False, "motivo": "Não há registro da tela de revisão para este caso."}
    protocolo.update({
        "protocolado_pelo_usuario": True,
        "numero_processo": numero,
        "protocolado_informado_em": agora.isoformat(timespec="seconds"),
    })
    caso["protocolo"] = protocolo
    caso["fase_atual"] = "concluido"
    _gravar(pasta, caso)
    return {"registrado": True, "protocolo": protocolo}


def main(argv: list[str] | None = None) -> int:
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pasta", type=Path)
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--revisao", type=Path, help="print da tela de revisão")
    grupo.add_argument("--usuario-protocolou", action="store_true")
    parser.add_argument("--numero", help="número do processo informado pelo usuário")
    args = parser.parse_args(argv)

    if args.revisao:
        resultado = registrar_revisao(args.pasta, args.revisao)
    else:
        if not args.numero:
            parser.error("--usuario-protocolou exige --numero")
        resultado = registrar_protocolado(args.pasta, args.numero)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["registrado"] else 2


if __name__ == "__main__":
    sys.exit(main())
