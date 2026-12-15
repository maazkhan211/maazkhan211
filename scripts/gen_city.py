"""Fetch contribution calendar -> docs/data.json and assets/city.svg (neon isometric 3D)."""
import json, os, math, urllib.request, datetime as dt

USER = os.environ.get("GH_USER", "maazkhan211")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")

import subprocess, collections

def _gh(*a):
    env = dict(os.environ)
    if TOKEN: env["GH_TOKEN"] = TOKEN
    return subprocess.run(["gh", "api", "--paginate", *a], capture_output=True, text=True, encoding="utf-8", env=env).stdout

def fetch_full():
    """Every commit on every repo you own (private included) + repo creations, per day."""
    start = dt.date.today() - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.isoweekday() % 7))  # back to Sunday
    cnt = collections.Counter()
    out = _gh("user/repos?affiliation=owner&per_page=100", "-q", ".[]|[.full_name,.created_at]|@tsv")
    for line in out.splitlines():
        name, created = line.split("\t")
        if created[:10] >= start.isoformat(): cnt[created[:10]] += 1
        for d in _gh(f"repos/{name}/commits?author={USER}&since={start.isoformat()}T00:00:00Z&per_page=100", "-q", ".[].commit.author.date").split():
            cnt[d[:10]] += 1
    days = []; d = start
    while d <= dt.date.today():
        days.append({"date": d.isoformat(), "count": cnt.get(d.isoformat(), 0)}); d += dt.timedelta(days=1)
    nz = sorted(x["count"] for x in days if x["count"])
    for x in days:
        c = x["count"]
        x["level"] = 0 if not c else 1 + sum(c > nz[int(len(nz)*q)] for q in (.25, .5, .75)) if nz else 0
    return {"total": sum(x["count"] for x in days), "days": days}

def fetch():
    if os.environ.get("CITY_MODE", "full") == "full":
        try:
            d = fetch_full()
            if d["total"] > 0: return d
        except Exception as e: print("full mode failed:", e)
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://github-contributions-api.jogruber.de/v4/{USER}?y=last", headers={"User-Agent": "city-gen"})))
    return {"total": r["total"]["lastYear"], "days": r["contributions"]}

data = fetch()
os.makedirs("docs", exist_ok=True); os.makedirs("assets", exist_ok=True)
def streaks(ds):
    best = run = 0
    for x in ds:
        run = run + 1 if x["count"] else 0; best = max(best, run)
    cur = 0; i = len(ds) - 1
    if i >= 0 and not ds[i]["count"]: i -= 1  # today not over yet
    while i >= 0 and ds[i]["count"]: cur += 1; i -= 1
    return best, cur
data["longest"], data["current"] = streaks(data["days"])
json.dump(data, open("docs/data.json", "w"))

days = data["days"]
first = dt.date.fromisoformat(days[0]["date"]).isoweekday() % 7  # Sunday=0
mx = max(1, max(d["count"] for d in days))
S = 11.0; C30 = math.cos(math.pi/6); S30 = .5
neon = ["#0d2533", "#0e6f8c", "#14a8c9", "#27d9f2", "#b8fbff"]
def shade(hexc, f):
    h = hexc.lstrip("#"); r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(min(255, int(c*f)) for c in (r, g, b))
items = []
for i, d in enumerate(days):
    idx = i + first; w, dow = divmod(idx, 7)
    h = 2 if d["count"] == 0 else 6 + (d["count"]/mx)*70
    items.append((w+dow, w, dow, h, d))
items.sort(key=lambda t: (t[0], t[1]))
def P(w, dow, z): return ((w-dow)*C30*S, (w+dow)*S30*S - z)
polys = []; minx=miny=1e9; maxx=maxy=-1e9
for n, (_, w, dow, h, d) in enumerate(items):
    c = neon[d["level"]]; a = .82
    pts = {k: P(w+dx, dow+dy, z) for k, (dx, dy, z) in {"a": (0,0,0), "b": (.86,0,0), "c": (.86,.86,0), "d": (0,.86,0), "e": (0,0,h), "f": (.86,0,h), "g": (.86,.86,h), "h": (0,.86,h)}.items()}
    for x, y in pts.values(): minx=min(minx,x); maxx=max(maxx,x); miny=min(miny,y); maxy=max(maxy,y)
    f = lambda *k: " ".join("%.1f,%.1f" % pts[x] for x in k)
    glow = ' class="g"' if d["count"] else ""
    top_anim = f'<animate attributeName="opacity" values="1;.55;1" dur="{2.5+(n%7)*.35:.2f}s" begin="{(n%53)*.12:.2f}s" repeatCount="indefinite"/>' if d["count"] else ""
    polys.append(f'<g{glow}><polygon points="{f("d","c","g","h")}" fill="{shade(c,.45)}"/><polygon points="{f("b","c","g","f")}" fill="{shade(c,.7)}"/><polygon points="{f("e","f","g","h")}" fill="{c}" fill-opacity="{a}">{top_anim}</polygon></g>')
maxy += 14; pad = 30; W = maxx-minx+2*pad; H = maxy-miny+2*pad

def stats_panel(color):
    x = minx - pad + 28; y0 = maxy + pad - 150
    out = ""
    for n, (val, lab) in enumerate([(data["total"], "TOTAL CONTRIBUTIONS"), (data["longest"], "LONGEST STREAK (DAYS)"), (data["current"], "CURRENT STREAK (DAYS)")]):
        y = y0 + n*50
        out += f'<text x="{x:.0f}" y="{y:.0f}" font-family="Segoe UI,Arial,sans-serif" font-size="34" font-weight="800" fill="{color}" class="g">{val}</text><text x="{x:.0f}" y="{y+16:.0f}" font-family="Segoe UI,Arial,sans-serif" font-size="10" letter-spacing="1.5" fill="#5f8ea0">{lab}</text>'
    return out

