"""Confere a petição gerada (Fase 4): nada pode estar fora do pacote do caso.

Lê casos/<id>/peticao.md e compara com caso.json, jurisprudencia.json e a lista de
artigos conferidos da skill fundamentos-juridicos. Recusa a petição se encontrar:
  - valor em R$ que não está no caso;
  - data que não está nos fatos, nas decisões ou que não é a data da petição;
  - número de processo fora do jurisprudencia.json, ou súmula/enunciado/tribunal superior;
  - artigo de lei fora da lista conferida, ou citado fora do formato (Lei, art. N);
  - CPF/CNPJ ou empresa que não é parte do caso;
  - número longo (protocolo, pedido...) que não aparece no caso;
  - promessa de resultado;
  - seção obrigatória faltando;
  - peticao.md editada à mão depois de gerada (hash diferente do peticao.meta.json).

Uso:
    python scripts/conferir_peticao.py casos/<id>

Código de saída: 0 = aprovada na conferência; 2 = há erros.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

from documentos import so_digitos

RAIZ = Path(__file__).resolve().parent.parent
LEGISLACAO = RAIZ / ".claude" / "skills" / "fundamentos-juridicos" / "legislacao.md"

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]
_MES_RE = "|".join(MESES)

NORMAS = {
    "CDC": r"CDC|C[óo]digo de Defesa do Consumidor",
    "LEI_9099": r"Lei(?: n[º°o]\.?)? ?9\.?099(?:/(?:19)?95)?",
    "CC": r"C[óo]digo Civil|CC",
    "CPC": r"C[óo]digo de Processo Civil|CPC",
    "ANAC_400": r"Resolu[çc][ãa]o(?: ANAC)?(?: n[º°]\.?)? ?400(?:/2016)?|Res\. ANAC 400",
}
CABECALHO_NORMA = {
    "Defesa do Consumidor": "CDC",
    "9.099": "LEI_9099",
    "Código Civil": "CC",
    "Processo Civil": "CPC",
    "ANAC": "ANAC_400",
}
SECOES_OBRIGATORIAS = ["JUIZADO ESPECIAL CÍVEL", "DOS FATOS", "DO DIREITO", "DOS PEDIDOS",
                       "DO VALOR DA CAUSA", "DOCUMENTOS ANEXOS"]
PROMESSAS = [
    r"com certeza", r"certamente", r"sem (?:sombra de )?d[úu]vida", r"indubitavelmente",
    r"inquestion[áa]ve(?:l|is)", r"vai ganhar", r"ganho garantido", r"vit[óo]ria garantida",
    r"(?:ser[áa]|ser[ãa]o) (?:necessariamente |inevitavelmente )?condenad[ao]s?",
    r"(?:o|a) ju[ií]z[a]? (?:vai|ir[áa]) (?:conceder|condenar|julgar)",
    r"a lei garante", r"[ée] [óo]bvio",
]
REF_SUPERIOR = re.compile(
    r"\b(s[úu]mula|enunciado|tema)\s+(?:n[º°.]*\s*)?\d+|\b(STJ|STF|TST|Superior Tribunal|Supremo Tribunal)\b"
    r"|\b(REsp|AgInt|AgRg|ARE|RE|ADI|ADPF)\s*(?:n[º°.]*\s*)?\d",
    re.IGNORECASE,
)


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn").lower()


def _brl(valor: float) -> str:
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


# ---------------------------------------------------------------- extração

_VALOR_RE = re.compile(r"R\$\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?")
_REAIS_RE = re.compile(r"\b(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?\s+reais\b", re.IGNORECASE)


def valores(texto: str) -> set[float]:
    achados = set()
    for regex in (_VALOR_RE, _REAIS_RE):
        for inteiro, centavos in regex.findall(texto):
            achados.add(round(int(inteiro.replace(".", "")) + int((centavos or "0").ljust(2, "0")) / 100, 2))
    return achados


def datas(texto: str) -> tuple[set[date], set[tuple[int, int]], set[tuple[int, int]]]:
    """Devolve (datas completas, (mês, ano) citados sem dia, (dia, mês) citados sem ano)."""
    completas: set[date] = set()
    sem_dia: set[tuple[int, int]] = set()
    sem_ano: set[tuple[int, int]] = set()
    texto = re.sub(r"https?://\S+", " ", texto)
    texto = re.sub(r"\b\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}\b", " ", texto)  # número de processo (CNJ)
    resto = texto
    for d, m, a in re.findall(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b", texto):
        try:
            completas.add(date(int(a), int(m), int(d)))
        except ValueError:
            completas.add(date(1900, 1, 1))  # data impossível: com certeza fora do caso
    resto = re.sub(r"\b\d{1,2}[/.]\d{1,2}[/.]\d{4}\b", " ", resto)
    for d, mes, a in re.findall(rf"\b(\d{{1,2}})[º°]? de ({_MES_RE}) de (\d{{4}})\b", resto, re.IGNORECASE):
        try:
            completas.add(date(int(a), MESES.index(mes.lower()) + 1, int(d)))
        except ValueError:
            completas.add(date(1900, 1, 1))
    resto = re.sub(rf"\b\d{{1,2}}[º°]? de ({_MES_RE}) de \d{{4}}\b", " ", resto, flags=re.IGNORECASE)
    for mes, a in re.findall(rf"\b({_MES_RE})(?: de)? (\d{{4}})\b", resto, re.IGNORECASE):
        sem_dia.add((MESES.index(mes.lower()) + 1, int(a)))
    for d, m in re.findall(r"(?<![\d/.])(\d{1,2})/(\d{1,2})(?![\d/])", resto):
        sem_ano.add((int(d), int(m)))
    return completas, sem_dia, sem_ano


def artigos_permitidos(caminho: Path = LEGISLACAO) -> set[tuple[str, int]]:
    permitidos: set[tuple[str, int]] = set()
    norma = None
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if linha.startswith("## "):
            norma = next((chave for trecho, chave in CABECALHO_NORMA.items() if trecho in linha), None)
            continue
        m = re.match(r"^\|\s*([^|]+?)\s*\|", linha)
        if norma and m and re.match(r"\d", m.group(1)):
            for numero in re.findall(r"\d+", m.group(1).split(",")[0]):
                permitidos.add((norma, int(numero)))
    return permitidos


def _numeros_do_artigo(lista: str) -> list[int]:
    lista = re.sub(r"§+\s*\d+\s*[º°]?", " ", lista)
    lista = re.sub(r"par[áa]grafo [úu]nico", " ", lista, flags=re.IGNORECASE)
    return [int(n) for n in re.findall(r"\d+", lista)]


def conferir_artigos(texto: str, permitidos: set[tuple[str, int]]) -> list[str]:
    erros = []
    padrao_norma = "|".join(f"(?P<{k}>{v})" for k, v in NORMAS.items())
    citacao_re = re.compile(rf"^\s*(?:{padrao_norma})\s*,\s*arts?\.\s*(?P<lista>.+?)\s*$", re.IGNORECASE)
    sobra = texto
    for grupo in re.finditer(r"\(([^()]*)\)", texto):
        conteudo = grupo.group(1)
        if not re.search(r"\barts?\.", conteudo, re.IGNORECASE):
            continue
        for parte in conteudo.split(";"):
            m = citacao_re.match(parte)
            if not m:
                erros.append(f"Citação de artigo fora do padrão “(Lei, art. N)”: ({conteudo.strip()})")
                continue
            norma = next(k for k in NORMAS if m.group(k))
            for numero in _numeros_do_artigo(m.group("lista")):
                if (norma, numero) not in permitidos:
                    erros.append(f"Artigo fora da lista conferida (skill fundamentos-juridicos): "
                                 f"{norma.replace('_', ' ')}, art. {numero}")
        sobra = sobra.replace(grupo.group(0), " ")
    for solto in re.finditer(r"\barts?\.\s*\d+[^\n]{0,30}", sobra, re.IGNORECASE):
        erros.append(f"Artigo citado fora do padrão “(Lei, art. N)”: “{solto.group(0).strip()}”")
    return erros


# ---------------------------------------------------------------- conferência

def _texto_json(*objetos) -> str:
    return "\n".join(json.dumps(o, ensure_ascii=False) for o in objetos if o)


def conferir(pasta: Path, legislacao: Path = LEGISLACAO) -> dict:
    erros: list[str] = []
    avisos: list[str] = []

    def resultado() -> dict:
        return {"aprovada_na_conferencia": not erros, "erros": erros, "avisos": avisos}

    try:
        caso = json.loads((pasta / "caso.json").read_text(encoding="utf-8"))
        md_bytes = (pasta / "peticao.md").read_bytes()
    except FileNotFoundError as erro:
        erros.append(f"Arquivo não encontrado: {Path(erro.filename).name}. Gere a petição antes.")
        return resultado()
    texto = md_bytes.decode("utf-8")
    caminho_jur = pasta / "jurisprudencia.json"
    jur = json.loads(caminho_jur.read_text(encoding="utf-8")) if caminho_jur.exists() else {}
    decisoes = jur.get("decisoes") or []

    # 1. Integridade: o md e o pdf são os que o script gerou.
    meta_path = pasta / "peticao.meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else None
    if not meta:
        erros.append("peticao.meta.json não encontrado: gere a petição com scripts/gerar_peticao.py.")
    else:
        if hashlib.sha256(md_bytes).hexdigest() != meta["sha256_md"]:
            erros.append("peticao.md foi alterada depois de gerada. Mude o redacao.json e gere de novo.")
        pdf = pasta / "peticao.pdf"
        if not pdf.exists() or hashlib.sha256(pdf.read_bytes()).hexdigest() != meta["sha256_pdf"]:
            erros.append("peticao.pdf ausente ou diferente do gerado. Gere a petição de novo.")

    # 2. Jurisprudência: o arquivo precisa estar válido (sem rede; a fase 3 já abriu os links).
    if caminho_jur.exists():
        from validar_jurisprudencia import validar as validar_jur

        r = validar_jur(jur, pasta, verificar=None)
        erros += [f"jurisprudencia.json: {e}" for e in r["erros"]]

    # 3. Seções obrigatórias.
    maiusculo = texto.upper()
    for secao in SECOES_OBRIGATORIAS:
        if secao not in maiusculo:
            erros.append(f"Seção obrigatória ausente: {secao}")

    # 4. Valores.
    triagem = caso.get("triagem") or {}
    fontes_valor = [p.get("descricao", "") for p in caso.get("pedidos", [])]
    fontes_valor += [f.get("descricao", "") for f in caso.get("fatos", [])]
    fontes_valor += [d.get("ementa_trecho", "") for d in decisoes]
    permitidos_valor = {round(p["valor"], 2) for p in caso.get("pedidos", []) if p.get("valor") is not None}
    permitidos_valor.add(round(caso.get("valor_causa", 0), 2))
    if triagem.get("renuncia_excedente") and triagem.get("teto_sem_advogado"):
        permitidos_valor.add(round(triagem["teto_sem_advogado"], 2))
    for fonte in fontes_valor:
        permitidos_valor |= valores(fonte)
    for valor in sorted(valores(texto) - permitidos_valor):
        erros.append(f"Valor que não está no caso: {_brl(valor)}")

    # 5. Datas.
    permitidas: set[date] = set()
    aproximadas: set[tuple[int, int]] = set()
    for fato in caso.get("fatos", []):
        try:
            dia = date.fromisoformat(fato["data"])
        except (KeyError, ValueError):
            continue
        (aproximadas.add((dia.month, dia.year)) if fato.get("data_aproximada") else permitidas.add(dia))
    for d in decisoes:
        try:
            permitidas.add(date.fromisoformat(d["data_julgamento"]))
        except (KeyError, ValueError):
            pass
    if meta and meta.get("data_peticao"):
        permitidas.add(date.fromisoformat(meta["data_peticao"]))
    for fonte in [f.get("descricao", "") for f in caso.get("fatos", [])] + [d.get("ementa_trecho", "") for d in decisoes]:
        c, s, _ = datas(fonte)
        permitidas |= c
        aproximadas |= s
    meses_ok = {(d.month, d.year) for d in permitidas} | aproximadas
    dias_ok = {(d.day, d.month) for d in permitidas}
    completas, sem_dia, sem_ano = datas(texto)
    for dia in sorted(completas - permitidas):
        erros.append(f"Data que não está no caso: {dia.strftime('%d/%m/%Y') if dia.year > 1900 else 'data inválida'}")
    for mes, ano in sorted(sem_dia - meses_ok):
        erros.append(f"Mês/ano que não está no caso: {MESES[mes - 1]} de {ano}")
    for dia, mes in sorted(sem_ano - dias_ok):
        erros.append(f"Data que não está no caso: {dia:02d}/{mes:02d}")

    # 6. Processos e jurisprudência de memória.
    processos_ok = {d.get("processo") for d in decisoes}
    for processo in sorted(set(re.findall(r"\b\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}\b", texto)) - processos_ok):
        erros.append(f"Processo citado que não está no jurisprudencia.json: {processo}")
    for m in REF_SUPERIOR.finditer(texto):
        erros.append(f"Referência a súmula, enunciado ou tribunal superior sem fonte no jurisprudencia.json: "
                     f"“{m.group(0)}”")

    # 7. Artigos de lei.
    erros += conferir_artigos(texto, artigos_permitidos(legislacao))

    # 8. Partes: CPF/CNPJ e empresas.
    partes = [caso.get("autor") or {}] + list(caso.get("reus") or [])
    docs_ok = {so_digitos(p.get("documento", "")) for p in partes}
    for doc in re.findall(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b", texto):
        if so_digitos(doc) not in docs_ok:
            erros.append(f"CPF/CNPJ que não é de nenhuma parte do caso: {doc}")
    nomes_ok = [_sem_acento(p.get(c, "")) for p in partes for c in ("nome", "nome_fantasia") if p.get(c)]
    for m in re.finditer(r"((?:[A-ZÀ-Ú][\w&.\-]*\s+){1,8}?)(Ltda\.?|S\.A\.|S/A|EIRELI)\b", texto):
        nome = _sem_acento(m.group(0)).strip(" .")
        nome = re.sub(r"^\W+", "", nome)
        if not any(nome in ok or ok.startswith(nome) or nome.endswith(ok.rstrip(".")) for ok in nomes_ok):
            erros.append(f"Empresa citada que não é parte do caso: {m.group(0).strip()}")
    for parte in partes:
        if parte.get("nome") and parte["nome"].upper() not in maiusculo:
            erros.append(f"Parte do caso ausente na petição: {parte['nome']}")

    # 9. Números longos (protocolos, pedidos, contas): só os que existem no caso.
    referencia = re.sub(r"\D", " ", _texto_json(caso, jur))
    numeros_ok = set(re.findall(r"\d{5,}", referencia))
    texto_sem_cnj = re.sub(r"\b\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}\b", " ", texto)
    for numero in sorted(set(re.findall(r"\d{5,}", texto_sem_cnj)) - numeros_ok):
        erros.append(f"Número que não aparece no caso: {numero}")

    # 10. Promessa de resultado.
    for padrao in PROMESSAS:
        for m in re.finditer(padrao, texto, re.IGNORECASE):
            erros.append(f"Promessa de resultado ou afirmação absoluta: “{m.group(0)}”")

    # 11. Restos do modelo.
    if re.search(r"\[[A-Za-z0-9_-]+\]", texto):
        erros.append("Marcador de prova [id] não convertido na petição.")
    if re.search(r"\b(TODO|XXX|PREENCHER)\b|\{\{", texto):
        erros.append("A petição tem trecho de modelo não preenchido.")

    # Avisos: coisas do caso que não apareceram.
    for fato in caso.get("fatos", []):
        if fato.get("data_aproximada") or fato.get("relevante") is False:
            continue
        try:
            dia = date.fromisoformat(fato["data"])
        except (KeyError, ValueError):
            continue
        if dia not in completas:
            avisos.append(f"O fato de {dia.strftime('%d/%m/%Y')} não aparece com data na petição: "
                          f"“{fato.get('descricao', '')[:60]}”")
    numeros_docs = re.findall(r"\(docs?\.\s*([\d, e]+)\)", texto)
    citados = {int(n) for grupo in numeros_docs for n in re.findall(r"\d+", grupo)}
    for i, prova in enumerate(caso.get("provas", []), start=1):
        if prova.get("tipo", "documento_do_caso") == "documento_do_caso" and i not in citados:
            avisos.append(f"Doc. {i} ({prova.get('descricao', '')}) não é citado nos fatos.")
    return resultado()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Confere a petição gerada contra o pacote do caso.")
    parser.add_argument("pasta", type=Path, help="pasta do caso (casos/<id>)")
    args = parser.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")
    resultado = conferir(args.pasta)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["aprovada_na_conferencia"] else 2


if __name__ == "__main__":
    sys.exit(main())
