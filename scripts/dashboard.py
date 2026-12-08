"""Gera o painel único do perfil (assets/dashboard.svg), em estilo pixel art.

Junta num só SVG: sequência de contribuições, estatísticas, linguagens e o
gráfico dos últimos 31 dias. Tudo é desenhado numa grade de 440x300 "pixels"
(cada um vale 2x2 na tela), inclusive o texto, com a fonte 5x7 definida aqui.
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

from activity_graph import DAYS, nice_max
from stats_cards import BG, BORDER, DIM, GREY, WHITE, fetch

W, H = 440, 300                # em pixels da grade
ROW2, ROW3 = 80, 175           # onde começam estatísticas/linguagens e o gráfico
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


def fmt(iso, year=True):
    return date.fromisoformat(iso).strftime("%b %-d, %Y" if year else "%b %-d") if iso else "-"


def span(s):
    return f"{fmt(s[1], False)} - {fmt(s[2])}" if s[0] else "-"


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


def ring(cx, cy, r_out, r_in, fill=WHITE, cell=2):
    """Anel em blocos de `cell` pixels."""
    d = []
    for gy in range(cy - r_out, cy + r_out, cell):
        run = None
        for gx in range(cx - r_out, cx + r_out + cell, cell):
            dist = ((gx + cell / 2 - cx) ** 2 + (gy + cell / 2 - cy) ** 2) ** 0.5
            if r_in <= dist <= r_out:
                run = gx if run is None else run
            elif run is not None:
                d.append(f"M{run} {gy}h{gx - run}v{cell}h-{gx - run}z")
                run = None
    return f'<path d="{"".join(d)}" fill="{fill}"/>'


def streak_row(days):
    total, first, current, best = streaks(days)
    big = 1 if current[0] > 99 else 2                 # três dígitos não cabem no anel em tamanho grande
    out = [text(73, 20, total, scale=2, anchor="middle"), text(73, 42, "Total Contributions", GREY, anchor="middle"),
           text(73, 56, f"{fmt(first)} - Present", GREY, anchor="middle"),
           ring(220, 28, 20, 16), text(220, 28 - 7 * big // 2, current[0], scale=big, anchor="middle"),
           text(220, 54, "Current Streak", anchor="middle"), text(220, 66, span(current), GREY, anchor="middle"),
           text(367, 20, best[0], scale=2, anchor="middle"), text(367, 42, "Longest Streak", GREY, anchor="middle"),
           text(367, 56, span(best), GREY, anchor="middle")]
    out += [rect(x, 14, 1, 52, BORDER) for x in (146, 293)]
    return "".join(out)


def stats(u):
    cc = u["contributionsCollection"]
    rows = [("Stars", sum(r["stargazerCount"] for r in u["repositories"]["nodes"])),
            ("Commits (year)", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
            ("Pull requests", u["pullRequests"]["totalCount"]),
            ("Issues", u["issues"]["totalCount"]),
            ("Contributed to", u["repositoriesContributedTo"]["totalCount"])]
    out = [text(12, 12, f"{(u.get('name') or u['login'])[:18]}'s GitHub Stats")]
    for i, (label, value) in enumerate(rows):
        y = 30 + i * 12
        out += [rect(12, y + 2, 3, 3, WHITE), text(20, y, label, GREY), text(112, y, value)]
    out += [ring(178, 48, 20, 16), text(178, 45, cc["contributionCalendar"]["totalContributions"], anchor="middle"),
            text(178, 74, "last year", GREY, anchor="middle")]
    return "".join(out)


def langs(u):
    sizes = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    top = sorted(sizes.items(), key=lambda kv: kv[1], reverse=True)[:8]
    total = sum(v for _, v in top) or 1
    out = [text(12, 12, "Most Used Languages"), rect(12, 28, 196, 5, DIM)]
    x = 12
    for i, (name, v) in enumerate(top):
        end = 208 if i == len(top) - 1 else min(208, x + max(1, round(196 * v / total)))
        out.append(rect(x, 28, end - x, 5, SHADES[i]))
        x = end
        lx, ly = 12 + (i % 2) * 100, 42 + (i // 2) * 12
        out += [rect(lx, ly + 1, 5, 5, SHADES[i]), text(lx + 9, ly, name[:10]),
                text(lx + 9 + text_width(name[:10]) + 6, ly, f"{100 * v / total:.0f}%", GREY)]
    if not top:
        out.append(text(12, 42, "No languages yet", GREY))
    return "".join(out)


def graph(days):
    days = days[-DAYS:]
    left, right, top, ph = 34, 426, ROW3 + 30, 70
    counts = [n for _, n in days]
    ymax = nice_max(max(counts) if counts else 0)
    n = len(days)

    def x(i):
        return left + (round((right - left) * i / (n - 1)) if n > 1 else (right - left) // 2)

    def y(v):                                         # encaixa na grade de 2 em 2 pixels
        return top + ph - 2 * round(ph * v / ymax / 2)

    out = [text(12, ROW3 + 12, "Contribution Graph"), text(126, ROW3 + 12, f"last {n} days", GREY)]
    for k in range(6):
        gy = top + ph - ph * k // 5
        out.append(f'<path d="M{left} {gy}.5H{right + 2}" stroke="{DIM}" stroke-dasharray="1 3"/>')
        out.append(text(left - 5, gy - 3, f"{ymax * k / 5:g}", GREY, anchor="end"))
    line, area = [], []
    for i, (d, v) in enumerate(days):
        if (n - 1 - i) % 2 == 0:                      # dia sim, dia não, para os números não encostarem
            out.append(text(x(i) + 1, top + ph + 7, date.fromisoformat(d).day, GREY, anchor="middle"))
        if i == n - 1:
            break
        (x0, y0), (x1, y1) = (x(i), y(v)), (x(i + 1), y(counts[i + 1]))
        prev = y0
        for cx in range(x0, x1, 2):                   # linha em degraus, coluna por coluna
            cy = y0 + 2 * round((y1 - y0) * (cx + 2 - x0) / (x1 - x0) / 2)
            lo, hi = min(prev, cy), max(prev, cy)
            line.append(f"M{cx} {lo}h2v{hi - lo + 2}h-2z")
            area.append(f"M{cx} {hi + 2}h2V{top + ph + 2}h-2z" if hi < top + ph else "")
            prev = cy
    out.append(f'<path d="{"".join(area)}" fill="{WHITE}" opacity="0.14"/><path d="{"".join(line)}" fill="{WHITE}"/>')
    out += [rect(x(i) - 1, y(v) - 1, 4, 4, WHITE, f"><title>{d}: {v}</title></rect").replace("</rect/>", "</rect>")
            for i, (d, v) in enumerate(days)]
    return "".join(out)


def render(user_data, days):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * 2}" height="{H * 2}" viewBox="0 0 {W} {H}" '
            f'shape-rendering="crispEdges">'
            f'{rect(0, 0, W, H, BORDER)}{rect(1, 1, W - 2, H - 2, BG)}'
            f'{streak_row(days)}'
            f'{rect(1, ROW2, W - 2, 1, BORDER)}'
            f'<g transform="translate(0 {ROW2})">{stats(user_data)}</g>'
            f'{rect(220, ROW2, 1, ROW3 - ROW2, BORDER)}'
            f'<g transform="translate(220 {ROW2})">{langs(user_data)}</g>'
            f'{rect(1, ROW3, W - 2, 1, BORDER)}'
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
