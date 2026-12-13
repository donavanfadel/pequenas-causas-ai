"""Gera os PDFs fictícios usados por exemplos/caso-exemplo.json (sem dependências externas).

Rode de novo se mudar os textos:
    python exemplos/gerar_provas_ficticias.py
"""

from __future__ import annotations

from pathlib import Path

PASTA = Path(__file__).resolve().parent / "provas"

AVISO = ["DOCUMENTO FICTÍCIO - EXEMPLO DO PROCESSA JÁ", "SEM VALOR LEGAL"]

DOCUMENTOS = {
    "identidade.pdf": ["Documento de identidade", "Nome: Fulano de Tal", "RG: 00.000.000-0"],
    "comprovante-endereco.pdf": [
        "Conta de luz - novembro/2026",
        "Fulano de Tal",
        "Rua Exemplo, 100 - Centro - Cidade Fictícia/SP",
    ],
    "p1-pedido.pdf": [
        "Loja Exemplo - Confirmação do pedido nº 0001",
        "Data: 05/10/2026",
        "Item: fone de ouvido - R$ 450,00 (pago no cartão)",
        "Entrega prevista: 15/10/2026",
    ],
    "p2-rastreio.pdf": [
        "Rastreamento do pedido nº 0001",
        "Situação em 15/10/2026: aguardando envio",
        "Situação em 20/10/2026: aguardando envio",
    ],
    "p3-reclamacoes.pdf": [
        "SAC Loja Exemplo - protocolo 123456 - 20/10/2026",
        "consumidor.gov.br - reclamação aberta em 20/10/2026",
        "Resposta da empresa: nenhuma solução apresentada",
    ],
}


def _escapar(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def pdf_de_texto(linhas: list[str]) -> bytes:
    """PDF de uma página, Helvetica, WinAnsiEncoding (aceita acentos do português)."""
    comandos = ["BT", "/F1 16 Tf", "60 780 Td"]
    for linha in AVISO:
        comandos += [f"({_escapar(linha)}) Tj", "0 -22 Td"]
    comandos += ["/F1 12 Tf", "0 -20 Td"]
    for linha in linhas:
        comandos += [f"({_escapar(linha)}) Tj", "0 -20 Td"]
    comandos.append("ET")
    conteudo = "\n".join(comandos).encode("cp1252")

    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Length " + str(len(conteudo)).encode() + b" >>\nstream\n" + conteudo + b"\nendstream",
    ]
    saida = bytearray(b"%PDF-1.4\n")
    posicoes = []
    for numero, corpo in enumerate(objetos, start=1):
        posicoes.append(len(saida))
        saida += f"{numero} 0 obj\n".encode() + corpo + b"\nendobj\n"
    inicio_xref = len(saida)
    saida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for pos in posicoes:
        saida += f"{pos:010d} 00000 n \n".encode()
    saida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n".encode()
    return bytes(saida)


def main() -> None:
    PASTA.mkdir(exist_ok=True)
    for nome, linhas in DOCUMENTOS.items():
        (PASTA / nome).write_bytes(pdf_de_texto(linhas))
        print(f"gerado: exemplos/provas/{nome}")


if __name__ == "__main__":
    main()
