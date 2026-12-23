"""Draws the holograms on this profile. Standard library only.

python holo.py       -> holo/*.svg (hero and project cards)
python holo.py sky   -> dist/sky*.svg from the last year of contributions (needs GITHUB_TOKEN)

GitHub shows README images without JavaScript, so all motion is CSS or SMIL inside each SVG.
"""
import base64, json, math, os, re, sys, urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
FONT = base64.b64encode((ROOT / "assets/schibsted.woff2").read_bytes()).decode()
LAND = {int(k): v for k, v in json.loads((ROOT / "assets/land.json").read_text()).items()}
BG, INK, SOFT, GLOW, HOT = "#0b1517", "#e6f2ee", "#a3bab5", "#8feadb", "#ffae8c"
FOIL = ["#8feadb", "#9fd0ff", "#c9b8ff", "#ffc3d6", "#ffe0b0", "#b9f2c4", "#8feadb"]
TAU = math.tau


def page(w, h, body, css="", defs="", label=""):
    stops = "".join(f'<stop offset="{i / 6:.3f}" stop-color="{c}"/>' for i, c in enumerate(FOIL))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">
<defs>
<linearGradient id="foil" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="420" y2="150" spreadMethod="repeat">{stops}</linearGradient>
<linearGradient id="beam" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{GLOW}" stop-opacity=".34"/><stop offset="1" stop-color="{GLOW}" stop-opacity="0"/></linearGradient>
<radialGradient id="halo"><stop offset="0" stop-color="{GLOW}" stop-opacity=".2"/><stop offset="1" stop-color="{GLOW}" stop-opacity="0"/></radialGradient>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1.4" fill="{BG}" opacity=".5"/></pattern>
<clipPath id="all"><rect width="{w}" height="{h}" rx="16"/></clipPath>{defs}
</defs>
<style>
@font-face{{font-family:S;src:url(data:font/woff2;base64,{FONT});font-weight:400 800}}
text{{font-family:S,system-ui,sans-serif;fill:{INK}}}
.slide{{animation:slide 14s linear infinite}}
@keyframes slide{{to{{transform:translateX(-473.57px)}}}}
.flick{{animation:flick 9s linear infinite}}
@keyframes flick{{0%,61%,64%,100%{{opacity:1}}62%{{opacity:.72}}63%{{opacity:.92}}}}
.still{{display:none}}{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.move{{display:none}}.still{{display:inline}}}}
</style>
<g clip-path="url(#all)"><rect width="{w}" height="{h}" fill="{BG}"/>{body}</g></svg>"""


def still(svg):
    """Browsers do not pass prefers-reduced-motion into images, so the README picks these files itself."""
    svg = re.sub(r'<path class="\w+ move".*?</path>', "", svg)
    return svg.replace("@media (prefers-reduced-motion:reduce){*{animation:none!important}.move{display:none}.still{display:inline}}", "*{animation:none!important}.still{display:inline}")


def foil(clip, w, h, extra=""):
    """A foil sheet sliding behind a cut-out; one gradient period per loop, so there is no seam."""
    return f'<g clip-path="url(#{clip})"{extra}><rect class="slide" width="{w + 480}" height="{h}" fill="url(#foil)"/></g>'


def ring(w, h, r=16, t=1.5):
    def box(o, q):
        return f"M{o + q} {o}H{w - o - q}a{q} {q} 0 0 1 {q} {q}V{h - o - q}a{q} {q} 0 0 1 -{q} {q}H{o + q}a{q} {q} 0 0 1 -{q} -{q}V{o + q}a{q} {q} 0 0 1 {q} -{q}z"
    return f'<clipPath id="ring"><path clip-rule="evenodd" d="{box(0, r)}{box(t, r - t)}"/></clipPath>'


def emitter(cx, y, rx, top, spread):
    """The projector: a cone of light rising from a lens."""
    return (f'<path d="M{cx - rx * .5} {y}L{cx - spread} {top}H{cx + spread}L{cx + rx * .5} {y}z" fill="url(#beam)"/>'
            f'<g fill="none" stroke="{GLOW}"><ellipse cx="{cx}" cy="{y}" rx="{rx}" ry="{rx * .16:.1f}" opacity=".35"/>'
            f'<ellipse cx="{cx}" cy="{y}" rx="{rx * .74:.1f}" ry="{rx * .115:.1f}" opacity=".6" stroke-dasharray="14 7"/>'
            f'<ellipse cx="{cx}" cy="{y}" rx="{rx * .42:.1f}" ry="{rx * .065:.1f}" fill="{GLOW}" fill-opacity=".55" stroke="none"/></g>')


# ---------- hero: a globe turned with nothing but scaleX ----------
def globe(cx, cy, r, secs=36):
    """Every dot on one meridian shares x = cos(lat) * sin(lon + turn), so a whole meridian is one
    path squeezed by scaleX. A negative delay per meridian turns them all into a rotating sphere."""
    def pose(lon):
        turn = math.radians(lon + 20)
        return f"animation-delay:{-(lon % 360) / 360 * secs:.2f}s;transform:scaleX({math.sin(turn):.3f});opacity:{.95 if math.cos(turn) > 0 else .16}"
    out = []
    for lon, lats in LAND.items():
        d = "".join(f"M{r * math.cos(math.radians(a)):.1f} {-r * math.sin(math.radians(a)):.1f}h.01" for a in lats)
        out.append(f'<path class="mer" style="{pose(lon)}" d="{d}"/>')
    pin = (f'<path class="mer pin" style="{pose(-2.2)}" '
           f'd="M{r * math.cos(math.radians(53.5)):.1f} {-r * math.sin(math.radians(53.5)):.1f}h.01"/>')
    n, keys = 36, []
    for i in range(n + 1):
        a = TAU * i / n
        front = math.cos(a)
        keys.append(f"{100 * i / n:.2f}%{{transform:scaleX({math.sin(a):.4f});opacity:{.95 if front > .08 else .16 if front < -.08 else .5}}}")
    css = (f".mer{{fill:none;stroke:#f2fffb;stroke-width:4.1;stroke-linecap:round;vector-effect:non-scaling-stroke;animation:turn {secs}s linear infinite}}"
           f".pin{{stroke:{HOT};stroke-width:9}}@keyframes turn{{{''.join(keys)}}}")
    return css, (f'<circle cx="{cx}" cy="{cy}" r="{r * 1.5:.0f}" fill="url(#halo)"/><g class="flick"><g style="isolation:isolate"><g transform="translate({cx} {cy}) rotate(-18)">'
                 f'<circle r="{r + 6}" fill="#0d1d1e" stroke="#f2fffb" stroke-opacity=".5"/>{"".join(out)}</g>'
                 f'<g clip-path="url(#ball)" style="mix-blend-mode:multiply"><rect class="slide" width="1330" height="{cy + r + 8}" fill="url(#foil)"/></g></g>'
                 f'<g transform="translate({cx} {cy}) rotate(-18)">{pin}</g></g>')


def hero(mobile=False):
    w, h = (400, 586) if mobile else (848, 420)
    cx, cy, r = (200, 178, 122) if mobile else (640, 186, 142)
    x, y, size = (28, 424, 54) if mobile else (44, 164, 68)
    css, ball = globe(cx, cy, r)
    lead = size * .98
    name = f'<text x="{x}" y="{y}" font-size="{size}" font-weight="750" letter-spacing="-1.5">Kanishk<tspan x="{x}" dy="{lead:.0f}">Sachan</tspan></text>'
    css += ("@keyframes slip{0%,46%,49%,100%{transform:none;opacity:0}46.4%{transform:translate(-7px,0);opacity:.7}47.2%{transform:translate(5px,0);opacity:.6}48%{transform:translate(-3px,0);opacity:.6}}"
            ".g1{animation:slip 9s step-end infinite;opacity:0}.g2{animation:slip 9s step-end infinite reverse;opacity:0}"
            f".g1 text{{fill:{GLOW}}}.g2 text{{fill:{HOT}}}@keyframes sweep{{from{{transform:translateY(-60px)}}to{{transform:translateY({h}px)}}}}.sweep{{animation:sweep 7s linear infinite}}")
    ty = y + lead + (38 if mobile else 48)
    lines = ["I build LLM agents, then test", "what they actually do."]
    words = "".join(f'<text x="{x}" y="{ty + i * 27:.0f}" font-size="20" font-weight="450" style="fill:{SOFT}">{t}</text>' for i, t in enumerate(lines))
    kick = "" if mobile else f'<text x="{x}" y="{y - 78}" font-size="16" font-weight="600" style="fill:{GLOW}">AI engineer, Manchester</text>'
    ey = cy + r + (34 if mobile else 52)
    body = (emitter(cx, ey, r * .62, cy - r * .2, r * 1.02) + ball
            + f'<rect x="{cx - r * 1.5:.0f}" width="{r * 3:.0f}" height="{ey:.0f}" fill="url(#scan)" opacity=".6"/>'
            + f'<g clip-path="url(#ball)"><path d="M{cx - r * .31:.0f} {ey:.0f}L{cx - r * 1.02:.0f} {cy - r * .2:.0f}h{r * 2.04:.0f}L{cx + r * .31:.0f} {ey:.0f}z" fill="url(#beam)" opacity=".6"/><rect class="sweep" x="{cx - r - 8}" width="{r * 2 + 16}" height="46" fill="url(#beam)" opacity=".8"/></g>'
            + f'<g class="g1">{name}</g><g class="g2">{name}</g>' + foil("name", w, h) + kick + words + foil("ring", w, h, ' opacity=".7"'))
    return page(w, h, body, css, f'<clipPath id="name">{name}</clipPath><clipPath id="ball"><circle cx="{cx}" cy="{cy}" r="{r + 7}"/></clipPath>' + ring(w, h),
                "Kanishk Sachan, AI engineer in Manchester. I build LLM agents, then test what they actually do. A hologram globe turns beside the name.")


# ---------- project cards: small wireframe scenes, projected frame by frame ----------
N = 24


def box(x, z, s, y0, y1):
    c = [(x - s, z - s), (x + s, z - s), (x + s, z + s), (x - s, z + s)]
    return [[(a, y1, b) for a, b in c + c[:1]]] + [[(a, y0, b), (a, y1, b)] for a, b in c]


def on_sphere(lat, lon, r=1.0):
    a, o = math.radians(lat), math.radians(lon)
    return (r * math.cos(a) * math.sin(o), r * math.sin(a), r * math.cos(a) * math.cos(o))


def circle(y, r, n=28, at=(0, 0)):
    return [(at[0] + r * math.cos(TAU * i / n), y, at[1] + r * math.sin(TAU * i / n)) for i in range(n + 1)]


# 28 public MCP servers from the Double-O Trust audit: 1 reads private data, 2 reads untrusted text, 4 can send data out
AUDIT = [7] * 9 + [6] * 2 + [3] * 5 + [2] * 6 + [1] * 2 + [0] * 4
PAIRS = [(i, j) for i in range(28) for j in range(i) if AUDIT[i] | AUDIT[j] == 7]


def trust(t):
    order = [(i * 11) % 28 for i in range(28)]
    at = [(1.05 * math.cos(TAU * order[i] / 28), .55 * bin(AUDIT[i]).count("1") / 3 - .1, 1.05 * math.sin(TAU * order[i] / 28)) for i in range(28)]
    return {"dim": [[at[i], at[j]] for i, j in PAIRS], "dot": [[p] for p, a in zip(at, AUDIT) if a != 7], "hotdot": [[p] for p, a in zip(at, AUDIT) if a == 7]}


def volition(t):
    gate = [[(-1.35 + i * .18, y, z) for y, z in ((-.42, -.42), (.42, -.42), (.42, .42), (-.42, .42), (-.42, -.42))] for i in range(16)]
    go = min(t / .8, 1) * .18 * 11  # a proposal runs until a check says no
    x = -1.35 + go
    return {"line": gate[:11] + gate[12:], "hot": [gate[11]], "hotdot": [[(x, 0, 0)]], "dim": [[(-1.6, 0, 0), (x, 0, 0)]]}


def premortem(t):
    line, hot = [], []
    for i in range(20):
        c, r = i % 5, i // 5
        k = .28 + .24 * (1 + math.sin(TAU * t + c * .9 + r * 1.3))
        (hot if i == 12 else line).extend(box((c - 2) * .46, (r - 1.5) * .46, .13, -.4, k * (1.35 if i == 12 else 1) - .4))
    return {"line": line, "hot": hot, "dim": [[(-1.2, -.4, z), (1.2, -.4, z)] for z in (-.95, .95)] + [[(x, -.4, -.95), (x, -.4, .95)] for x in (-1.2, 1.2)]}


def relief(t):
    s = [(-1 + i * .5) for i in range(5)]
    street = [[(a, 0, -1), (a, 0, 1)] for a in s] + [[(-1, 0, a), (1, 0, a)] for a in s]
    loops = [((-1, -1), 1.0), ((0, -1), .5), ((-.5, 0), .5), ((0, 0), 1.0), ((-1, 0), .5), ((.5, -.5), .5)]
    vans = []
    for i, ((x, z), a) in enumerate(loops):
        u = (t * 4 + i * .5) % 4
        k, f = int(u), u % 1
        dx, dz = [(f, 0), (1, f), (1 - f, 1), (0, 1 - f)][k]
        vans.append((x + dx * a, z + dz * a))
    links = [[(a[0], .1, a[1]), (b[0], .1, b[1])] if math.dist(a, b) < .95 else [(a[0], .1, a[1])] * 2 for i, a in enumerate(vans) for b in vans[:i]]
    return {"dim": street, "line": [p for v in vans for p in box(*v, .075, 0, .16)], "hot": links}


def specfaro(t):
    rows = [(.2, .9), (.35, 1.2), (.35, .8), (.5, 1.35), (.5, 1.0), (.35, .7), (.2, 1.1), (.2, .6), (.35, 1.3)]
    y = lambda i: .72 - i * .18
    sheet = [[(-.95, .95, z), (.95, .95, z), (.95, -.95, z), (-.95, -.95, z), (-.95, .95, z)] for z in (0, -.22, -.44)]
    code = [[(-.95 + a, y(i), 0), (-.95 + a + b * .9, y(i), 0)] for i, (a, b) in enumerate(rows)]
    b = .95 * math.cos(TAU * t)
    return {"dim": sheet[1:], "line": sheet[:1] + [c for i, c in enumerate(code) if i not in (3, 6)], "hot": [code[3], code[6]],
            "beam": [[(-1.15, b, .12), (1.15, b, .12)]]}


PLACES = [(52, -1), (40.7, -74), (36.8, -119.8), (31, -99), (24.5, 54.4), (-33.9, 151.2)]


def salary(t):
    spin = 360 * t
    ball = [[on_sphere(a, o + spin) for a in range(-90, 91, 15)] for o in range(0, 360, 30)] + [[on_sphere(a, o) for o in range(0, 361, 15)] for a in (-60, -30, 0, 30, 60)]
    p = [on_sphere(a, o + spin) for a, o in PLACES]
    arcs = []
    for q in p[1:]:
        arc, far = [], math.acos(sum(a * b for a, b in zip(p[0], q)))  # great circle, lifted more the further it goes
        for i in range(13):
            k = 1 + (.1 + .16 * far) * math.sin(math.pi * i / 12)
            arc.append(tuple(k * (a * math.sin(far * (1 - i / 12)) + b * math.sin(far * i / 12)) / math.sin(far) for a, b in zip(p[0], q)))
        arcs.append(arc)
    return {"dim": ball, "hot": arcs, "dot": [[q] for q in p[1:]], "hotdot": [[p[0]]]}


def render(scene, cx, cy, s, tilt, base=0.0, sway=24, secs=14):
    frames = []
    for f in range(N):
        t = f / N
        a = math.radians(base + sway * math.sin(TAU * t))
        ca, sa, ct, st = math.cos(a), math.sin(a), math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        flat = lambda p: (cx + s * (p[0] * ca + p[2] * sa), cy - s * (p[1] * ct - (p[2] * ca - p[0] * sa) * st))
        frame = {}
        for layer, lines in scene(t).items():
            d = []
            for line in lines:
                pts = [f"{x:.1f} {y:.1f}" for x, y in map(flat, line)]
                d.append("M" + "L".join(pts if len(pts) > 1 else pts * 2))
            frame[layer] = "".join(d)
        frames.append(frame)
    out = ""
    for layer, d in frames[0].items():
        vals = ";".join([f[layer] for f in frames] + [d])
        out += (f'<path class="{layer} still" d="{frames[N // 3][layer]}"/><path class="{layer} move" d="{d}">'
                f'<animate attributeName="d" dur="{secs}s" repeatCount="indefinite" values="{vals}"/></path>')
    return out


CARDS = {
    "double-o-trust": ("Double-O Trust", ["A checkpoint between an AI agent", "and its tools. It refuses calls that", "would leak a secret."], "1st, SpyHack 2026", trust, dict(s=66, tilt=32, sway=60, secs=24)),
    "volition": ("Volition", ["Language models propose options", "trades. Sixteen fixed checks can", "veto any of them. Paper money only."], "Live desk", volition, dict(s=66, tilt=20, base=-38, sway=16)),
    "pre-mortem": ("Pre-Mortem Machine", ["Scores how stressed supply chains", "look at 20 consumer-goods", "companies, from public data."], "1st, QuantiHack 2026", premortem, dict(s=66, tilt=30, base=32)),
    "relief-grid": ("Relief Grid", ["Six aid vans, no dispatcher. In a", "full blackout they still reach", "116.8 of 120 homes on average."], "50-city benchmark", relief, dict(s=76, tilt=36, base=38, sway=14, secs=16)),
    "specfaro": ("Specfaro", ["Finds the code that is about to", "break because an outside API,", "model or runtime changed."], "Scan a repository", specfaro, dict(s=66, tilt=12, base=28, sway=18)),
    "salary-crossing": ("Salary Crossing", ["What you'd have to earn abroad to", "keep what you keep now, across", "six tax systems."], "Live site", salary, dict(s=58, tilt=18, sway=0, secs=30)),
}


def card(key):
    title, lines, tag, scene, view = CARDS[key]
    w, h = 416, 348
    css = (f".move,.still{{fill:none;stroke-linecap:round;stroke-linejoin:round}}.dim{{stroke:url(#foil);stroke-width:.8;opacity:.42}}.line{{stroke:url(#foil);stroke-width:1.6}}"
           f".hot{{stroke:{HOT};stroke-width:1.7}}.dot{{stroke:url(#foil);stroke-width:6}}.hotdot{{stroke:{HOT};stroke-width:8}}.beam{{stroke:#fff;stroke-width:2.4;opacity:.8}}"
           "@keyframes glare{0%,55%{transform:translateX(-260px)}85%,100%{transform:translateX(620px)}}.glare{animation:glare 9s ease-in-out infinite}")
    defs = ring(w, h) + ('<pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="7" height="1" fill="#fff"/></pattern>'
                         f'<radialGradient id="fade" cx=".5" cy="1.05" r=".95"><stop offset=".25" stop-color="#000"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient><mask id="etch"><rect width="{w}" height="208" fill="url(#hatch)"/><rect width="{w}" height="208" fill="url(#fade)"/></mask>')
    text = "".join(f'<text x="26" y="{275 + i * 23}" font-size="17.5" style="fill:{SOFT}">{escape(l)}</text>' for i, l in enumerate(lines))
    body = (f'<g mask="url(#etch)" opacity=".5"><rect class="slide" width="{w + 480}" height="208" fill="url(#foil)"/></g>'
            + emitter(w / 2, 200, 66, 60, 128) + f'<g class="flick">{render(scene, w / 2, 114, **view)}</g>'
            + f'<rect width="{w}" height="208" fill="url(#scan)" opacity=".7"/>'
            + f'<g class="glare"><path d="M0 0h70l-90 {h}h-70z" style="fill:#fff" opacity=".07"/></g>'
            + f'<text x="26" y="246" font-size="23" font-weight="700" letter-spacing="-.3">{escape(title)}</text>'
            + f'<text x="26" y="37" font-size="14.5" font-weight="600" style="fill:{HOT if "1st" in tag else GLOW}">{escape(tag)}</text>'
            + text + foil("ring", w, h, ' opacity=".85"'))
    return page(w, h, body, css, defs, f"{title}. {' '.join(lines)} {tag}.")


# ---------- a year of contributions as a small city ----------
def contributions():
    q = '{user(login:"koopatroopa787"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount weekday}}}}}}'
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q}).encode(), {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        c = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return c["totalContributions"], [[(d["weekday"], d["contributionCount"]) for d in w["contributionDays"]] for w in c["weeks"]]


def sky(total, weeks, mobile=False):
    w, h = (400, 330) if mobile else (848, 380)
    weeks = weeks[-22:] if mobile else weeks
    ux, uy, vx, vy = (12.6, 3.9, -9, 6.2) if mobile else (13.4, 2.9, -9, 6.6)
    ox, oy = (84, 176) if mobile else (92, 158)
    top = max(max(n for _, n in wk) for wk in weeks) or 1
    floor, bars = [], []
    for i, wk in enumerate(weeks):
        for d, n in wk:
            x, y = ox + i * ux + d * vx, oy + i * uy + d * vy
            if not n:
                floor.append(f"M{x:.1f} {y:.1f}h.01")
                continue
            t = 5 + 112 * (n / top) ** .7
            a, b = (x + ux * .7, y + uy * .7), (x + vx * .7, y + vy * .7)
            c = (a[0] + vx * .7, a[1] + vy * .7)
            P = lambda *p: "M" + "L".join(f"{q:.1f} {r:.1f}" for q, r in p) + "z"
            up = lambda p: (p[0], p[1] - t)
            col = HOT if n == top else "url(#foil)"
            bars.append((i + d, f'<g class="bar" style="animation-delay:{i * .028 + d * .02:.2f}s" fill="{col}"><path opacity=".5" d="{P(b, c, up(c), up(b))}"/>'
                         f'<path opacity=".28" d="{P(c, a, up(a), up(c))}"/><path opacity=".95" d="{P(up((x, y)), up(a), up(c), up(b))}"/></g>'))
    css = (f".floor{{stroke:{GLOW};stroke-width:2.6;stroke-linecap:round;opacity:.3}}.bar{{transform-box:fill-box;transform-origin:bottom;animation:rise .9s cubic-bezier(.2,.8,.2,1) both}}"
           f"@keyframes rise{{from{{transform:scaleY(0);opacity:0}}}}@keyframes pass{{from{{transform:translateX(-160px)}}to{{transform:translateX({w}px)}}}}.pass{{animation:pass 8s linear infinite}}")
    label = f"{total} contributions in the last year"
    body = (f'<path class="floor" d="{"".join(floor)}"/>{"".join(b for _, b in bars)}<rect width="{w}" height="{h}" fill="url(#scan)" opacity=".6"/>'
            f'<g class="pass"><path d="M60 0h60l-60 {h}h-60z" fill="url(#soft)"/></g>'
            f'<text x="28" y="50" font-size="{22 if mobile else 26}" font-weight="700" letter-spacing="-.3">{label}</text>'
            + (f'<text x="28" y="74" font-size="15" style="fill:{SOFT}">Showing the latest 22 weeks</text>' if mobile else "") + foil("ring", w, h, ' opacity=".7"'))
    return page(w, h, body, css, ring(w, h) + f'<linearGradient id="soft"><stop offset="0" stop-color="{GLOW}" stop-opacity="0"/><stop offset=".5" stop-color="{GLOW}" stop-opacity=".16"/><stop offset="1" stop-color="{GLOW}" stop-opacity="0"/></linearGradient>', label)


if __name__ == "__main__":
    assert round(100 * len(PAIRS) / 378) == 58  # the figure in the write-up
    if sys.argv[1:] == ["sky"]:
        out, data = ROOT / "dist", contributions()
        files = {"sky": sky(*data), "sky-mobile": sky(*data, mobile=True)}
    else:
        out, files = ROOT / "holo", {"hero": hero(), "hero-mobile": hero(True), **{k: card(k) for k in CARDS}}
    out.mkdir(exist_ok=True)
    files |= {name + "-still": still(svg) for name, svg in files.items() if "mobile" not in name}
    for name, svg in files.items():
        (out / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(name, len(svg) // 1024, "KB")
