#!/usr/bin/env python3
"""Refresh this map: snapshot the organization, add this repository, build the site, gfx/field.svg and README.md.

  PYTHONPATH=<repomapper checkout> python3 refresh.py            snapshot, then build
  PYTHONPATH=<repomapper checkout> python3 refresh.py --offline  build from the snapshot already here

Needs repomapper 0.3.0 or later and, for a snapshot, gh logged in. Other private repositories are left out.
"""
import collections, datetime, json, os, sys

from repomapper.build import build
from repomapper.fetch import Api, fetch

ORG, SELF, N = "cypherpunk4096", "map", 4096
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SNAP = os.path.join("snapshots", ORG)


def load(path):
    with open(path) as f:
        return json.load(f)


def save(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
        f.write("\n")


def add_self():
    """fetch leaves private repositories out, this one included: put this one, and only this one, back."""
    repos, graph = load(f"{SNAP}/repos.json"), load(f"{SNAP}/graph.json")
    if any(r["name"] == SELF for r in repos):
        return
    _, me = Api().json(f"repos/{ORG}/{SELF}")
    keep = ("name", "full_name", "html_url", "private", "fork", "description", "language", "homepage",
            "created_at", "pushed_at", "stargazers_count")
    save(f"{SNAP}/repos.json", repos + [{k: me.get(k) for k in keep}])
    save(f"{SNAP}/graph.json", graph + [{"name": SELF, "parent": "", "parent_archived": False}])


def field(year):
    """4096 cells, 128 to a row: one per bit, one per year. Past years filled, this year white, the rest outlined."""
    s, cols = 9, 128
    row, col = divmod(year - 1, cols)
    w, h = cols * s, N // cols * s
    rect = lambda x, y, rw, rh, fill: f'<rect x="{x}" y="{y}" width="{rw}" height="{rh}" fill="{fill}"/>' if rw and rh else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-12 -12 {w + 24} {h + 24}" role="img" '
           f'aria-label="{N} cells, one for each year from 1 to {N}; {year} is lit">'
           f'<defs><pattern id="p" width="{s}" height="{s}" patternUnits="userSpaceOnUse"><rect x="1" y="1" width="7" height="7" fill="#4a3873"/></pattern>'
           f'<pattern id="f" width="{s}" height="{s}" patternUnits="userSpaceOnUse"><rect x="1.5" y="1.5" width="6" height="6" fill="none" stroke="#7a5fb0"/></pattern></defs>'
           f'<rect x="-12" y="-12" width="{w + 24}" height="{h + 24}" rx="8" fill="#100a1c"/>'
           + rect(0, 0, w, row * s, "url(#p)") + rect(0, row * s, col * s, s, "url(#p)")
           + rect((col + 1) * s, row * s, w - (col + 1) * s, s, "url(#f)") + rect(0, (row + 1) * s, w, h - (row + 1) * s, "url(#f)")
           + rect(col * s + 1, row * s + 1, 7, 7, "#fff") + rect(w - s + 1, h - s + 1, 7, 7, "#b58cff") + "</svg>\n")
    with open("gfx/field.svg", "w") as f:
        f.write(svg)


def readme(rs, taken):
    year = int(taken[:4])
    cell = lambda t: (t or "—").replace("|", "\\|")
    o = ["<!-- written by refresh.py: edit that, or cypherpunk4096/repomapper.json, not this file -->",
         f"# {ORG}: its own map\n",
         f"The map of [{ORG}](https://github.com/{ORG}), kept inside it. Internal: this repository is private, and it is on the map too.\n",
         f"![{N} cells, one for each year from 1 to {N}, with {year} lit](gfx/field.svg)\n",
         "| 4096 as a number | 4096 as a date |\n|---|---|",
         f"| 2¹², the next power of two: twice [cypherpunk2048](https://github.com/cypherpunk2048), and a strict superset of it "
         f"| The year [LIQlocker](https://github.com/{ORG}/liqlocker), the ownerless timelock, is dated to: {N - year:,} years from {year} |\n",
         f"**{len(rs)} repositories**: {sum(r['o'] for r in rs)} its own, {sum(not r['o'] for r in rs)} forked. Snapshot {taken}.\n"]
    shelves = collections.OrderedDict()
    for r in rs:
        shelves.setdefault(r["c"], []).append(r)
    for c, sub in shelves.items():
        o.append(f"## {c}\n\n| Repository | What it is | Since |\n|---|---|---|")
        for r in sub:
            what = cell(r["d"]) + (f"{'' if r['d'].endswith('.') else '.'} Forked from [{r['u']}](https://github.com/{r['u']})." if r["u"] else "")
            o.append(f"| [{r['n']}](https://github.com/{ORG}/{r['n']})" + (" · *you are here*" if r["n"] == SELF else "") + f" | {what} | {r['cr']} |")
        o.append("")
    o += ["## In this repository\n",
          "| File | What it is |\n|---|---|",
          "| [site/](site/) | The browsable map. Clone, then open `site/index.html`, or `node site/server.js` |",
          "| [site/llms.txt](site/llms.txt) · [site/cypherpunk4096.xml](site/cypherpunk4096.xml) | The map for machines |",
          "| [cypherpunk4096/repomapper.json](cypherpunk4096/repomapper.json) · [site.json](site.json) · [theme.css](theme.css) | Categories, text and theme |",
          "| [refresh.py](refresh.py) | Takes a new snapshot and rebuilds everything here, this page included |",
          "| [snapshots/](snapshots/) | The GitHub API snapshot the map is built from |\n",
          "The organization's other private repositories are left out: no file here names them.\n",
          "Made with [repomapper](https://github.com/cryptoAGI/repomapper)."]
    with open("README.md", "w") as f:
        f.write("\n".join(o) + "\n")


if "--offline" not in sys.argv:
    fetch(ORG, out="snapshots")
    add_self()
build("site.json")
taken = load(f"{SNAP}/snapshot.json")["taken"][:10]
field(int(taken[:4]))
readme(load(f"site/data/{ORG}.json"), taken)
