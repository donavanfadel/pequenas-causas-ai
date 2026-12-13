"""Consulta do salário mínimo. Os testes usam respostas simuladas; o teste real só roda com --rede."""

import json
import urllib.error
from datetime import date

import pytest

from salario_minimo import SalarioMinimoIndisponivel, consultar, interpretar

RESPOSTA_OK = json.dumps([{"data": "01/12/2026", "valor": "1621.00"}])


def test_interpreta_resposta_do_banco_central():
    r = interpretar(RESPOSTA_OK, hoje=date(2026, 12, 13))
    assert r["valor"] == 1621.0
    assert r["teto_sem_advogado"] == 32420.0
    assert r["mes_referencia"] == "2026-12-01"
    assert "1619" in r["fonte"]
    assert r["url"].startswith("https://api.bcb.gov.br/")
    assert r["alertas"] == []


def test_dado_antigo_gera_alerta():
    r = interpretar(RESPOSTA_OK, hoje=date(2027, 6, 1))
    assert r["alertas"]


@pytest.mark.parametrize("corpo", ["", "[]", "{}", '[{"data": "x", "valor": "1"}]',
                                   '[{"data": "01/12/2026", "valor": "0"}]'])
def test_resposta_invalida_falha_sem_valor_de_reserva(corpo):
    with pytest.raises(SalarioMinimoIndisponivel):
        interpretar(corpo)


def test_falha_de_rede_falha_sem_valor_de_reserva():
    def sem_rede(url):
        raise urllib.error.URLError("sem conexão")

    with pytest.raises(SalarioMinimoIndisponivel):
        consultar(baixar=sem_rede)


def test_consulta_usa_a_api_oficial():
    urls = []

    def falso(url):
        urls.append(url)
        return RESPOSTA_OK

    consultar(baixar=falso, hoje=date(2026, 12, 13))
    assert urls == ["https://api.bcb.gov.br/dados/serie/bcdata.sgs.1619/dados/ultimos/1?formato=json"]


@pytest.mark.rede
def test_consulta_real_ao_banco_central():
    r = consultar()
    assert r["valor"] > 1000
