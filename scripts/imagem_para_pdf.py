"""Converte fotos e prints (JPG, PNG, WEBP, HEIC...) em um único PDF, uma imagem por página.

O eproc só aceita PDF. O agente usa este script para transformar o que o usuário mandar
(foto da nota, print da conversa, foto do produto) em provas anexáveis.

Uso:
    python scripts/imagem_para_pdf.py print1.png print2.png --saida casos/<id>/provas/p2-conversa.pdf

- Corrige a rotação de fotos de celular (EXIF).
- Reduz imagens muito grandes (lado maior até 2000 px) para o PDF não ficar pesado.
- Fotos HEIC (iPhone) precisam do pacote opcional `pillow-heif`.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

LADO_MAXIMO = 2000
QUALIDADE_JPEG = 85


class ConversaoFalhou(RuntimeError):
    pass


def _ativar_heic() -> bool:
    try:
        from pillow_heif import register_heif_opener  # type: ignore[import-not-found]
    except ImportError:
        return False
    register_heif_opener()
    return True


def _preparar(caminho: Path) -> Image.Image:
    if caminho.suffix.lower() in {".heic", ".heif"} and not _ativar_heic():
        raise ConversaoFalhou(
            f"{caminho.name} é uma foto HEIC (iPhone). Instale o suporte com: pip install pillow-heif"
        )
    try:
        with Image.open(caminho) as original:
            imagem = ImageOps.exif_transpose(original)
            imagem.load()
    except (UnidentifiedImageError, OSError) as erro:
        raise ConversaoFalhou(f"Não consegui abrir {caminho.name} como imagem: {erro}") from erro

    if imagem.mode in {"RGBA", "LA", "P"}:
        fundo = Image.new("RGB", imagem.size, "white")
        rgba = imagem.convert("RGBA")
        fundo.paste(rgba, mask=rgba.split()[-1])
        imagem = fundo
    elif imagem.mode != "RGB":
        imagem = imagem.convert("RGB")

    imagem.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
    return imagem


def converter(entradas: list[Path], saida: Path) -> Path:
    """Gera `saida` (PDF) com as imagens, na ordem recebida. Um único PDF de entrada é só copiado."""
    if not entradas:
        raise ConversaoFalhou("Nenhum arquivo recebido.")
    faltando = [str(e) for e in entradas if not e.exists()]
    if faltando:
        raise ConversaoFalhou(f"Arquivo(s) não encontrado(s): {', '.join(faltando)}")
    if saida.suffix.lower() != ".pdf":
        raise ConversaoFalhou("O arquivo de saída precisa terminar em .pdf")

    saida.parent.mkdir(parents=True, exist_ok=True)
    pdfs = [e for e in entradas if e.suffix.lower() == ".pdf"]
    if pdfs:
        if len(entradas) == 1:
            shutil.copyfile(entradas[0], saida)
            return saida
        raise ConversaoFalhou("Misturar PDF com imagens não é suportado: converta as imagens separadamente.")

    paginas = [_preparar(e) for e in entradas]
    paginas[0].save(saida, "PDF", save_all=True, append_images=paginas[1:], resolution=150.0,
                    quality=QUALIDADE_JPEG)
    return saida


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Converte imagens em um PDF (uma por página).")
    parser.add_argument("entradas", nargs="+", type=Path, help="imagens, na ordem das páginas")
    parser.add_argument("--saida", required=True, type=Path, help="PDF de saída")
    args = parser.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")
    try:
        caminho = converter(args.entradas, args.saida)
    except ConversaoFalhou as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    print(f"PDF gerado: {caminho} ({len(args.entradas)} página(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
