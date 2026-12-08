"""Gera o painel único do perfil (assets/dashboard.svg), em estilo pixel art.

Junta num só SVG: sequência de contribuições, estatísticas, linguagens e o
gráfico dos últimos 31 dias. Tudo é desenhado numa grade de 440x256 "pixels"
(cada um vale 2x2 na tela), inclusive o texto, com a fonte 5x7 definida aqui.
Visual minimalista: só números, rótulos e uma linha fina, sem anéis nem divisórias.
No workflow quem chama é o stats_cards.py (no fim do main dele); rodar este
arquivo direto é só para uso local.

Variáveis de ambiente:
  GITHUB_TOKEN  token do Actions (já vem pronto no workflow)
  GH_USER       usuário do GitHub (o workflow usa o dono do repositório)
"""
import json
import os
import sys
import unicodedata
import urllib.request
from datetime import date, datetime, timedelta, timezone

from activity_graph import DAYS
from stats_cards import BG, BORDER, DIM, GREY, WHITE, fetch

W, H = 440, 256                # em pixels da grade
ROW2, ROW3 = 66, 154           # onde começam estatísticas/linguagens e o gráfico
SHADES = ["#FFFFFF", "#D4D4D4", "#A8A8A8", "#7C7C7C", "#5A5A5A", "#444444", "#333333", "#262626"]

# fonte 5x7: sete linhas por letra, "#" = pixel aceso
FONT = {ch: rows.split() for ch, rows in {
    "A": ".###. #...# #...# ##### #...# #...# #...#", "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.", "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####", "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .###.", "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.", "J": "..### ...#. ...#. ...#. ...#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#", "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#", "N": "#...# ##..# #.#.# #..## #...# #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.", "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#", "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.", "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.", "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#", "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..", "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.", "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####", "3": "####. ....# ....# .###. ....# ....# ####.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.", "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #.... #.... ####. #...# #...# .###.", "7": "##### ....# ...#. ..#.. .#... .#... .#...",
    "8": ".###. #...# #...# .###. #...# #...# .###.", "9": ".###. #...# #...# .#### ....# ....# .###.",
    "'": "..#.. ..#.. ..... ..... ..... ..... .....", "(": "...#. ..#.. .#... .#... .#... ..#.. ...#.",
    ")": ".#... ..#.. ...#. ...#. ...#. ..#.. .#...", ":": "..... ..#.. ..... ..... ..#.. ..... .....",
    ".": "..... ..... ..... ..... ..... ..... ..#..", ",": "..... ..... ..... ..... ..... ..#.. .#...",
    "%": "##..# ##.#. ...#. ..#.. .#... .#.## #..##", "-": "..... ..... ..... .###. ..... ..... .....",
    "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....", "#": ".#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.",
    "/": "....# ....# ...#. ..#.. .#... #.... #....", "_": "..... ..... ..... ..... ..... ..... #####",
}.items()}


