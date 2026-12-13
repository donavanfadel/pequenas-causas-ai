"""Servidor MCP do Processa Já: jurisprudência do TJSP com link oficial.

Expõe como ferramentas MCP a mesma busca de `scripts/jurisprudencia.py` (cache, limite de consultas,
registro por caso). Registrado em `.mcp.json` como `processa-ja-jurisprudencia`.

Rodar à mão (para testar):  python scripts/mcp_jurisprudencia.py
Requer: pip install -r requirements.txt
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from jurisprudencia import (  # noqa: E402
    ORIGENS,
    RAIZ,
    BuscaFalhou,
    LimiteDeConsultas,
    baixar_inteiro_teor,
    buscar,
)

try:  # SDK mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Servidor
except ImportError:  # SDK mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Servidor

INSTRUCOES = (
    "Busca decisões reais do TJSP (Colégios Recursais/Turmas Recursais por padrão) com link oficial do "
    "inteiro teor. Use só para o Processa Já: poucas consultas, termos curtos. Nunca cite uma decisão que "
    "não tenha vindo destas ferramentas."
)

servidor = _Servidor(name="processa-ja-jurisprudencia", instructions=INSTRUCOES)

PADRAO_ID = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$")


def _pasta(caso_id: str | None) -> Path | None:
    if not caso_id:
        return None
    if not PADRAO_ID.match(caso_id):
        raise ValueError("caso_id deve ter o formato AAAA-MM-DD-apelido")
    pasta = RAIZ / "casos" / caso_id
    if not pasta.is_dir():
        raise ValueError(f"Pasta do caso não encontrada: casos/{caso_id}")
    return pasta


@servidor.tool()
def buscar_jurisprudencia_tjsp(termos: str, origem: str = "colegio_recursal", caso_id: str | None = None) -> dict:
    """Busca acórdãos do TJSP julgados nos últimos 12 meses.

    Args:
        termos: palavras-chave curtas (até 120 caracteres), ex.: "produto não entregue dano moral".
        origem: "colegio_recursal" (Turmas Recursais, padrão, ideal para o JEC) ou "segundo_grau".
        caso_id: id do caso (AAAA-MM-DD-apelido). Registra a busca e aplica o limite de 5 consultas novas.

    Cada resultado traz processo, órgão julgador, relator, data, ementa e link oficial do PDF.
    """
    if origem not in ORIGENS:
        return {"erro": f"origem deve ser uma de: {', '.join(ORIGENS)}"}
    try:
        return buscar(termos, origem=origem, pasta_caso=_pasta(caso_id))
    except (BuscaFalhou, LimiteDeConsultas, ValueError) as erro:
        return {"erro": str(erro), "acao": "siga sem citação se não houver alternativa"}


@servidor.tool()
def baixar_acordao_tjsp(cd_acordao: str, cd_foro: str, caso_id: str) -> dict:
    """Baixa o inteiro teor oficial (PDF) de um acórdão para casos/<caso_id>/jurisprudencia/ e confirma o link.

    Use os campos cd_acordao e cd_foro de um resultado de buscar_jurisprudencia_tjsp.
    """
    try:
        pasta = _pasta(caso_id)
        if pasta is None:
            return {"erro": "Informe o caso_id."}
        return baixar_inteiro_teor(cd_acordao, cd_foro, pasta)
    except (BuscaFalhou, ValueError) as erro:
        return {"erro": str(erro)}


if __name__ == "__main__":
    servidor.run()
