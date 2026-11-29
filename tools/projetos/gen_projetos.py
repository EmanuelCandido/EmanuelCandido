"""Gera as animações dos projetos do README (assets/projetos/*.webp) e as versões paradas (*-parado.webp).

Cada projeto vira um painel escuro com grade fina, igual ao banner, e o vídeo ou as capturas dentro.
Os vídeos vêm do portfólio (EmanuelCandido/Portifolio, assets/projects) e as capturas, dos repositórios
de cada projeto. Tudo é baixado com o gh para tools/projetos/raw/ (fora do git).

Uso: python tools/projetos/gen_projetos.py [nome ...]   (precisa de gh, ffmpeg e Pillow)
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
RAW = AQUI / "raw"
SAIDA = AQUI.parent.parent / "assets" / "projetos"
FPS = 12

FONTES = {
    "cliniccase.mp4": ("EmanuelCandido/Portifolio", "assets/projects/cliniccase.mp4"),
    "barbearia.mp4": ("EmanuelCandido/Portifolio", "assets/projects/barbearia.mp4"),
    "eco.mp4": ("EmanuelCandido/Portifolio", "assets/projects/eco.mp4"),
    "topnote.mp4": ("EmanuelCandido/Portifolio", "assets/projects/topnote.mp4"),
    "paa-titulo.png": ("EmanuelCandido/porta-a-porta", "docs/media/titulo-itch.png"),
    "paa-rua.png": ("EmanuelCandido/porta-a-porta", "docs/media/impacto-trato.png"),
    "paa-chefe.png": ("EmanuelCandido/porta-a-porta", "docs/media/chefe-sindico.png"),
    "paa-campainha.png": ("EmanuelCandido/porta-a-porta", "docs/media/campainha-minijogo.png"),
    "ld-pc-qr.png": ("EmanuelCandido/Local-Drop", "docs/images/windows-primeiro-uso.png"),
    "ld-pc.png": ("EmanuelCandido/Local-Drop", "docs/images/windows-inicio.png"),
    "ld-cel-escuro.png": ("EmanuelCandido/Local-Drop", "docs/images/celular-escuro.png"),
    "ld-cel-claro.png": ("EmanuelCandido/Local-Drop", "docs/images/celular-claro.png"),
    "mv-destaque.png": ("EmanuelCandido/MyVitory", "docs/play/destaque-1024x500.png"),
}


def baixar(nome):
    destino = RAW / nome
    if not destino.exists():
        repo, caminho = FONTES[nome]
        RAW.mkdir(parents=True, exist_ok=True)
        dados = subprocess.run(
            ["gh", "api", f"repos/{repo}/contents/{caminho}", "-H", "Accept: application/vnd.github.raw"],
            check=True, capture_output=True,
        ).stdout
        destino.write_bytes(dados)
    return destino


# ---------- peças do painel ----------

def cantos(tam, raio):
    m = Image.new("L", tam, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, tam[0] - 1, tam[1] - 1), raio, fill=255)
    return m


def painel(w, h, passo=None):
    """Fundo do estúdio: #0a0a0a, grade fina que some nas bordas, contorno claro e cantos arredondados."""
    passo = passo or round(h / 11)
    fundo = Image.new("RGBA", (w, h), (10, 10, 10, 255))
    grade = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(grade)
    lw = max(1, round(h / 400))
    for x in range(passo // 2, w, passo):
        d.line((x, 0, x, h), fill=255, width=lw)
    for y in range(passo // 2, h, passo):
        d.line((0, y, w, y), fill=255, width=lw)
    # some do centro para as bordas
    sumir = Image.radial_gradient("L").resize((w, h)).point(lambda v: 255 - v)
    grade = ImageChops.multiply(grade, sumir).point(lambda v: v * 0.07)
    branco = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    branco.putalpha(grade)
    fundo = Image.alpha_composite(fundo, branco)
    raio = round(h * 0.05)
    contorno = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(contorno).rounded_rectangle((1, 1, w - 2, h - 2), raio, outline=(255, 255, 255, 31), width=max(2, lw + 1))
    fundo = Image.alpha_composite(fundo, contorno)
    fundo.putalpha(ImageChops.multiply(fundo.getchannel("A"), cantos((w, h), raio)))
    return fundo


def janela(im, w, h, raio):
    """Imagem redimensionada, com cantos arredondados e contorno fino."""
    im = im.convert("RGBA").resize((w, h), Image.LANCZOS)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), cantos((w, h), raio)))
    borda = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(borda).rounded_rectangle((0, 0, w - 1, h - 1), raio, outline=(255, 255, 255, 40), width=1)
    return Image.alpha_composite(im, borda)


