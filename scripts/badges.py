"""Gera os botões das redes sociais (assets/badge-*.svg).

Cada botão é um retângulo de cantos retos, na cor indicada, com o símbolo do
aplicativo em branco à esquerda e o nome em letras minúsculas espaçadas. Os símbolos vêm da biblioteca
Simple Icons (versão 11, que ainda inclui o LinkedIn).
"""
import os
import re
import sys
import urllib.request

ICONS_URL = "https://cdn.jsdelivr.net/npm/simple-icons@11/icons/{slug}.svg"

# (arquivo, símbolo na Simple Icons, texto do botão, cor de fundo)
BADGES = [
    ("github", "github", "github", "#000000"),
    ("linkedin", "linkedin", "linkedin", "#0A66C2"),
    ("gmail", "gmail", "gmail", "#000000"),
]

# Mesmas medidas dos botões "for-the-badge" do shields.io
H = 28            # altura do botão
ICON = 14         # tamanho do símbolo
LEFT = 9          # margem à esquerda do símbolo
GAP = 9           # espaço entre símbolo e texto
RIGHT = 12        # margem à direita do texto
SPACING = 1.25    # espaço extra entre letras

# largura de cada letra em Verdana negrito 10px
VERDANA_BOLD = {
    "a": 6.68, "b": 6.99, "c": 5.88, "d": 6.99, "e": 6.64, "f": 4.25, "g": 6.99,
    "h": 7.12, "i": 3.42, "j": 4.03, "k": 6.71, "l": 3.42, "m": 10.67, "n": 7.12,
    "o": 6.87, "p": 6.99, "q": 6.99, "r": 4.97, "s": 5.93, "t": 4.82, "u": 7.12,
    "v": 6.50, "w": 9.79, "x": 6.69, "y": 6.50, "z": 5.97,
}


def icon_path(slug):
    if os.environ.get("SAMPLE_ICON"):                 # só para testes locais
        return os.environ["SAMPLE_ICON"]
    req = urllib.request.Request(ICONS_URL.format(slug=slug), headers={"User-Agent": "badges-action"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        svg = resp.read().decode()
    m = re.search(r'<path[^>]*\sd="([^"]+)"', svg)
    if not m:
        sys.exit(f"Não encontrei o símbolo de {slug}.")
    return m.group(1)


def badge(label, path_d, color):
    text_w = sum(VERDANA_BOLD.get(c, 7) for c in label) + SPACING * len(label)
    tx = LEFT + ICON + GAP
    W = round(tx + text_w + RIGHT, 2)
    s = ICON / 24                                     # os símbolos têm 24x24
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" role="img" aria-label="{label}">'
        f'<title>{label}</title>'
        f'<g shape-rendering="crispEdges"><rect width="{W}" height="{H}" fill="{color}"/></g>'
        f'<path transform="translate({LEFT} {(H - ICON) / 2}) scale({s})" d="{path_d}" fill="#fff"/>'
        f'<g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" '
        f'text-rendering="geometricPrecision" font-size="100">'
        f'<text transform="scale(.1)" x="{round((tx + text_w / 2) * 10, 1)}" y="175" '
        f'textLength="{round(text_w * 10, 1)}" font-weight="bold">{label}</text></g>'
        f'</svg>'
    )


def main():
    out_dir = os.environ.get("OUT_DIR", "assets")
    os.makedirs(out_dir, exist_ok=True)
    for name, slug, label, color in BADGES:
        with open(os.path.join(out_dir, f"badge-{name}.svg"), "w", encoding="utf-8") as f:
            f.write(badge(label, icon_path(slug), color))
    print("Botões gerados.")


if __name__ == "__main__":
    main()