MN = ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"]
def month_labels():
    out = ""; seen = None
    for i, d in enumerate(days):
        m = int(d["date"][5:7])
        if m != seen and (d["date"][8:10] <= "07"):
            seen = m; w = (i + first) // 7
            x, y = P(w, 8.6, 0)
            out += f'<text x="{x:.0f}" y="{y:.0f}" font-family="Consolas,monospace" font-size="9" letter-spacing="1.5" fill="#5f8ea0">{MN[m-1]}</text>'
    return out

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{minx-pad:.0f} {miny-pad:.0f} {W:.0f} {H:.0f}" width="100%" role="img" aria-label="3D neon contribution city">
<defs><filter id="n" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<radialGradient id="bg" cx=".5" cy=".6" r=".8"><stop offset="0" stop-color="#0a2a36"/><stop offset=".55" stop-color="#06141c"/><stop offset="1" stop-color="#03070b"/></radialGradient></defs>
<style>.g{{filter:url(#n)}}</style>
<rect x="{minx-pad:.0f}" y="{miny-pad:.0f}" width="{W:.0f}" height="{H:.0f}" rx="16" fill="url(#bg)"/>
{"".join(polys)}{month_labels()}
{stats_panel("#d8fbff")}
</svg>'''
open("assets/city.svg", "w", encoding="utf-8").write(svg)
print(data["total"], len(svg))

# ---------- snake-eats-the-city animation ----------
DT = 0.1  # seconds per cell
cells = {}
for (_, w, dow, h, d) in items: cells[(w, dow)] = (h, d)
maxw = max(k[0] for k in cells)
order = []
for w in range(maxw+1):
    rng = range(7) if w % 2 == 0 else range(6, -1, -1)
    for dow in rng:
        if (w, dow) in cells: order.append((w, dow))
D = len(order)*DT
tpos = {c: n for n, c in enumerate(order)}
def top(w, dow): return P(w+.43, dow+.43, cells[(w, dow)][0] + 3)
path = "M" + " L".join("%.1f,%.1f" % top(*c) for c in order)
towers = []
for (_, w, dow, h, d) in items:
    c = neon[d["level"]]; bx, by = P(w, dow, 0)
    def rel(dx, dy, z): x, y = P(w+dx, dow+dy, z); return (x-bx, y-by)
    q = {k: rel(*v) for k, v in {"a": (0,0,0), "b": (.86,0,0), "c": (.86,.86,0), "d": (0,.86,0), "e": (0,0,h), "f": (.86,0,h), "g": (.86,.86,h), "h": (0,.86,h)}.items()}
    f = lambda *k: " ".join("%.1f,%.1f" % q[x] for x in k)
    body = f'<polygon points="{f("d","c","g","h")}" fill="{shade(c,.45)}"/><polygon points="{f("b","c","g","f")}" fill="{shade(c,.7)}"/><polygon points="{f("e","f","g","h")}" fill="{c}" fill-opacity=".85"/>'
    if d["count"]:
        t0 = tpos[(w, dow)]/len(order); t1 = min(.97, t0+.4/D)
        body = f'<g class="g">{body}<animateTransform attributeName="transform" type="scale" values="1 1;1 1;1 .12;1 .12;1 1" keyTimes="0;{t0:.4f};{t1:.4f};.97;1" dur="{D:.1f}s" repeatCount="indefinite"/></g>'
    towers.append(f'<g transform="translate({bx:.1f} {by:.1f})">{body}</g>')
segs = ""
N = 36
for k in range(N-1, -1, -1):
    tt = k/(N-1)
    r = 5.6 if k == 0 else 4.6*(1 - tt*.62)
    # head near-white -> fading cyan tail
    col = "#f4ffff" if k == 0 else ("#b8fbff" if k < 4 else ("#27d9f2" if k < 16 else "#14a8c9"))
    op = 1 if k == 0 else max(.18, 1 - tt*.85)
    begin = 0 if k == 0 else -(D - k*DT*.5)
    face = '<circle cx="-2.1" cy="-.8" r="1.05" fill="#04202b"/><circle cx="2.1" cy="-.8" r="1.05" fill="#04202b"/>' if k == 0 else ""
    halo = f'<circle r="{r*2.6:.1f}" fill="#27d9f2" opacity=".18"/>' if k == 0 else ""
    segs += f'<g class="g" opacity="{op:.2f}">{halo}<ellipse cx="0" cy="{r*.95:.1f}" rx="{r*.9:.1f}" ry="{r*.35:.1f}" fill="#000" opacity=".4"/><circle r="{r:.1f}" fill="{col}"/>{face}<animateMotion dur="{D:.1f}s" begin="{begin:.2f}s" repeatCount="indefinite" path="{path}"/></g>'
svg2 = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{minx-pad:.0f} {miny-pad:.0f} {W:.0f} {H:.0f}" width="100%" role="img" aria-label="A neon snake eating my contribution city">
<defs><filter id="n" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<radialGradient id="bg" cx=".5" cy=".6" r=".8"><stop offset="0" stop-color="#0a2a36"/><stop offset=".55" stop-color="#06141c"/><stop offset="1" stop-color="#03070b"/></radialGradient></defs>
<style>.g{{filter:url(#n)}}</style>
<rect x="{minx-pad:.0f}" y="{miny-pad:.0f}" width="{W:.0f}" height="{H:.0f}" rx="16" fill="url(#bg)"/>
{"".join(towers)}{month_labels()}{segs}
{stats_panel("#d8fbff")}
</svg>'''
open("assets/snake-city.svg", "w", encoding="utf-8").write(svg2)
print("snake", len(svg2), D)
