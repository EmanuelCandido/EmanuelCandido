"""Gera assets/atividade.svg: contribuições do último ano, dias ativos, maior sequência e colunas por mês.

Roda toda semana pelo workflow .github/workflows/atividade.yml. Se a API falhar, o script para antes de
gravar e o SVG da semana anterior continua no lugar.

Uso local: python tools/atividade/gen_atividade.py   (usa GITHUB_TOKEN ou o login do gh; precisa de fonttools e brotli)
"""
import base64
import datetime as dt
import io
import json
import os
import subprocess
import sys
import urllib.request
from collections import OrderedDict
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

RAIZ = Path(__file__).resolve().parents[2]
FONTES = RAIZ / "tools" / "banner" / "src"
SAIDA = RAIZ / "assets" / "atividade.svg"
USUARIO = "EmanuelCandido"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

CONSULTA = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def token():
    if os.environ.get("GITHUB_TOKEN"):
        return os.environ["GITHUB_TOKEN"]
    return subprocess.run(["gh", "auth", "token"], check=True, capture_output=True, text=True).stdout.strip()


def buscar():
    corpo = json.dumps({"query": CONSULTA, "variables": {"login": USUARIO}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=corpo, headers={
        "Authorization": f"bearer {token()}", "Content-Type": "application/json", "User-Agent": "perfil-atividade",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        dados = json.load(r)
    if "errors" in dados:
        sys.exit(f"Erro da API: {dados['errors']}")
    return dados["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def numero(n):
    return f"{n:,}".replace(",", ".")


def resumir(cal):
    dias = [(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    dias.sort()
    ativos = sum(1 for _, c in dias if c > 0)
    maior = atual = 0
    for _, c in dias:
        atual = atual + 1 if c > 0 else 0
        maior = max(maior, atual)
    # últimos 12 meses, terminando no mês do último dia do calendário
    ultimo = dias[-1][0]
    meses = OrderedDict()
    a, m = ultimo.year, ultimo.month
    for _ in range(12):
        meses[(a, m)] = 0
        a, m = (a, m - 1) if m > 1 else (a - 1, 12)
    meses = OrderedDict(reversed(list(meses.items())))
    for d, c in dias:
        if (d.year, d.month) in meses:
            meses[(d.year, d.month)] += c
    return {"total": cal["totalContributions"], "ativos": ativos, "maior": maior, "meses": meses}


def fonte(arquivo, eixos, texto):
    f = TTFont(FONTES / arquivo)
    if eixos:
        f = instancer.instantiateVariableFont(f, eixos)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern"]
    sub = subset.Subsetter(opts)
    sub.populate(text=texto)
    sub.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def desenhar(r):
    W, H = 1600, 640
    M = 88                                   # margem interna
    meses = list(r["meses"].items())
    valores = [v for _, v in meses]
    maximo = max(valores) or 1
    i_max = valores.index(maximo)
    i_ult = len(valores) - 1

    # números do topo
    stats = [
        (numero(r["total"]), "contribuições no último ano", "contribuições"),
        (numero(r["ativos"]), "dias com contribuição", "dias ativos"),
        (f'{r["maior"]} {"dia" if r["maior"] == 1 else "dias"}', "maior sequência", "maior sequência"),
    ]
    col = (W - 2 * M) / 3
    topo = "".join(
        f'<g class="stat" style="animation-delay:{i*120}ms">'
        f'<text class="valor" x="{M + i*col:.0f}" y="168">{v}</text>'
        f'<text class="rotulo longo" x="{M + i*col:.0f}" y="222">{t}</text>'
        f'<text class="rotulo breve" x="{M + i*col:.0f}" y="236">{b}</text></g>'
        for i, (v, t, b) in enumerate(stats)
    )

    # colunas por mês
    base = 548
    alt_max = 222
    slot = (W - 2 * M) / len(meses)
    larg = 46
    raio = 8
    barras, rotulos, valores_txt = [], [], []
    for i, ((ano, mes), v) in enumerate(meses):
        cx = M + slot * i + slot / 2
        x = cx - larg / 2
        h = alt_max * v / maximo
        classe = "barra atual" if i == i_ult else "barra"
        atraso = 300 + i * 55
        if v > 0:
            hh = max(h, raio)
            d = (f"M{x:.1f} {base}V{base - hh + raio:.1f}Q{x:.1f} {base - hh:.1f} {x + raio:.1f} {base - hh:.1f}"
                 f"H{x + larg - raio:.1f}Q{x + larg:.1f} {base - hh:.1f} {x + larg:.1f} {base - hh + raio:.1f}V{base}Z")
            barras.append(f'<path class="{classe}" style="animation-delay:{atraso}ms" d="{d}"/>')
        mes_txt = MESES[mes - 1]
        rotulos.append(f'<text class="mes{" pular" if i % 3 else ""}" x="{cx:.1f}" y="{base + 44}">{mes_txt}</text>')
        if i == 0 or mes == 1:
            rotulos.append(f'<text class="ano{" pular" if i % 3 else ""}" x="{cx:.1f}" y="{base + 80}">{ano}</text>')
        if i in (i_max, i_ult) and v > 0:
            valores_txt.append(
                f'<text class="topo-barra{" atual" if i == i_ult else ""}" style="animation-delay:{atraso + 500}ms" '
                f'x="{cx:.1f}" y="{base - h - 18:.1f}">{numero(v)}</text>')

    texto_larga = "".join(s[0] for s in stats) + "".join(numero(v) for v in valores) + "dias0123456789."
    texto_normal = "".join(s[1] + s[2] for s in stats)
    texto_mono = "".join(MESES) + "0123456789"
    aw = fonte("archivo.woff2", {"wdth": 112, "wght": 700}, texto_larga)
    an = fonte("archivo.woff2", {"wdth": 100, "wght": 400}, texto_normal)
    fm = fonte("fragment-mono.woff2", None, texto_mono)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">
<title id="t">Atividade no GitHub no último ano: {numero(r["total"])} contribuições em {r["ativos"]} dias, maior sequência de {r["maior"]} dias. Por mês: {", ".join(f"{MESES[m-1]} {v}" for (a, m), v in meses)}.</title>
<style>
@font-face{{font-family:"AW";src:url(data:font/woff2;base64,{aw}) format("woff2")}}
@font-face{{font-family:"AN";src:url(data:font/woff2;base64,{an}) format("woff2")}}
@font-face{{font-family:"FM";src:url(data:font/woff2;base64,{fm}) format("woff2")}}
.valor{{font-family:"AW";font-weight:700;font-size:96px;letter-spacing:-.04em;fill:#f2f2f2}}
.rotulo{{font-family:"AN";font-size:30px;fill:#a3a3a3}}.breve{{display:none}}
.mes,.ano{{font-family:"FM";font-size:26px;text-anchor:middle}}
.mes{{fill:#8c8c8c}}.ano{{fill:#6b6b6b;font-size:22px}}
.topo-barra{{font-family:"AW";font-weight:700;font-size:30px;text-anchor:middle;fill:#a3a3a3}}
.topo-barra.atual{{fill:#f2f2f2}}
.barra{{fill:#4d4d4d}}.barra.atual{{fill:#f2f2f2}}
.barra{{transform-box:fill-box;transform-origin:50% 100%;animation:crescer .9s cubic-bezier(.22,1,.36,1) both}}
.stat,.topo-barra{{animation:surgir .6s ease-out both}}
@keyframes crescer{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
@keyframes surgir{{from{{opacity:0}}to{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.barra,.stat,.topo-barra{{animation:none}}}}
@media (max-width:560px){{
.rotulo{{font-size:46px}}.valor{{font-size:116px}}
.mes{{font-size:44px}}.ano{{font-size:36px}}.topo-barra{{font-size:46px}}
.pular,.longo{{display:none}}.breve{{display:inline}}
}}
</style>
<defs><clipPath id="moldura"><rect width="{W}" height="{H}" rx="40"/></clipPath></defs>
<g clip-path="url(#moldura)">
<rect width="{W}" height="{H}" fill="#0a0a0a"/>
{topo}
<path d="M{M} {base}H{W - M}" stroke="#fff" stroke-opacity=".12" stroke-width="2"/>
{"".join(barras)}
{"".join(valores_txt)}
{"".join(rotulos)}
</g>
<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="39.5" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="1.5"/>
</svg>
'''


def main():
    r = resumir(buscar())
    svg = desenhar(r)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(svg, encoding="utf-8")
    print(f"{SAIDA.name}: {r['total']} contribuições, {r['ativos']} dias ativos, maior sequência {r['maior']}, "
          f"{len(svg.encode())/1024:.0f} KB")


if __name__ == "__main__":
    main()
