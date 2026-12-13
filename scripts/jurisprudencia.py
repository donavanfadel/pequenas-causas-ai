"""Busca de jurisprudência do TJSP para o Processa Já (Fase 3).

Fonte: Consulta de Jurisprudência do TJSP (e-SAJ, CJSG), via biblioteca `juscraper` (ABJ, MIT).
- Origem padrão: **Colégios Recursais** (Turmas Recursais), que julgam os recursos do próprio JEC.
- Alternativa: 2º grau do TJSP.

Cuidados com a fonte pública:
- cache local (30 dias) para não repetir consultas;
- no máximo 5 consultas novas por caso;
- pausa mínima entre consultas.

Toda decisão devolvida traz o link oficial do inteiro teor (PDF no site do TJSP). Com `--caso`,
cada resultado é registrado em `casos/<id>/jurisprudencia/buscas.json`; o validador só aceita
em `jurisprudencia.json` decisões que estejam nesse registro.

Uso:
    python scripts/jurisprudencia.py buscar "produto não entregue dano moral" --caso casos/<id>
    python scripts/jurisprudencia.py buscar "voo cancelado" --origem segundo_grau --caso casos/<id>
    python scripts/jurisprudencia.py baixar 2423195 9061 --caso casos/<id>   # salva e confere o PDF
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

RAIZ = Path(__file__).resolve().parent.parent
CACHE_PADRAO = RAIZ / "casos" / ".cache" / "jurisprudencia"

URL_INTEIRO_TEOR = "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao={cd_acordao}&cdForo={cd_foro}&casChecked=true"
URL_CONSULTA = "https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do"
FONTE = "TJSP — Consulta de Jurisprudência (e-SAJ)"

ORIGENS = {"colegio_recursal": False, "segundo_grau": True}  # valor = baixar_sg do juscraper
VALIDADE_CACHE_DIAS = 30
MAX_CONSULTAS_POR_CASO = 5
PAUSA_SEGUNDOS = 3.0
MAX_RESULTADOS = 10
MAX_TERMOS = 120  # limite do TJSP
MAX_CARACTERES_EMENTA = 1500


class BuscaFalhou(RuntimeError):
    """A fonte não respondeu como esperado. O fluxo segue sem citação."""


class LimiteDeConsultas(RuntimeError):
    """O caso já usou todas as consultas novas permitidas."""


# --- Fonte ----------------------------------------------------------------------------------------

Fonte = Callable[[str, bool, str, str], list[dict]]


def fonte_juscraper(termos: str, baixar_sg: bool, inicio: str, fim: str) -> list[dict]:
    """Consulta real ao TJSP (1 página, até 20 resultados). Datas em DD/MM/AAAA."""
    try:
        import juscraper as jus  # import tardio: os testes não precisam da biblioteca
    except ImportError as erro:
        raise BuscaFalhou("Biblioteca juscraper não instalada: rode pip install -r requirements.txt") from erro

    try:
        # O juscraper mostra barras de progresso; nada pode ir para o stdout (o MCP usa o stdout).
        with contextlib.redirect_stdout(sys.stderr):
            tabela = jus.scraper("tjsp").cjsg(
                termos, paginas=1, baixar_sg=baixar_sg,
                data_julgamento_inicio=inicio, data_julgamento_fim=fim,
            )
    except Exception as erro:  # noqa: BLE001 - qualquer falha da fonte vira BuscaFalhou
        raise BuscaFalhou(f"A consulta ao TJSP falhou: {erro}") from erro
    if isinstance(tabela, int) or tabela is None:
        return []
    return tabela.fillna("").astype(str).to_dict("records")


# --- Normalização ---------------------------------------------------------------------------------


def link_inteiro_teor(cd_acordao: str, cd_foro: str) -> str:
    if not (str(cd_acordao).isdigit() and str(cd_foro).isdigit()):
        raise ValueError("cd_acordao e cd_foro devem ser só números")
    return URL_INTEIRO_TEOR.format(cd_acordao=cd_acordao, cd_foro=cd_foro)


def _data_iso(texto: str) -> str | None:
    try:
        return datetime.strptime(texto.strip(), "%d/%m/%Y").date().isoformat()
    except (ValueError, AttributeError):
        return None


def normalizar(linha: dict, origem: str) -> dict | None:
    """Converte uma linha do CJSG no formato do Processa Já. Linhas incompletas são descartadas."""
    cd_acordao = str(linha.get("cd_acordao", "")).split(".")[0]
    cd_foro = str(linha.get("cd_foro", "")).split(".")[0]
    processo = str(linha.get("processo", "")).strip()
    data_julgamento = _data_iso(str(linha.get("data_julgamento", "")))
    orgao = str(linha.get("orgao_julgador", "")).strip()
    if not (cd_acordao.isdigit() and cd_foro.isdigit() and processo and data_julgamento and orgao):
        return None
    ementa = " ".join(str(linha.get("ementa", "")).split())
    if len(ementa) > MAX_CARACTERES_EMENTA:
        ementa = ementa[: MAX_CARACTERES_EMENTA - 3] + "..."
    return {
        "tribunal": "TJSP",
        "origem": origem,
        "processo": processo,
        "orgao_julgador": orgao,
        "relator": str(linha.get("relator", "")).strip(),
        "comarca": str(linha.get("comarca", "")).strip(),
        "classe_assunto": str(linha.get("classe_assunto", linha.get("classe", ""))).strip(),
        "data_julgamento": data_julgamento,
        "data_publicacao": _data_iso(str(linha.get("data_publicacao", ""))),
        "ementa": ementa,
        "cd_acordao": cd_acordao,
        "cd_foro": cd_foro,
        "link": link_inteiro_teor(cd_acordao, cd_foro),
        "fonte": FONTE,
    }


# --- Cache e limites ------------------------------------------------------------------------------


def _chave(termos: str, origem: str) -> str:
    # Sem as datas: a mesma busca feita em outro dia, dentro da validade, reaproveita o cache.
    bruto = json.dumps([termos.strip().lower(), origem], ensure_ascii=False)
    return hashlib.sha256(bruto.encode("utf-8")).hexdigest()[:32]


def _ler_json(caminho: Path, padrao):
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return padrao


def _gravar_json(caminho: Path, dados) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def _respeitar_pausa(cache_dir: Path, dormir: Callable[[float], None]) -> None:
    marca = cache_dir / ".ultima_consulta"
    try:
        ultima = float(marca.read_text())
    except (OSError, ValueError):
        ultima = 0.0
    espera = PAUSA_SEGUNDOS - (time.time() - ultima)
    if espera > 0:
        dormir(espera)
    marca.parent.mkdir(parents=True, exist_ok=True)
    marca.write_text(str(time.time()))


def buscar(
    termos: str,
    origem: str = "colegio_recursal",
    pasta_caso: Path | None = None,
    cache_dir: Path = CACHE_PADRAO,
    fonte: Fonte = fonte_juscraper,
    hoje: date | None = None,
    dormir: Callable[[float], None] = time.sleep,
) -> dict:
    """Busca decisões dos últimos 12 meses (limite por consulta no TJSP). Devolve {"resultados", ...}."""
    termos = " ".join(termos.split())
    if not termos:
        raise ValueError("Informe os termos de busca.")
    if len(termos) > MAX_TERMOS:
        raise ValueError(f"Os termos de busca passam de {MAX_TERMOS} caracteres; resuma.")
    if origem not in ORIGENS:
        raise ValueError(f"Origem inválida: {origem}. Use: {', '.join(ORIGENS)}")

    hoje = hoje or date.today()
    inicio = (hoje - timedelta(days=364)).strftime("%d/%m/%Y")
    fim = hoje.strftime("%d/%m/%Y")
    chave = _chave(termos, origem)
    arquivo_cache = cache_dir / f"{chave}.json"

    cacheado = _ler_json(arquivo_cache, None)
    agora = datetime.now(timezone.utc)
    if cacheado and agora - datetime.fromisoformat(cacheado["consultado_em"]) < timedelta(days=VALIDADE_CACHE_DIAS):
        resultados, consultado_em, do_cache = cacheado["resultados"], cacheado["consultado_em"], True
        inicio, fim = cacheado["periodo"]
    else:
        if pasta_caso is not None:
            contagem = _ler_json(pasta_caso / "jurisprudencia" / "consultas.json", {"consultas_novas": 0})
            if contagem["consultas_novas"] >= MAX_CONSULTAS_POR_CASO:
                raise LimiteDeConsultas(
                    f"Este caso já fez {MAX_CONSULTAS_POR_CASO} consultas novas ao TJSP. Use os resultados "
                    "já obtidos ou siga sem citação."
                )
        _respeitar_pausa(cache_dir, dormir)
        linhas = fonte(termos, ORIGENS[origem], inicio, fim)
        resultados = [r for r in (normalizar(linha, origem) for linha in linhas) if r]
        consultado_em = agora.isoformat(timespec="seconds")
        do_cache = False
        _gravar_json(arquivo_cache, {"termos": termos, "origem": origem, "periodo": [inicio, fim],
                                     "consultado_em": consultado_em, "resultados": resultados})
        if pasta_caso is not None:
            contagem["consultas_novas"] += 1
            _gravar_json(pasta_caso / "jurisprudencia" / "consultas.json", contagem)

    resultados = resultados[:MAX_RESULTADOS]
    for r in resultados:
        r["consultado_em"] = consultado_em
    resposta = {
        "termos": termos,
        "origem": origem,
        "periodo": {"inicio": inicio, "fim": fim},
        "consultado_em": consultado_em,
        "do_cache": do_cache,
        "consulta_oficial": URL_CONSULTA,
        "resultados": resultados,
    }
    if pasta_caso is not None:
        registrar_busca(pasta_caso, resposta)
    return resposta


def registrar_busca(pasta_caso: Path, resposta: dict) -> None:
    """Guarda as decisões devolvidas: o validador só aceita citações que estejam aqui."""
    arquivo = pasta_caso / "jurisprudencia" / "buscas.json"
    registro = _ler_json(arquivo, {"buscas": []})
    registro["buscas"].append({
        "termos": resposta["termos"],
        "origem": resposta["origem"],
        "periodo": resposta["periodo"],
        "consultado_em": resposta["consultado_em"],
        "resultados": resposta["resultados"],
    })
    _gravar_json(arquivo, registro)


# --- Inteiro teor ---------------------------------------------------------------------------------


def _baixar_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (processa-ja)"})
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 (URL do TJSP montada aqui)
        return resp.read()


def baixar_inteiro_teor(cd_acordao: str, cd_foro: str, pasta_caso: Path,
                        baixar: Callable[[str], bytes] = _baixar_bytes) -> dict:
    """Baixa o PDF oficial para casos/<id>/jurisprudencia/<cd_acordao>.pdf e confirma que é PDF."""
    url = link_inteiro_teor(cd_acordao, cd_foro)
    try:
        conteudo = baixar(url)
    except (urllib.error.URLError, TimeoutError, OSError) as erro:
        raise BuscaFalhou(f"Não foi possível abrir o link oficial: {erro}") from erro
    if not conteudo.startswith(b"%PDF-"):
        raise BuscaFalhou("O link oficial não devolveu um PDF (documento indisponível ou fora do ar).")
    destino = pasta_caso / "jurisprudencia" / f"{cd_acordao}.pdf"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(conteudo)
    return {"link": url, "arquivo": str(destino), "bytes": len(conteudo), "link_verificado": True}


def verificar_link(url: str, baixar: Callable[[str], bytes] = _baixar_bytes) -> bool:
    try:
        return baixar(url).startswith(b"%PDF-")
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


# --- Linha de comando -----------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Jurisprudência do TJSP para o Processa Já.")
    sub = parser.add_subparsers(dest="comando", required=True)

    p_buscar = sub.add_parser("buscar", help="busca decisões dos últimos 12 meses")
    p_buscar.add_argument("termos")
    p_buscar.add_argument("--origem", choices=list(ORIGENS), default="colegio_recursal")
    p_buscar.add_argument("--caso", type=Path, help="pasta do caso (registra a busca e conta o limite)")

    p_baixar = sub.add_parser("baixar", help="baixa o inteiro teor oficial (PDF)")
    p_baixar.add_argument("cd_acordao")
    p_baixar.add_argument("cd_foro")
    p_baixar.add_argument("--caso", type=Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.comando == "buscar":
            saida = buscar(args.termos, origem=args.origem, pasta_caso=args.caso)
        else:
            saida = baixar_inteiro_teor(args.cd_acordao, args.cd_foro, args.caso)
    except (BuscaFalhou, LimiteDeConsultas, ValueError) as erro:
        print(json.dumps({"erro": str(erro), "acao": "siga sem citação se não houver alternativa"},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(saida, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