def colar(fundo, peca, x, y, sombra=True):
    if sombra:
        pad = round(peca.height * 0.08)
        s = Image.new("RGBA", (peca.width + 2 * pad, peca.height + 2 * pad), (0, 0, 0, 0))
        a = Image.new("L", s.size, 0)
        a.paste(peca.getchannel("A"), (pad, pad + round(pad * 0.4)))
        a = a.filter(ImageFilter.GaussianBlur(pad / 2)).point(lambda v: int(v * 0.7))
        s.putalpha(a)
        fundo.alpha_composite(s, (x - pad, y - pad))
    fundo.alpha_composite(peca, (x, y))


# ---------- quadros ----------

def quadros_video(arquivo, inicio, dur, vel, w, h, recorte=None):
    tmp = Path(tempfile.mkdtemp())
    filtros = []
    if recorte:
        filtros.append(f"crop={recorte}")
    filtros += [f"setpts=PTS/{vel}", f"fps={FPS}", f"scale={w}:{h}:flags=lanczos"]
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", str(inicio), "-t", str(dur), "-i", str(arquivo),
         "-vf", ",".join(filtros), str(tmp / "q%04d.png")],
        check=True,
    )
    qs = [Image.open(p).convert("RGBA") for p in sorted(tmp.glob("q*.png"))]
    shutil.rmtree(tmp)
    return qs


def emendar(qs, n=4):
    """Os últimos quadros se fundem com o primeiro, para a volta do loop não dar salto."""
    for i in range(n):
        t = (i + 1) / (n + 1)
        qs[-n + i] = Image.blend(qs[-n + i], qs[0], t)
    return qs


def salvar(nome, quadros, duracoes, parado, q=62):
    SAIDA.mkdir(parents=True, exist_ok=True)
    anim = SAIDA / f"{nome}.webp"
    quadros[0].save(anim, save_all=True, append_images=quadros[1:], duration=duracoes, loop=0,
                    quality=q, method=6, minimize_size=True)
    parado.save(SAIDA / f"{nome}-parado.webp", quality=80, method=6)
    print(f"{nome}: {len(quadros)} quadros, {anim.stat().st_size/1024:.0f} KB")


# ---------- projetos ----------

GW, GH = 720, 450          # cartões da grade (16:10)


