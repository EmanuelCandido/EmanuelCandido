"""Gera assets/banner.svg: o crachá do portfólio balançando na mão, ao lado do título.

As imagens e as fontes em src/ vêm do portfólio (EmanuelCandido/Portifolio, assets/images e assets/fonts).
Um SVG usado como imagem no README não carrega nada de fora, então tudo vai embutido em base64.

Uso: python tools/banner/gen_banner.py   (precisa de fonttools, brotli e Pillow)
"""
import base64
import io
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageEnhance, ImageFilter

AQUI = Path(__file__).resolve().parent
SRC = AQUI / "src"
SAIDA = AQUI.parent.parent / "assets" / "banner.svg"

# Medidas do crachá iguais às do portfólio (css/style.css), em "c" = 1% da largura do conjunto.
C = 3.0
W, H = 1600, 700           # viewBox do banner
PX, PY = 410, 150          # pivô: onde o cordão sai do punho

TITULO = [("Backend", "#f2f2f2"), ("com Java", "#f2f2f2"), ("e Spring Boot.", "#6b6b6b")]


def b64(dados: bytes) -> str:
    return base64.b64encode(dados).decode("ascii")


def fonte(wdth, wght, texto):
    f = TTFont(SRC / "archivo.woff2")
    f = instancer.instantiateVariableFont(f, {"wdth": wdth, "wght": wght})
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    sub = subset.Subsetter(opts)
    sub.populate(text=texto)
    sub.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    return buf.getvalue()


def webp(im: Image.Image, q=82) -> bytes:
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=q, method=6)
    return buf.getvalue()


def recorte_com_brilho(px_largura):
    """Foto recortada em preto e branco com o contorno de luz do portfólio, já pronta (sem filtro no SVG)."""
    im = Image.open(SRC / "emanuel-recorte.webp").convert("RGBA")
    rgb = im.convert("L").convert("RGB")
    rgb = ImageEnhance.Contrast(rgb).enhance(1.08)
    rgb = ImageEnhance.Brightness(rgb).enhance(1.02)
    foto = Image.merge("RGBA", (*rgb.split(), im.getchannel("A")))
    escala = px_largura / im.width
    foto = foto.resize((px_largura, round(im.height * escala)), Image.LANCZOS)
    # contorno de luz: alfa desfocado em branco (0,3c a 95% e 2,4c a 16%), atrás da foto
    pad = 24
    tela = Image.new("RGBA", (foto.width + 2 * pad, foto.height + 2 * pad), (0, 0, 0, 0))
    alfa = Image.new("L", tela.size, 0)
    alfa.paste(foto.getchannel("A"), (pad, pad))
    px_por_c = px_largura / 92
    for raio, forca in ((0.3 * px_por_c, 0.95), (2.4 * px_por_c, 0.16)):
        a = alfa.filter(ImageFilter.GaussianBlur(raio)).point(lambda v, f=forca: int(v * f))
        luz = Image.new("RGBA", tela.size, (255, 255, 255, 0))
        luz.putalpha(a)
        tela = Image.alpha_composite(tela, luz)
    tela.alpha_composite(foto, (pad, pad))
    return tela, pad, escala


