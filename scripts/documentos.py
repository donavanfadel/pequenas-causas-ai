"""Checagem de CPF, CNPJ e CEP (só formato e dígitos verificadores; nenhuma consulta externa)."""

from __future__ import annotations

import re


def so_digitos(texto: str | None) -> str:
    return re.sub(r"\D", "", texto or "")


def _digito(base: str, pesos: list[int]) -> str:
    resto = sum(int(d) * p for d, p in zip(base, pesos)) % 11
    return "0" if resto < 2 else str(11 - resto)


def cpf_valido(cpf: str | None) -> bool:
    d = so_digitos(cpf)
    if len(d) != 11 or d == d[0] * 11:
        return False
    d1 = _digito(d[:9], list(range(10, 1, -1)))
    d2 = _digito(d[:9] + d1, list(range(11, 1, -1)))
    return d[9:] == d1 + d2


def cnpj_valido(cnpj: str | None) -> bool:
    d = so_digitos(cnpj)
    if len(d) != 14 or d == d[0] * 14:
        return False
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = _digito(d[:12], pesos1)
    d2 = _digito(d[:12] + d1, [6] + pesos1)
    return d[12:] == d1 + d2


def cep_valido(cep: str | None) -> bool:
    return len(so_digitos(cep)) == 8


def formatar_cpf(cpf: str) -> str:
    d = so_digitos(cpf)
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}" if len(d) == 11 else cpf


def formatar_cnpj(cnpj: str) -> str:
    d = so_digitos(cnpj)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}" if len(d) == 14 else cnpj