def cartao_video(nome, arquivo, inicio, dur, vel, quadrado=True, indice_parado=None, q=62):
    fundo = painel(GW, GH)
    if quadrado:
        lado = round(GH * 0.82)
        w, h = lado, lado
    else:
        w = round(GW * 0.86)
        h = round(w * 9 / 16)
    qs = quadros_video(baixar(arquivo), inicio, dur, vel, w, h)
    raio = round(h * 0.035)
    x, y = (GW - w) // 2, (GH - h) // 2
    saida = []
    for qd in qs:
        f = fundo.copy()
        colar(f, janela(qd, w, h, raio), x, y)
        saida.append(f)
    saida = emendar(saida)
    parado = saida[indice_parado if indice_parado is not None else len(saida) // 2]
    salvar(nome, saida, [round(1000 / FPS)] * len(saida), parado, q)


def apresentacao(nome, cenas, segurar=1700, fundir=6, q=70):
    """Cenas paradas que se fundem uma na outra; quadros repetidos viram um só com duração longa."""
    saida, dur = [], []
    for i, cena in enumerate(cenas):
        prox = cenas[(i + 1) % len(cenas)]
        saida.append(cena)
        dur.append(segurar)
        for k in range(1, fundir + 1):
            saida.append(Image.blend(cena, prox, k / (fundir + 1)))
            dur.append(60)
    salvar(nome, saida, dur, cenas[0], q)


def cena_16x9(arquivo):
    fundo = painel(GW, GH)
    w = round(GW * 0.86)
    h = round(w * 9 / 16)
    colar(fundo, janela(Image.open(baixar(arquivo)), w, h, round(h * 0.035)), (GW - w) // 2, (GH - h) // 2)
    return fundo


def cena_localdrop(pc, cel):
    fundo = painel(GW, GH)
    pc_im = Image.open(baixar(pc))
    ph = round(GH * 0.70)
    pw = round(ph * pc_im.width / pc_im.height)
    cel_im = Image.open(baixar(cel))
    ch = round(GH * 0.80)
    cw = round(ch * cel_im.width / cel_im.height)
    total = pw + cw - round(cw * 0.35)
    x0 = (GW - total) // 2
    colar(fundo, janela(pc_im, pw, ph, round(ph * 0.03)), x0, round(GH * 0.12))
    colar(fundo, janela(cel_im, cw, ch, round(cw * 0.09)), x0 + pw - round(cw * 0.35), round(GH * 0.10))
    return fundo


def myvitory():
    fundo = painel(GW, GH)
    im = Image.open(baixar("mv-destaque.png"))
    w = round(GW * 0.86)
    h = round(w * im.height / im.width)
    colar(fundo, janela(im, w, h, round(h * 0.04)), (GW - w) // 2, (GH - h) // 2)
    SAIDA.mkdir(parents=True, exist_ok=True)
    fundo.save(SAIDA / "myvitory.webp", quality=82, method=6)
    print(f"myvitory: imagem parada, {(SAIDA / 'myvitory.webp').stat().st_size/1024:.0f} KB")


def cliniccase():
    """Destaque: à esquerda o professor preenche o caso, à direita a IA gera e mostra o resultado."""
    W, H = 1200, 480
    fundo = painel(W, H, passo=44)
    lado = round(H * 0.80)
    vel, dur = 2.0, 12.0
    esq = quadros_video(baixar("cliniccase.mp4"), 5, dur, vel, lado, lado)
    dir_ = quadros_video(baixar("cliniccase.mp4"), 38, dur, vel, lado, lado)
    n = min(len(esq), len(dir_))
    vao = round(W * 0.10)
    x1 = (W - 2 * lado - vao) // 2
    x2 = x1 + lado + vao
    y = (H - lado) // 2
    raio = round(lado * 0.03)
    # seta fina entre os dois vídeos
    seta = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(seta)
    cx, cy = W // 2, H // 2
    meia = round(vao * 0.28)
    cor = (107, 107, 107, 255)
    d.line((cx - meia, cy, cx + meia, cy), fill=cor, width=3)
    d.line((cx + meia - 12, cy - 12, cx + meia, cy), fill=cor, width=3)
    d.line((cx + meia - 12, cy + 12, cx + meia, cy), fill=cor, width=3)
    fundo = Image.alpha_composite(fundo, seta)
    saida = []
    for i in range(n):
        f = fundo.copy()
        colar(f, janela(esq[i], lado, lado, raio), x1, y)
        colar(f, janela(dir_[i], lado, lado, raio), x2, y)
        saida.append(f)
    saida = emendar(saida)
    salvar("cliniccase", saida, [round(1000 / FPS)] * len(saida), saida[round(n * 0.75)], q=58)


TAREFAS = {
    "cliniccase": cliniccase,
    "barbearia": lambda: cartao_video("barbearia", "barbearia.mp4", 0, 21.3, 3.5, indice_parado=-8),
    "eco-city": lambda: cartao_video("eco-city", "eco.mp4", 9.5, 8.3, 1.4),
    "topnote": lambda: cartao_video("topnote", "topnote.mp4", 5.0, 8.0, 1.35, quadrado=False),
    "porta-a-porta": lambda: apresentacao("porta-a-porta", [cena_16x9(f"paa-{n}.png") for n in ("titulo", "rua", "chefe", "campainha")]),
    "localdrop": lambda: apresentacao("localdrop", [cena_localdrop("ld-pc-qr.png", "ld-cel-escuro.png"), cena_localdrop("ld-pc.png", "ld-cel-claro.png")], segurar=2200),
    "myvitory": myvitory,
}

if __name__ == "__main__":
    for nome in sys.argv[1:] or TAREFAS:
        TAREFAS[nome]()
