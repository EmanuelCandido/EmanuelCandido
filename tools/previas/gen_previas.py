"""Gera as imagens de prévia (social preview) dos repositórios fixados: assets/previas/<repo>.png, 1280x640.

É a imagem que aparece quando o link do repositório é compartilhado (LinkedIn, WhatsApp, Discord).
O GitHub não aceita o envio pela API: cada imagem é enviada à mão em Settings > General > Social preview.
Usa as fontes de tools/banner/src e as capturas baixadas por tools/projetos/gen_projetos.py (raw/).

Uso: python tools/previas/gen_previas.py   (precisa de ffmpeg, Pillow e fonttools)
"""
import io
import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "tools" / "projetos"))
import gen_projetos as gp  # noqa: E402  (reaproveita painel, janela, colar e baixar)

SRC = RAIZ / "tools" / "banner" / "src"
SAIDA = RAIZ / "assets" / "previas"
W, H = 1280, 640
M = 80

gp.FONTES.update({
    "paa-rua.png": ("EmanuelCandido/porta-a-porta", "docs/media/impacto-trato.png"),
})

PROJETOS = [
    # repo, nome, frase, etiquetas, captura
    ("ClinicCase", "ClinicCase", "Casos clínicos gerados por IA para professores da saúde.",
     ["Java", "Spring Boot", "PostgreSQL"], ("video", "cliniccase.mp4", 47)),
    ("Sistema-de-barbeiro", "Sistema de barbearia", "Agendamento pelo celular e painel para o dono.",
     ["React", "Firebase"], ("video", "barbearia.mp4", 19.5)),
    ("Jogo_INOVATECH", "Eco City", "Jogo 3D sobre sustentabilidade, no navegador.",
     ["Three.js", "React"], ("video", "eco.mp4", 0.5)),
    ("porta-a-porta", "Porta a Porta", "Roguelite de Halloween para o navegador.",
     ["Phaser", "TypeScript"], ("imagem", "paa-rua.png")),
    ("Local-Drop", "LocalDrop", "Arquivos entre o PC e o celular pelo Wi-Fi.",
     ["Go", "Windows"], ("localdrop",)),
    ("TopNote", "TopNote", "Notas para Windows que abrem por um atalho.",
     ["Tauri", "Rust"], ("video", "topnote.mp4", 9.0)),
]


def fonte_ttf(arquivo, eixos, tamanho):
    f = TTFont(SRC / arquivo)
    if eixos:
        f = instancer.instantiateVariableFont(f, eixos)
    f.flavor = None
    buf = io.BytesIO()
    f.save(buf)
    buf.seek(0)
    return ImageFont.truetype(buf, tamanho)


def quebrar(texto, fonte, largura):
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = f"{atual} {palavra}".strip()
        if fonte.getlength(teste) <= largura:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    linhas.append(atual)
    return linhas


def quadro(arquivo, t):
    png = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(gp.baixar(arquivo)), "-frames:v", "1", "-f", "image2pipe",
         "-vcodec", "png", "-"], check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")


def captura(fundo, spec, caixa):
    x0, y0, cw, ch = caixa
    if spec[0] == "localdrop":
        pc = Image.open(gp.baixar("ld-pc.png"))
        cel = Image.open(gp.baixar("ld-cel-escuro.png"))
        ph = round(ch * 0.62)
        pw = round(ph * pc.width / pc.height)
        h2 = round(ch * 0.80)
        w2 = round(h2 * cel.width / cel.height)
        total = pw + w2 - round(w2 * 0.35)
        x = x0 + (cw - total) // 2
        gp.colar(fundo, gp.janela(pc, pw, ph, round(ph * 0.03)), x, y0 + round(ch * 0.16))
        gp.colar(fundo, gp.janela(cel, w2, h2, round(w2 * 0.09)), x + pw - round(w2 * 0.35), y0 + round(ch * 0.10))
        return
    im = quadro(spec[1], spec[2]) if spec[0] == "video" else Image.open(gp.baixar(spec[1])).convert("RGBA")
    esc = min(cw / im.width, ch / im.height)
    w, h = round(im.width * esc), round(im.height * esc)
    gp.colar(fundo, gp.janela(im, w, h, round(min(w, h) * 0.03)), x0 + (cw - w) // 2, y0 + (ch - h) // 2)


def main():
    titulo = fonte_ttf("archivo.woff2", {"wdth": 112, "wght": 700}, 76)
    frase_f = fonte_ttf("archivo.woff2", {"wdth": 100, "wght": 400}, 32)
    mono = fonte_ttf("fragment-mono.woff2", None, 22)
    SAIDA.mkdir(parents=True, exist_ok=True)
    col = 500                                  # largura da coluna de texto
    for repo, nome, frase, tags, spec in PROJETOS:
        fundo = gp.painel(W, H, passo=58)
        captura(fundo, spec, (M + col + 40, M - 10, W - (M + col + 40) - M + 20, H - 2 * M + 20))
        d = ImageDraw.Draw(fundo)
        d.text((M, M), "emanuel(dev)", font=mono, fill=(140, 140, 140))
        linhas = quebrar(nome, titulo, col)
        frase_l = quebrar(frase, frase_f, col - 20)
        alt_tit = len(linhas) * 80
        alt_frase = len(frase_l) * 44
        y = (H - (alt_tit + 26 + alt_frase)) // 2
        for ln in linhas:
            d.text((M - 4, y), ln, font=titulo, fill=(242, 242, 242))
            y += 80
        y += 26
        for ln in frase_l:
            d.text((M, y), ln, font=frase_f, fill=(163, 163, 163))
            y += 44
        # etiquetas no rodapé, como as do portfólio
        x, yb = M, H - M - 38
        for t in tags:
            lw = mono.getlength(t)
            d.rounded_rectangle((x, yb, x + lw + 28, yb + 38), 10, outline=(255, 255, 255, 60), width=2)
            d.text((x + 14, yb + 7), t, font=mono, fill=(200, 200, 200))
            x += lw + 28 + 12
        fundo = fundo.convert("RGB")             # o GitHub não precisa de transparência aqui
        destino = SAIDA / f"{repo}.png"
        fundo.save(destino, optimize=True)
        if destino.stat().st_size > 950_000:      # limite do GitHub: 1 MB
            destino.unlink()
            destino = SAIDA / f"{repo}.jpg"
            fundo.save(destino, quality=88, optimize=True)
        print(f"{destino.name}: {destino.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
