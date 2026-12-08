"""Gera o painel único do perfil (assets/dashboard.svg).

Junta num só SVG: sequência de contribuições, estatísticas, linguagens e o
gráfico dos últimos 31 dias. Reaproveita o desenho de stats_cards.py, que também
gera o painel no workflow (no fim do main dele); rodar este arquivo é só para uso local.

Variáveis de ambiente:
  GITHUB_TOKEN  token do Actions (já vem pronto no workflow)
  GH_USER       usuário do GitHub (o workflow usa o dono do repositório)
"""
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

from activity_graph import DAYS, nice_max
from stats_cards import BG, BORDER, DIM, FONT, GREY, WHITE, fetch, langs_svg, stats_svg

W, H = 880, 600
ROW2, ROW3 = 160, 350          # onde começam estatísticas/linguagens e o gráfico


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


def fmt(iso):
    return date.fromisoformat(iso).strftime("%b %-d, %Y") if iso else "—"


def span(s):
    return f"{fmt(s[1])} – {fmt(s[2])}" if s[0] else "—"


def text(x, y, value, size, fill=WHITE, weight=400, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" {FONT} font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}">{value}</text>')


def streak_row(days):
    total, first, current, best = streaks(days)
    out = [text(147, 66, total, 30, weight=700), text(147, 96, "Total Contributions", 14, GREY),
           text(147, 120, f"{fmt(first)} – Present", 11, GREY),
           f'<circle cx="440" cy="60" r="38" fill="none" stroke="{WHITE}" stroke-width="5"/>',
           text(440, 70, current[0], 28, weight=700), text(440, 124, "Current Streak", 14, weight=700),
           text(440, 144, span(current), 11, GREY),
           text(733, 66, best[0], 30, weight=700), text(733, 96, "Longest Streak", 14, GREY),
           text(733, 120, span(best), 11, GREY)]
    out += [f'<line x1="{x}" y1="28" x2="{x}" y2="132" stroke="{BORDER}"/>' for x in (293.5, 586.5)]
    return "".join(out)


def graph(days):
    days = days[-DAYS:]
    left, right, top, ph = 64, 28, ROW3 + 62, 140
    pw = W - left - right
    counts = [n for _, n in days]
    ymax = nice_max(max(counts) if counts else 0)
    n = len(days)

    def x(i):
        return left + (pw * i / (n - 1) if n > 1 else pw / 2)

    def y(v):
        return top + ph - ph * v / ymax

    out = [text(24, ROW3 + 38, f"Contribution Graph <tspan font-size=\"12\" font-weight=\"400\" fill=\"{GREY}\">"
                               f"last {n} days</tspan>", 17, weight=600, anchor="start")]
    for k in range(6):
        v = ymax * k / 5
        out.append(f'<line x1="{left}" y1="{y(v):.1f}" x2="{W-right}" y2="{y(v):.1f}" stroke="{DIM}"/>')
        out.append(text(left - 10, f"{y(v)+4:.1f}", f"{v:g}", 11, GREY, anchor="end"))
    for i, (d, _) in enumerate(days):
        out.append(text(f"{x(i):.1f}", top + ph + 20, date.fromisoformat(d).day, 11, GREY))
    pts = [(x(i), y(v)) for i, v in enumerate(counts)]
    if pts:
        line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        out.append('<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
                   f'<stop offset="0" stop-color="{WHITE}" stop-opacity="0.35"/>'
                   f'<stop offset="1" stop-color="{WHITE}" stop-opacity="0"/></linearGradient></defs>')
        out.append(f'<polygon points="{pts[0][0]:.1f},{top+ph} {line} {pts[-1][0]:.1f},{top+ph}" fill="url(#g)"/>')
        out.append(f'<polyline points="{line}" fill="none" stroke="{WHITE}" stroke-width="2" stroke-linejoin="round"/>')
        out += [f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{WHITE}"><title>{d}: {v}</title></circle>'
                for (px, py), (d, v) in zip(pts, days)]
    return "".join(out)


def render(user_data, days):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="8" fill="{BG}" stroke="{BORDER}"/>'
            f'{streak_row(days)}'
            f'<line x1="0" y1="{ROW2}.5" x2="{W}" y2="{ROW2}.5" stroke="{BORDER}"/>'
            f'<g transform="translate(0 {ROW2})">{stats_svg(user_data, frame=False)}</g>'
            f'<line x1="440.5" y1="{ROW2}" x2="440.5" y2="{ROW3}" stroke="{BORDER}"/>'
            f'<g transform="translate(440 {ROW2})">{langs_svg(user_data, frame=False)}</g>'
            f'<line x1="0" y1="{ROW3}.5" x2="{W}" y2="{ROW3}.5" stroke="{BORDER}"/>'
            f'{graph(days)}</svg>')


def mini_svg(u, days):
    """Faixa compacta (assets/status.svg): cinco números e a barra de linguagens numa linha só."""
    w, h, cell = 700, 52, 86
    total, _, current, best = streaks(days)
    cc = u["contributionsCollection"]
    cells = [(total, "contributions"), (current[0], "current streak"), (best[0], "longest streak"),
             (cc["totalCommitContributions"] + cc["restrictedContributionsCount"], "commits this year"),
             (u["pullRequests"]["totalCount"], "pull requests")]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
           f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{BG}" stroke="{BORDER}"/>']
    for i, (value, label) in enumerate(cells):
        cx = cell * i + cell / 2
        out.append(text(cx, 24, value, 16, weight=700))
        out.append(text(cx, 39, label, 9.5, GREY))
        out.append(f'<line x1="{cell*(i+1)}.5" y1="10" x2="{cell*(i+1)}.5" y2="{h-10}" stroke="{BORDER}"/>')

    sizes = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    langs = sorted(sizes.items(), key=lambda kv: kv[1], reverse=True)
    all_size = sum(sizes.values()) or 1
    shades = ["#FFFFFF", "#BDBDBD", "#8A8A8A", "#5A5A5A", "#3A3A3A"]
    x0 = cell * len(cells) + 16
    bw = w - x0 - 16
    out.append(f'<clipPath id="mb"><rect x="{x0}" y="15" width="{bw}" height="6" rx="3"/></clipPath>'
               f'<g clip-path="url(#mb)"><rect x="{x0}" y="15" width="{bw}" height="6" fill="{DIM}"/>')
    x = x0
    for i, (_, v) in enumerate(langs[:5]):
        seg = bw * v / all_size
        out.append(f'<rect x="{x:.1f}" y="15" width="{seg+0.5:.1f}" height="6" fill="{shades[i]}"/>')
        x += seg
    out.append("</g>")
    step = bw / 3
    for i, (name, v) in enumerate(langs[:3]):
        lx = x0 + step * i
        out.append(f'<circle cx="{lx+3:.1f}" cy="35.5" r="3" fill="{shades[i]}"/>')
        out.append(text(f"{lx+10:.1f}", 39, f'<tspan fill="{WHITE}">{name}</tspan> {100*v/all_size:.0f}%',
                        9.5, GREY, anchor="start"))
    return "".join(out) + "</svg>"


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
