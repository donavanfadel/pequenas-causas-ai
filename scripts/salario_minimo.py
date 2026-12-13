"""Consulta o salário mínimo vigente na API oficial do Banco Central (SGS, série 1619).

O valor NUNCA é fixado no código: se a consulta falhar, o erro sobe para quem chamou,
e a skill de triagem pede ao usuário que confirme o valor num site oficial.

Uso:
    python scripts/salario_minimo.py          # imprime JSON com valor, mês de referência e fonte
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone

SERIE_SGS = 1619
URL_API = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{SERIE_SGS}/dados/ultimos/1?formato=json"
FONTE = f"Banco Central do Brasil — SGS, série {SERIE_SGS} (salário mínimo)"
TIMEOUT_SEGUNDOS = 10
# Se o último dado publicado for mais antigo que isso, avisamos: pode haver reajuste não refletido.
MESES_ATE_ALERTA = 2
MULTIPLO_SEM_ADVOGADO = 20  # Lei 9.099, art. 9º: até 20 salários mínimos a parte pode ir sem advogado


class SalarioMinimoIndisponivel(RuntimeError):
    """A consulta falhou ou devolveu algo inesperado. Nunca use um valor de reserva."""


def _baixar(url: str) -> str:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "processa-ja"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_SEGUNDOS) as resp:  # noqa: S310 (URL fixa, https)
        return resp.read().decode("utf-8")


def interpretar(corpo: str, hoje: date | None = None) -> dict:
    """Converte a resposta da API no dicionário usado pela triagem."""
    hoje = hoje or date.today()
    try:
        dados = json.loads(corpo)
        ultimo = dados[-1]
        valor = float(ultimo["valor"])
        referencia = datetime.strptime(ultimo["data"], "%d/%m/%Y").date()
    except (ValueError, KeyError, IndexError, TypeError) as erro:
        raise SalarioMinimoIndisponivel(f"Resposta inesperada da API do Banco Central: {erro}") from erro

    if valor <= 0:
        raise SalarioMinimoIndisponivel(f"Valor inválido recebido da API: {valor}")

    meses_de_atraso = (hoje.year - referencia.year) * 12 + (hoje.month - referencia.month)
    alertas = []
    if meses_de_atraso > MESES_ATE_ALERTA:
        alertas.append(
            f"O último dado do Banco Central é de {referencia:%m/%Y}. "
            "Confirme num site oficial se houve reajuste depois disso."
        )

    return {
        "valor": round(valor, 2),
        "teto_sem_advogado": round(MULTIPLO_SEM_ADVOGADO * valor, 2),
        "mes_referencia": referencia.isoformat(),
        "consultado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fonte": FONTE,
        "url": URL_API,
        "alertas": alertas,
    }


def consultar(baixar=_baixar, hoje: date | None = None) -> dict:
    """Consulta a API agora. Lança SalarioMinimoIndisponivel se não for possível."""
    try:
        corpo = baixar(URL_API)
    except (urllib.error.URLError, TimeoutError, OSError) as erro:
        raise SalarioMinimoIndisponivel(f"Não foi possível consultar o Banco Central: {erro}") from erro
    return interpretar(corpo, hoje=hoje)


def _saida_utf8() -> None:
    """No Windows o console pode não estar em UTF-8; sem isso os acentos saem quebrados."""
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")


def main() -> int:
    _saida_utf8()
    try:
        resultado = consultar()
    except SalarioMinimoIndisponivel as erro:
        print(json.dumps({"erro": str(erro)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
