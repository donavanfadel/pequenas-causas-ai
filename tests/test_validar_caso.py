"""Validador do pacote do caso (Fase 2)."""

import copy
import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from documentos import cep_valido, cnpj_valido, cpf_valido
from validar_caso import main, montar_checklist, validar

RAIZ = Path(__file__).resolve().parent.parent
EXEMPLO = json.loads((RAIZ / "exemplos" / "caso-exemplo.json").read_text(encoding="utf-8"))
HOJE = date(2026, 12, 13)

# Números de teste amplamente usados em documentação (dígitos verificadores válidos).
CPF_TESTE = "123.456.789-09"
CNPJ_TESTE = "11.222.333/0001-81"


@pytest.fixture
def pasta_caso(tmp_path):
    """Cópia do exemplo com documentos válidos e os PDFs fictícios no lugar."""
    shutil.copytree(RAIZ / "exemplos" / "provas", tmp_path / "provas")
    caso = copy.deepcopy(EXEMPLO)
    caso["autor"]["documento"] = CPF_TESTE
    caso["autor"]["endereco"]["cep"] = "13010-000"
    caso["reus"][0]["documento"] = CNPJ_TESTE
    caso["reus"][0]["endereco"]["cep"] = "01310-100"
    return tmp_path, caso


def rodar(caso, pasta=None, exemplo=False):
    return validar(caso, pasta=pasta, hoje=HOJE, exemplo=exemplo)


# --- CPF, CNPJ, CEP -----------------------------------------------------------------------------


def test_cpf():
    assert cpf_valido(CPF_TESTE)
    assert cpf_valido("12345678909")
    assert not cpf_valido("123.456.789-00")
    assert not cpf_valido("000.000.000-00")
    assert not cpf_valido("111.111.111-11")
    assert not cpf_valido("123")


def test_cnpj():
    assert cnpj_valido(CNPJ_TESTE)
    assert not cnpj_valido("11.222.333/0001-80")
    assert not cnpj_valido("00.000.000/0000-00")


def test_cep():
    assert cep_valido("13010-000")
    assert not cep_valido("1301-000")


# --- Caso completo ------------------------------------------------------------------------------


def test_caso_completo_esta_pronto(pasta_caso):
    pasta, caso = pasta_caso
    r = rodar(caso, pasta)
    assert r["erros"] == []
    assert r["perguntar"] == []
    assert r["documentos_faltantes"] == []
    assert r["situacao"] == "pronto"


def test_exemplo_do_repositorio_passa_no_modo_exemplo():
    r = rodar(EXEMPLO, RAIZ / "exemplos", exemplo=True)
    assert r["situacao"] == "pronto", r
    assert any("modo exemplo" in a for a in r["avisos"])


def test_exemplo_sem_modo_exemplo_acusa_documentos_ficticios():
    r = rodar(EXEMPLO, RAIZ / "exemplos")
    assert r["situacao"] == "com_erros"
    assert any("CPF" in e for e in r["erros"])


# --- Fatos e provas -----------------------------------------------------------------------------


def test_fato_sem_data_e_erro_de_estrutura(pasta_caso):
    pasta, caso = pasta_caso
    del caso["fatos"][0]["data"]
    r = rodar(caso, pasta)
    assert r["situacao"] == "com_erros"
    assert any("fatos/0" in e and "data" in e for e in r["erros"])


def test_data_invalida_e_erro(pasta_caso):
    pasta, caso = pasta_caso
    caso["fatos"][0]["data"] = "05/10/2026"
    r = rodar(caso, pasta)
    assert any("fatos/0/data" in e for e in r["erros"])


def test_fato_no_futuro_e_erro(pasta_caso):
    pasta, caso = pasta_caso
    caso["fatos"][0]["data"] = "2027-01-10"
    r = rodar(caso, pasta)
    assert any("futuro" in e for e in r["erros"])


def test_fato_relevante_sem_prova_vira_documento_faltante(pasta_caso):
    pasta, caso = pasta_caso
    caso["fatos"].append({"data": "2026-11-01", "descricao": "Liguei de novo para o SAC."})
    r = rodar(caso, pasta)
    assert r["situacao"] == "incompleto"
    assert any("01/11/2026" in d for d in r["documentos_faltantes"])


def test_fato_de_contexto_nao_exige_prova(pasta_caso):
    pasta, caso = pasta_caso
    caso["fatos"].append({"data": "2026-11-01", "descricao": "Contexto.", "relevante": False})
    assert rodar(caso, pasta)["situacao"] == "pronto"


def test_prova_citada_que_nao_existe(pasta_caso):
    pasta, caso = pasta_caso
    caso["fatos"][0]["provas"] = ["p9"]
    r = rodar(caso, pasta)
    assert any("'p9'" in e for e in r["erros"])


def test_ids_de_prova_duplicados(pasta_caso):
    pasta, caso = pasta_caso
    caso["provas"].append(dict(caso["provas"][2]))
    r = rodar(caso, pasta)
    assert any("mais de uma prova" in e for e in r["erros"])


def test_arquivo_ausente_vira_documento_faltante(pasta_caso):
    pasta, caso = pasta_caso
    (pasta / "provas" / "p2-rastreio.pdf").unlink()
    r = rodar(caso, pasta)
    assert r["situacao"] == "incompleto"
    assert any("p2-rastreio.pdf" in d for d in r["documentos_faltantes"])


def test_arquivo_que_nao_e_pdf_e_erro(pasta_caso):
    pasta, caso = pasta_caso
    (pasta / "provas" / "p1-pedido.pdf").write_bytes(b"\x89PNG isto nao e pdf")
    r = rodar(caso, pasta)
    assert any("não é um PDF" in e for e in r["erros"])


