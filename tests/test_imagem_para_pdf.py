"""Conversão de fotos e prints em PDF."""

import pytest
from PIL import Image

from imagem_para_pdf import ConversaoFalhou, converter, main


def _imagem(caminho, tamanho=(300, 200), modo="RGB", cor="red"):
    Image.new(modo, tamanho, cor).save(caminho)
    return caminho


def test_varias_imagens_viram_um_pdf(tmp_path):
    a = _imagem(tmp_path / "a.png")
    b = _imagem(tmp_path / "b.jpg", cor="blue")
    saida = converter([a, b], tmp_path / "provas" / "p1.pdf")
    dados = saida.read_bytes()
    assert dados.startswith(b"%PDF-")
    assert b"/Count 2" in dados


def test_png_transparente_vira_fundo_branco(tmp_path):
    a = _imagem(tmp_path / "print.png", modo="RGBA", cor=(0, 0, 0, 0))
    saida = converter([a], tmp_path / "p.pdf")
    assert saida.read_bytes().startswith(b"%PDF-")


def test_imagem_grande_e_reduzida(tmp_path):
    a = _imagem(tmp_path / "foto.jpg", tamanho=(6000, 4000))
    pequeno = converter([_imagem(tmp_path / "x.jpg", tamanho=(2000, 1333))], tmp_path / "x.pdf")
    grande = converter([a], tmp_path / "foto.pdf")
    assert grande.stat().st_size < pequeno.stat().st_size * 2


def test_pdf_unico_e_copiado(tmp_path):
    origem = tmp_path / "doc.pdf"
    origem.write_bytes(b"%PDF-1.4 teste")
    saida = converter([origem], tmp_path / "provas" / "p1.pdf")
    assert saida.read_bytes() == origem.read_bytes()


@pytest.mark.parametrize(
    "preparo, mensagem",
    [
        (lambda p: [p / "nao-existe.png"], "não encontrado"),
        (lambda p: [], "Nenhum arquivo"),
        (lambda p: [_texto(p / "falso.png")], "Não consegui abrir"),
    ],
)
def test_erros_claros(tmp_path, preparo, mensagem):
    with pytest.raises(ConversaoFalhou, match=mensagem):
        converter(preparo(tmp_path), tmp_path / "s.pdf")


def _texto(caminho):
    caminho.write_text("não sou imagem")
    return caminho


def test_saida_precisa_ser_pdf(tmp_path):
    with pytest.raises(ConversaoFalhou, match=".pdf"):
        converter([_imagem(tmp_path / "a.png")], tmp_path / "s.png")


def test_misturar_pdf_e_imagem_e_recusado(tmp_path):
    pdf = tmp_path / "d.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    with pytest.raises(ConversaoFalhou, match="Misturar"):
        converter([pdf, _imagem(tmp_path / "a.png")], tmp_path / "s.pdf")


def test_cli(tmp_path, capsys):
    a = _imagem(tmp_path / "a.png")
    assert main([str(a), "--saida", str(tmp_path / "s.pdf")]) == 0
    assert "PDF gerado" in capsys.readouterr().out
    assert main([str(tmp_path / "x.png"), "--saida", str(tmp_path / "s.pdf")]) == 1
