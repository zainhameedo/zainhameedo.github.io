"""Draws the home page's three charts from the project data and writes them into index.html.
Usage: python _build/home_figures.py"""
import json, math, pathlib, re, urllib.request

root = pathlib.Path(__file__).resolve().parent.parent
load = lambda p: json.loads((root / p).read_text())
W = 480


def text(x, y, s, cls="", anchor="start"):
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{c}>{s}</text>'


def line(x1, y1, x2, y2, color="rule", width=1, dash=""):
    d = f";stroke-dasharray:{dash}" if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" style="stroke:var(--{color});stroke-width:{width}{d}"/>'


def dot(x, y, r, color, opacity=1):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:var(--{color});opacity:{opacity}"/>'


def svg(h, parts):
    return f'<svg viewBox="0 0 {W} {h}">' + "".join(parts) + "</svg>"


def materiel():
    est = {e["label"]: e for e in load("materiel/materiel.json")["program"]["estimates"]}
    rows = [
        ("Enrolled suppliers against the rest", est["Enrolled vs. not enrolled, after launch"], "accent"),
        ("Enrolled suppliers, before and after", est["Enrolled suppliers, before vs. after"], "faint"),
        ("Difference-in-differences", est["Difference-in-differences"], "ink"),
    ]
    x = lambda v: 10 + (v + 0.6) / 1.75 * (W - 20)
    out = [text(0, 16, "Estimated effect of a supplier program on defects", "cap")]
    out.append(line(x(0), 40, x(0), 232, "faint"))
    out.append(line(x(-0.35), 40, x(-0.35), 232, "blue", 2, "4 3"))
    for i, (label, e, color) in enumerate(rows):
        y = 60 + i * 62
        out.append(text(x(0) + 12, y, label, "em" if color == "ink" else ""))
        if e["ci_low"] is not None:
            out.append(line(x(e["ci_low"]), y + 20, x(e["ci_high"]), y + 20, "ink", 2))
        out.append(dot(x(e["effect"]), y + 20, 6, color))
        s = f'{"+" if e["effect"] > 0 else "−"}{abs(e["effect"]):.0%}'
        cls = {"accent": "hot", "ink": "em"}.get(color, "")
        if e["effect"] > 0:
            out.append(text(x(e["effect"]) - 12, y + 25, s, cls, "end"))
        else:
            out.append(text(x(0) + 12, y + 25, s, cls))
    out.append(text(x(0), 252, "no effect", "", "middle"))
    out.append(text(x(-0.35), 252, "true effect", "", "middle"))
    return svg(260, out)


def squeezed():
    eps = json.load(urllib.request.urlopen("https://raw.githubusercontent.com/zainhameedo/squeezed/main/data.json"))["episodes"]
    l, r, t, b, h = 34, 8, 34, 40, 330
    x = lambda v: l + v / 100 * (W - l - r)
    y = lambda v: h - b - (math.log(v) - math.log(0.8)) / (math.log(6) - math.log(0.8)) * (h - b - t)
    out = [text(0, 16, "Highest price in the next two years, against the old price", "cap")]
    for v in (1, 2, 3, 5):
        out += [line(l, y(v), W - r, y(v), "faint" if v == 1 else "rule"), text(l - 6, y(v) + 4, f"{v}×", "", "end")]
    for v in (0, 25, 50, 75, 100):
        out.append(text(x(v), h - b + 18, f"{v}%", "", "end" if v == 100 else "middle"))
    out.append(text((l + W) / 2, h - 4, "Supplier's share of world supply", "", "middle"))
    names = {"oil73": ("Arab oil embargo, 1973", 1), "cocoa23": ("Cocoa, 2023", 1), "maize80": ("US grain embargo, 1980", -1, -9),
             "soy73": ("US soybean ban, 1973", -1, -24)}
    for e in eps:
        named = e["id"] in names
        out.append(dot(x(e["share"]), y(e["peak"]), 5, "accent" if named else "blue", 1 if named else 0.6))
        if named:
            n = names[e["id"]]
            out.append(text(x(e["share"]) + n[1] * 9, y(e["peak"]) + 5 + (n[2] if len(n) > 2 else 0), n[0], "em", "start" if n[1] > 0 else "end"))
    return svg(h, out)


def plains():
    d = load("projects/data/plains.json")
    m = {q["name"]: q["permits_pc"] for q in d["metros"]}
    find = lambda s: next(v for k, v in m.items() if k.startswith(s))
    rows = [(n, find(n), c) for n, c in [("Sioux Falls", "accent"), ("Nashville", "faint"), ("Phoenix", "faint"), ("Dallas", "faint"), ("Des Moines", "accent"),
                                         ("Fargo", "accent"), ("Atlanta", "faint")]]
    rows += [("Sun Belt median", d["ref"]["sunbelt_median"], "faint"), ("Midwest and Northeast median", d["ref"]["mwne_median"], "faint")]
    rows.sort(key=lambda q: -q[1])
    x0 = 206
    out = [text(0, 16, "Homes permitted per 1,000 people a year, 2021–25", "cap")]
    for i, (n, v, c) in enumerate(rows):
        y = 36 + i * 27
        w = v / 12.5 * (W - x0 - 34)
        cls = "hot" if c == "accent" else ""
        out += [text(x0 - 10, y + 14, n, cls, "end"),
                f'<rect x="{x0}" y="{y}" width="{w:.1f}" height="18" style="fill:var(--{c});opacity:{1 if c == "accent" else 0.55}"/>',
                text(x0 + w + 6, y + 14, f"{v:.1f}", cls)]
    return svg(36 + len(rows) * 27, out)


page = root / "index.html"
s = page.read_text()
for name, fn in (("materiel", materiel), ("squeezed", squeezed), ("plains", plains)):
    s, n = re.subn(rf"<!--fig:{name}-->.*?<!--/fig-->", lambda _: f"<!--fig:{name}-->{fn()}<!--/fig-->", s, flags=re.S)
    assert n == 1, name
page.write_text(s)