def main():
    c = C
    # --- fontes (subconjunto só com as letras usadas) ---
    larga = fonte(112, 700, "".join(t for t, _ in TITULO) + "devEmanuelCândido")
    normal = fonte(100, (400, 700), "ENGENHEIRO DESOFTWAREemanuel(dev)")

    # --- geometria do conjunto (mesma lógica do .badge-rig do portfólio) ---
    lh_w = 193.6 * c                         # largura da parte original de 1536 px da mão
    mao_w = lh_w * 0.6771                    # lanyard-hand-sm (1040 px) = 0,6771 da original
    mao_h = mao_w * 1024 / 1040
    mao_x = PX - lh_w * 0.5934
    mao_y = PY - lh_w * 0.6667 * 0.502
    corda_w, corda_h = 7.06 * c, 32 * c
    corda_y = PY - 3 * c
    fecho_w = 12 * c
    fecho_h = fecho_w * 252 / 102
    fecho_y = corda_y + corda_h - 0.6 * c
    cracha_w = 78 * c
    cracha_h = cracha_w / 0.64
    cracha_x = PX - cracha_w / 2
    cracha_y = fecho_y + fecho_h - 10.25 * c
    raio = 4.5 * c

    # --- imagens (tamanho de tela retina para a largura de ~830 px do README) ---
    escala_px = 1.1                          # px de imagem por unidade do viewBox
    mao = Image.open(SRC / "lanyard-hand-sm.webp").convert("RGBA")
    corte = (0, 190, mao.width, 625)         # tira o vazio de cima e de baixo
    mao = mao.crop(corte)
    mao_y_corte = mao_y + mao_h * corte[1] / 1024
    mao_h_corte = mao_h * (corte[3] - corte[1]) / 1024
    mao = mao.resize((round(mao_w * escala_px), round(mao_h_corte * escala_px)), Image.LANCZOS)
    manga = Image.open(SRC / "lanyard-sleeve.webp").convert("RGBA").crop((0, 190, 4, 625))
    corda = Image.open(SRC / "lanyard-strap.webp").convert("RGBA").resize((44, 200), Image.LANCZOS)
    fecho = Image.open(SRC / "lanyard-clasp.webp").convert("RGBA")
    fecho = fecho.resize((round(fecho_w * 2), round(fecho_h * 2)), Image.LANCZOS)
    foto, pad, esc_foto = recorte_com_brilho(round(92 * c * escala_px))
    foto_w = 92 * c
    foto_h = foto_w * 750 / 540
    pad_u = pad / (escala_px)               # padding da foto em unidades

    # --- posições internas do crachá (relativas ao canto do cartão) ---
    foto_x = cracha_w + 9 * c - foto_w
    foto_y = cracha_h + 5 * c - foto_h
    base = cracha_h - 6.5 * c
    linha_y = base - 6.16 * c - 3.3 * c - 2.4 * c
    dir_x = cracha_w - 6 * c

    ilhos_cy = 4.5 * c + 2.75 * c
    sombra = f'<filter id="sombra" x="-40%" y="-20%" width="180%" height="160%"><feDropShadow dx="0" dy="{6*c:.1f}" stdDeviation="{5*c:.1f}" flood-color="#000" flood-opacity=".85"/></filter>'
    sombra_fecho = f'<filter id="sfecho" x="-50%" y="-20%" width="200%" height="150%"><feDropShadow dx="0" dy="{0.8*c:.1f}" stdDeviation="{0.5*c:.1f}" flood-color="#000" flood-opacity=".6"/></filter>'

    # título à direita, centralizado na altura
    t_tam = 106
    t_x = 780
    t_lh = t_tam * 1.0
    bloco = t_lh * len(TITULO)
    t_base0 = (H - bloco) / 2 + t_tam * 0.82
    titulo = "".join(
        f'<text x="{t_x}" y="{t_base0 + i*t_lh:.1f}" fill="{cor}">{t}</text>'
        for i, (t, cor) in enumerate(TITULO)
    )

    # balanço: cada quadro-chave é um extremo do pêndulo; a amplitude cai até o balanço contínuo
    ang = [7, -5, 3.4, -2.4, 1.9, -1.6]
    passos = len(ang) - 1
    entrada = " ".join(f"{i*100/passos:.0f}%{{transform:rotate({a}deg)}}" for i, a in enumerate(ang))
    dur_entrada = 1.0 * passos

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="titulo">
<title id="titulo">Backend com Java e Spring Boot. Crachá de Emanuel Cândido, Engenheiro de Software, balançando na mão.</title>
<style>
@font-face{{font-family:"AW";src:url(data:font/woff2;base64,{b64(larga)}) format("woff2");font-weight:700}}
@font-face{{font-family:"AN";src:url(data:font/woff2;base64,{b64(normal)}) format("woff2");font-weight:400 700}}
.t{{font-family:"AW";font-weight:700;font-size:{t_tam}px;letter-spacing:-.04em}}
.balanco{{transform-box:view-box;transform-origin:{PX}px {PY}px;animation:entrada {dur_entrada:.1f}s ease-in-out both,balanco 1.4s {dur_entrada:.1f}s ease-in-out infinite alternate}}
@keyframes entrada{{{entrada}}}
@keyframes balanco{{from{{transform:rotate(-1.6deg)}}to{{transform:rotate(1.6deg)}}}}
@media (prefers-reduced-motion:reduce){{.balanco{{animation:none}}}}
</style>
<defs>
<clipPath id="moldura"><rect width="{W}" height="{H}" rx="40"/></clipPath>
<clipPath id="cartao"><rect width="{cracha_w:.1f}" height="{cracha_h:.1f}" rx="{raio:.1f}"/></clipPath>
<pattern id="grade" width="88" height="88" patternUnits="userSpaceOnUse" x="{PX % 88}" y="{PY % 88}"><path d="M88 0V88M0 88H88" fill="none" stroke="#fff" stroke-opacity=".07" stroke-width="2"/></pattern>
<radialGradient id="fade" cx="35%" cy="45%" r="75%"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<mask id="mfade"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
<linearGradient id="fundoCartao" x1="0.25" y1="0" x2="0.75" y2="1"><stop offset="0" stop-color="#1a1a1a"/><stop offset=".6" stop-color="#0d0d0d"/><stop offset="1" stop-color="#0b0b0b"/></linearGradient>
<radialGradient id="luzCartao" cx=".75" cy=".3" r=".7" gradientTransform="translate(.75 .3) scale(1.2 .7) translate(-.75 -.3)"><stop offset="0" stop-color="#fff" stop-opacity=".07"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/></radialGradient>
<radialGradient id="ilhos"><stop offset=".42" stop-color="#030303"/><stop offset=".44" stop-color="#8d8d8d"/><stop offset=".52" stop-color="#e2e2e2"/><stop offset=".62" stop-color="#6a6a6a"/><stop offset=".70" stop-color="#2a2a2a"/><stop offset=".72" stop-color="#2a2a2a" stop-opacity="0"/></radialGradient>
{sombra}{sombra_fecho}
</defs>
<g clip-path="url(#moldura)">
<rect width="{W}" height="{H}" fill="#0a0a0a"/>
<rect width="{W}" height="{H}" fill="url(#grade)" mask="url(#mfade)"/>
<g class="balanco">
<image href="data:image/webp;base64,{b64(webp(corda))}" x="{PX - corda_w/2:.1f}" y="{corda_y:.1f}" width="{corda_w:.1f}" height="{corda_h:.1f}" preserveAspectRatio="none"/>
<rect x="{PX - corda_w/2:.1f}" y="{corda_y:.1f}" width="{corda_w:.1f}" height="{corda_h:.1f}" fill="#fff" fill-opacity=".06"/>
<text transform="translate({PX:.1f} {corda_y + corda_h*0.58:.1f}) rotate(-90)" text-anchor="middle" dominant-baseline="central" font-family="AN" font-weight="600" font-size="{3.5*c:.1f}" letter-spacing=".02em" fill="#fff" fill-opacity=".9">emanuel(dev)</text>
<g transform="translate({cracha_x:.1f} {cracha_y:.1f})">
<g filter="url(#sombra)"><rect width="{cracha_w:.1f}" height="{cracha_h:.1f}" rx="{raio:.1f}" fill="#0d0d0d"/></g>
<g clip-path="url(#cartao)">
<rect width="{cracha_w:.1f}" height="{cracha_h:.1f}" fill="url(#fundoCartao)"/>
<rect width="{cracha_w:.1f}" height="{cracha_h:.1f}" fill="url(#luzCartao)"/>
<text transform="translate({12*c:.1f} {cracha_h*0.54:.1f}) rotate(-90)" text-anchor="middle" dominant-baseline="central" font-family="AW" font-weight="700" font-size="{58*c:.1f}" letter-spacing="-.06em" fill="#ececec">dev</text>
<image href="data:image/webp;base64,{b64(webp(foto, 84))}" x="{foto_x - pad_u:.1f}" y="{foto_y - pad_u:.1f}" width="{foto.width/escala_px:.1f}" height="{foto.height/escala_px:.1f}"/>
<path d="M{0.30*cracha_w:.1f} {cracha_h+1:.1f}V{0.80*cracha_h:.1f}L{0.50*cracha_w:.1f} {0.67*cracha_h:.1f}H{cracha_w+1:.1f}V{cracha_h+1:.1f}Z" fill="#0b0b0b"/>
<path d="M{0.30*cracha_w:.1f} {cracha_h+1:.1f}V{0.80*cracha_h:.1f}L{0.50*cracha_w:.1f} {0.67*cracha_h:.1f}H{cracha_w+1:.1f}" fill="none" stroke="#fff" stroke-opacity=".85" stroke-width="1.6"/>
<g text-anchor="end">
<text x="{dir_x:.1f}" y="{linha_y - 2.4*c - 1.6*c - 7.55*c:.1f}" font-family="AW" font-weight="700" font-size="{7.4*c:.1f}" letter-spacing="-.035em" fill="#fff">Emanuel</text>
<text x="{dir_x:.1f}" y="{linha_y - 2.4*c - 1.6*c:.1f}" font-family="AW" font-weight="700" font-size="{7.4*c:.1f}" letter-spacing="-.035em" fill="#9b9b9b">Cândido</text>
<path d="M{dir_x - 36*c:.1f} {linha_y:.1f}H{dir_x:.1f}" stroke="#fff" stroke-opacity=".55" stroke-width="1.4"/>
<text x="{dir_x:.1f}" y="{linha_y + 2.4*c + 2.6*c:.1f}" font-family="AN" font-weight="400" font-size="{3*c:.1f}" letter-spacing=".06em" fill="#fff" fill-opacity=".85">ENGENHEIRO DE</text>
<text x="{dir_x:.1f}" y="{base - 1.2*c:.1f}" font-family="AN" font-weight="700" font-size="{5.6*c:.1f}" letter-spacing=".01em" fill="#fff">SOFTWARE</text>
</g>
<rect x=".7" y=".7" width="{cracha_w-1.4:.1f}" height="{cracha_h-1.4:.1f}" rx="{raio-0.7:.1f}" fill="none" stroke="#fff" stroke-opacity=".08" stroke-width="1.4"/>
</g>
<circle cx="{cracha_w/2:.1f}" cy="{ilhos_cy:.1f}" r="{2.75*c/0.72:.1f}" fill="url(#ilhos)"/>
</g>
<image href="data:image/webp;base64,{b64(webp(fecho, 85))}" x="{PX - fecho_w/2:.1f}" y="{fecho_y:.1f}" width="{fecho_w:.1f}" height="{fecho_h:.1f}" filter="url(#sfecho)"/>
</g>
<image href="data:image/webp;base64,{b64(webp(manga, 90))}" x="-2" y="{mao_y_corte:.1f}" width="{mao_x + 4:.1f}" height="{mao_h_corte:.1f}" preserveAspectRatio="none"/>
<image href="data:image/webp;base64,{b64(webp(mao, 84))}" x="{mao_x:.1f}" y="{mao_y_corte:.1f}" width="{mao_w:.1f}" height="{mao_h_corte:.1f}"/>
<g class="t">{titulo}</g>
</g>
<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="39.5" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="1.5"/>
</svg>
'''
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(svg, encoding="utf-8")
    print(f"{SAIDA} {len(svg.encode())/1024:.0f} KB · crachá de {cracha_y:.0f} a {cracha_y + cracha_h:.0f}, mão a partir de {mao_y_corte:.0f}")


if __name__ == "__main__":
    main()