def graphql(query, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "dashboard-action"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "errors" in data:
        sys.exit(f"Erro da API do GitHub: {data['errors']}")
    return data["data"]["user"]


def fetch_all_days(user, token):
    """Contribuições de todos os dias, desde o primeiro ano da conta até hoje."""
    years = graphql(f'{{ user(login: "{user}") {{ contributionsCollection {{ contributionYears }} }} }}',
                    token)["contributionsCollection"]["contributionYears"]
    parts = "".join(
        f'y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{y}-12-31T23:59:59Z") '
        f'{{ contributionCalendar {{ weeks {{ contributionDays {{ date contributionCount }} }} }} }} '
        for y in years)
    data = graphql(f'{{ user(login: "{user}") {{ {parts} }} }}', token)
    # o calendário do GitHub segue o fuso do perfil; -3h evita contar "amanhã" (Brasil)
    today = (datetime.now(timezone.utc) - timedelta(hours=3)).date().isoformat()
    days = {d["date"]: d["contributionCount"]
            for cal in data.values() for w in cal["contributionCalendar"]["weeks"]
            for d in w["contributionDays"] if d["date"] <= today}
    return sorted(days.items())


def streaks(days):
    """Devolve (total, primeiro dia, sequência atual, maior sequência); sequências = (tamanho, início, fim)."""
    total = sum(n for _, n in days)
    first = next((d for d, n in days if n), None)
    best, run, start = (0, None, None), 0, None
    for d, n in days:
        if n:
            start = start if run else d
            run += 1
            if run > best[0]:
                best = (run, start, d)
        else:
            run = 0
    # a sequência atual continua valendo se só o dia de hoje ainda estiver zerado
    tail = days[:-1] if days and days[-1][1] == 0 else days
    cur = 0
    for d, n in reversed(tail):
        if not n:
            break
        cur += 1
    current = (cur, tail[-cur][0], tail[-1][0]) if cur else (0, None, None)
    return total, first, current, best


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{extra}/>'


def text_width(value, scale=1):
    return len(str(value)) * 6 * scale - scale


def text(x, y, value, fill=WHITE, scale=1, anchor="start"):
    """Escreve com a fonte de pixels; (x, y) é o topo, à esquerda, no centro ou à direita."""
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().upper()
    x -= {"start": 0, "middle": text_width(value, scale) // 2, "end": text_width(value, scale)}[anchor]
    d = []
    for i, ch in enumerate(value):
        for r, row in enumerate(FONT.get(ch, [])):
            c = 0
            while c < 5:
                if row[c] == "#":
                    run = len(row[c:]) - len(row[c:].lstrip("#"))
                    d.append(f"M{x + (i * 6 + c) * scale} {y + r * scale}h{run * scale}v{scale}h-{run * scale}z")
                    c += run
                else:
                    c += 1
    return f'<path d="{"".join(d)}" fill="{fill}"/>'


def streak_row(days):
    total, _, current, best = streaks(days)
    cols = [(73, total, "Total Contributions"), (220, current[0], "Current Streak"), (367, best[0], "Longest Streak")]
    return "".join(text(x, 20, value, scale=2, anchor="middle") + text(x, 42, label, GREY, anchor="middle")
                   for x, value, label in cols)


def stats(u):
    cc = u["contributionsCollection"]
    rows = [("Stars", sum(r["stargazerCount"] for r in u["repositories"]["nodes"])),
            ("Commits (year)", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
            ("Pull requests", u["pullRequests"]["totalCount"]),
            ("Issues", u["issues"]["totalCount"])]
    out = [text(24, 8, "GitHub Stats")]
    for i, (label, value) in enumerate(rows):
        out += [text(24, 26 + i * 12, label, GREY), text(196, 26 + i * 12, value, anchor="end")]
    return "".join(out)


def langs(u):
    sizes = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    top = sorted(sizes.items(), key=lambda kv: kv[1], reverse=True)[:8]
    total = sum(v for _, v in top) or 1
    out = [text(24, 8, "Most Used Languages"), rect(24, 27, 172, 3, DIM)]
    x = 24
    for i, (name, v) in enumerate(top):
        end = 196 if i == len(top) - 1 else min(196, x + max(1, round(172 * v / total)))
        out.append(rect(x, 27, end - x, 3, SHADES[i]))
        x = end
        lx, ly = 24 + (i % 2) * 92, 38 + (i // 2) * 12
        out += [rect(lx, ly + 2, 3, 3, SHADES[i]), text(lx + 7, ly, name[:10], GREY)]
    if not top:
        out.append(text(24, 38, "No languages yet", GREY))
    return "".join(out)


def graph(days):
    days = days[-DAYS:]
    left, right, top, ph = 24, 416, ROW3 + 26, 50
    counts = [n for _, n in days]
    ymax = max(counts, default=0) or 1
    n = len(days)

    def x(i):
        return left + (round((right - left) * i / (n - 1)) if n > 1 else (right - left) // 2)

    def y(v):
        return top + ph - round(ph * v / ymax)

    out = [text(24, ROW3 + 8, f"Last {n} days"), text(right, ROW3 + 8, f"peak {ymax}", GREY, anchor="end"),
           rect(left, top + ph + 1, right - left, 1, DIM)]
    line = []
    for i, (d, v) in enumerate(days):
        if (n - 1 - i) % 5 == 0:                      # só alguns dias no eixo
            out.append(text(x(i), top + ph + 7, date.fromisoformat(d).day, GREY, anchor="middle"))
        if i == n - 1:
            break
        (x0, y0), (x1, y1) = (x(i), y(v)), (x(i + 1), y(counts[i + 1]))
        prev = y0
        for cx in range(x0, x1):                      # linha fina em degraus, um pixel por coluna
            cy = y0 + round((y1 - y0) * (cx + 1 - x0) / (x1 - x0))
            lo, hi = min(prev, cy), max(prev, cy)
            line.append(f"M{cx} {lo}h1v{hi - lo + 1}h-1z")
            prev = cy
    out.append(f'<path d="{"".join(line)}" fill="{WHITE}"/>')
    return "".join(out)


def render(user_data, days):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * 2}" height="{H * 2}" viewBox="0 0 {W} {H}" '
            f'shape-rendering="crispEdges">'
            f'{rect(0, 0, W, H, BORDER)}{rect(1, 1, W - 2, H - 2, BG)}'
            f'{streak_row(days)}'
            f'<g transform="translate(0 {ROW2})">{stats(user_data)}</g>'
            f'<g transform="translate(220 {ROW2})">{langs(user_data)}</g>'
            f'{graph(days)}</svg>')


def main():
    user = os.environ.get("GH_USER")
    token = os.environ.get("GITHUB_TOKEN")
    out_dir = os.environ.get("OUT_DIR", "assets")
    if not user or not token:
        sys.exit("Defina GH_USER e GITHUB_TOKEN.")
    svg = render(fetch(user, token), fetch_all_days(user, token))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "dashboard.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    print("Painel gerado.")


if __name__ == "__main__":
    main()