def test_extensao_diferente_de_pdf_e_erro_de_estrutura(pasta_caso):
    pasta, caso = pasta_caso
    caso["provas"][2]["arquivo"] = "provas/p1.png"
    r = rodar(caso, pasta)
    assert r["situacao"] == "com_erros"


def test_arquivo_fora_da_pasta_do_caso_e_erro(pasta_caso):
    pasta, caso = pasta_caso
    caso["provas"][2]["arquivo"] = "../outro-caso/p1.pdf"
    r = rodar(caso, pasta)
    assert any("dentro da pasta do caso" in e for e in r["erros"])


def test_documentos_pessoais_exigidos(pasta_caso):
    pasta, caso = pasta_caso
    caso["provas"] = [p for p in caso["provas"] if p["tipo"] == "documento_do_caso"]
    r = rodar(caso, pasta)
    faltantes = " ".join(r["documentos_faltantes"])
    assert "identidade" in faltantes and "endereço" in faltantes


def test_me_epp_exige_documentos_da_empresa(pasta_caso):
    pasta, caso = pasta_caso
    caso["autor"].update(tipo="microempresa", documento=CNPJ_TESTE, representante="Fulano de Tal")
    r = rodar(caso, pasta)
    faltantes = " ".join(r["documentos_faltantes"])
    assert "Contrato social" in faltantes and "ME/EPP" in faltantes


def test_prova_solta_gera_aviso(pasta_caso):
    pasta, caso = pasta_caso
    caso["fatos"][2]["provas"] = []
    caso["fatos"][2]["relevante"] = False
    r = rodar(caso, pasta)
    assert any("não está ligada a nenhum fato" in a for a in r["avisos"])


# --- Partes -------------------------------------------------------------------------------------


def test_cpf_invalido_e_erro(pasta_caso):
    pasta, caso = pasta_caso
    caso["autor"]["documento"] = "123.456.789-00"
    r = rodar(caso, pasta)
    assert any("CPF" in e for e in r["erros"])


def test_qualificacao_incompleta_vira_pergunta(pasta_caso):
    pasta, caso = pasta_caso
    for campo in ("nacionalidade", "estado_civil", "profissao", "email", "telefone"):
        caso["autor"].pop(campo)
    caso["autor"]["endereco"].pop("cep")
    r = rodar(caso, pasta)
    perguntas = " ".join(r["perguntar"])
    for trecho in ("nacionalidade", "estado civil", "profissão", "e-mail ou telefone", "CEP"):
        assert trecho in perguntas


def test_endereco_do_reu_e_cobrado(pasta_caso):
    pasta, caso = pasta_caso
    caso["reus"][0]["endereco"] = {"cidade": "São Paulo", "uf": "SP"}
    r = rodar(caso, pasta)
    assert any("citação" in p for p in r["perguntar"])


# --- Valores ------------------------------------------------------------------------------------


def test_soma_dos_pedidos_diferente_do_valor_da_causa(pasta_caso):
    pasta, caso = pasta_caso
    caso["valor_causa"] = 5000.0
    r = rodar(caso, pasta)
    assert any("soma dos pedidos" in e for e in r["erros"])


def test_valor_acima_do_teto_sem_renuncia(pasta_caso):
    pasta, caso = pasta_caso
    caso["pedidos"][1]["valor"] = 40_000.0
    caso["valor_causa"] = 40_450.0
    r = rodar(caso, pasta)
    assert any("limite sem advogado" in e for e in r["erros"])


def test_renuncia_limita_valor_da_causa_ao_teto(pasta_caso):
    pasta, caso = pasta_caso
    caso["triagem"]["renuncia_excedente"] = True
    caso["pedidos"][1]["valor"] = 40_000.0
    caso["valor_causa"] = 32_420.0
    r = rodar(caso, pasta)
    assert r["situacao"] == "pronto"
    assert any("renúncia" in a for a in r["avisos"])


def test_pedido_de_danos_morais_sem_valor_vira_pergunta(pasta_caso):
    pasta, caso = pasta_caso
    del caso["pedidos"][1]["valor"]
    caso["valor_causa"] = 450.0
    r = rodar(caso, pasta)
    assert any("Quanto você quer pedir" in p for p in r["perguntar"])


def test_triagem_nao_cabe_bloqueia(pasta_caso):
    pasta, caso = pasta_caso
    caso["triagem"] = {"cabe_no_jec": False, "motivo": "trabalhista"}
    r = rodar(caso, pasta)
    assert any("não cabe no JEC" in e for e in r["erros"])


# --- Checklist e linha de comando ---------------------------------------------------------------


def test_checklist_em_linguagem_simples(pasta_caso):
    pasta, caso = pasta_caso
    (pasta / "provas" / "identidade.pdf").unlink()
    r = rodar(caso, pasta)
    texto = montar_checklist(caso, r)
    assert "## Documentos para providenciar" in texto
    assert "- [ ] Documento de identidade" in texto
    assert "Não é orientação jurídica" in texto


def test_cli_grava_pendencias_e_devolve_codigo(pasta_caso, capsys):
    pasta, caso = pasta_caso
    arquivo = pasta / "caso.json"
    arquivo.write_text(json.dumps(caso, ensure_ascii=False), encoding="utf-8")
    assert main([str(arquivo), "--checklist", "--json"]) == 0
    assert (pasta / "pendencias.md").exists()
    assert json.loads(capsys.readouterr().out)["situacao"] == "pronto"

    (pasta / "provas" / "p3-reclamacoes.pdf").unlink()
    assert main([str(arquivo)]) == 1
    caso["valor_causa"] = 1.0
    arquivo.write_text(json.dumps(caso, ensure_ascii=False), encoding="utf-8")
    assert main([str(arquivo)]) == 2
