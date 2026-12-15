"""Render assets/stats.svg: headline results + language split across public repos."""
import json, os, subprocess, collections

USER = os.environ.get("GH_USER", "maazkhan211")
def gh(*a):
    return subprocess.run(["gh", "api", "--paginate", *a], capture_output=True, text=True, encoding="utf-8").stdout

repos = [r for r in gh(f"users/{USER}/repos?type=owner&per_page=100", "-q", '.[]|select(.fork==false)|.name').split()]
bytes_by = collections.Counter()
for r in repos:
    try: langs = json.loads(gh(f"repos/{USER}/{r}/languages") or "{}")
    except Exception: langs = {}
    bytes_by.update(langs)
total = sum(bytes_by.values()) or 1
top = bytes_by.most_common(4)
other = total - sum(v for _, v in top)
rows = [(k, v/total*100) for k, v in top] + ([("Other", other/total*100)] if other/total > .005 else [])
COL = {"Python": "#27d9f2", "JavaScript": "#f7e463", "TypeScript": "#2f8cff", "HTML": "#ff8a5c", "CSS": "#a78bfa", "Luau": "#34d399", "Jupyter Notebook": "#f59e0b", "Other": "#5f8ea0"}

stats = [("up to 400%", "SURVEY TURNAROUND", "PaveVision vs manual inspection"),
         ("3.5×", "FASTER LOG TRIAGE", "173s → 50s per report"),
         ("259/259", "DEFECTS CAUGHT", "driftgate, 21 public datasets"),
         ("11", "ROAD ASSET DASHBOARDS", "Power BI · ArcGIS · Tableau")]

W, H = 940, 250
o = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Measured results and language split">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0a2a36"/><stop offset=".6" stop-color="#06141c"/><stop offset="1" stop-color="#03070b"/></linearGradient>
<filter id="gl" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="bar"><rect x="590" y="108" width="310" height="12" rx="6"/></clipPath></defs>
<style>text{{font-family:Consolas,'Segoe UI',monospace}}.k{{font-size:11px;letter-spacing:3.5px;font-weight:700;fill:#27d9f2}}.v{{font-size:38px;font-weight:800;fill:#eaffff}}.l{{font-size:11px;letter-spacing:1.6px;font-weight:700;fill:#8fe8f7}}.s{{font-size:10.5px;fill:#5f8ea0}}.t{{font-size:12px;fill:#b7d4dc}}</style>
<rect width="{W}" height="{H}" rx="20" fill="url(#bg)" stroke="#14414f"/>
<rect x="34" y="36" width="3" height="16" fill="#27d9f2"/><text class="k" x="48" y="49">MEASURED RESULTS</text>
'''
for i, (v, l, s) in enumerate(stats):
    x = 48 + (i % 2) * 250; y = 105 + (i // 2) * 95
    o += f'<text class="v" x="{x}" y="{y}" filter="url(#gl)">{v}<animate attributeName="opacity" values="0;1" dur=".8s" begin="{i*.15:.2f}s" fill="freeze"/></text><text class="l" x="{x}" y="{y+22}">{l}</text><text class="s" x="{x}" y="{y+38}">{s}</text>'
o += f'<line x1="552" y1="36" x2="552" y2="214" stroke="#14414f"/><rect x="590" y="36" width="3" height="16" fill="#27d9f2"/><text class="k" x="604" y="49">LANGUAGES</text><text class="s" x="590" y="76">across {len(repos)} public repositories</text>'
x = 590
o += '<g clip-path="url(#bar)">'
for k, p in rows:
    w = 310*p/100
    o += f'<rect x="{x:.1f}" y="108" width="{w:.1f}" height="12" fill="{COL.get(k,"#5f8ea0")}"><animate attributeName="width" from="0" to="{w:.1f}" dur="1.2s" fill="freeze"/></rect>'; x += w
o += '</g>'
for n, (k, p) in enumerate(rows):
    cx = 590 + (n % 2) * 160; cy = 152 + (n // 2) * 26
    o += f'<circle cx="{cx+5}" cy="{cy-4}" r="5" fill="{COL.get(k,"#5f8ea0")}"/><text class="t" x="{cx+18}" y="{cy}">{k} {p:.0f}%</text>'
o += '</svg>'
open("assets/stats.svg", "w", encoding="utf-8").write(o)
print(rows)
