#!/usr/bin/env python3
"""Refresh this map: snapshot the organization, build the site, gfx/field.svg, README.md and the two llms.txt files.

  PYTHONPATH=<repomapper checkout> python3 refresh.py            snapshot, then build
  PYTHONPATH=<repomapper checkout> python3 refresh.py --offline  build from the snapshots already here
  PYTHONPATH=<repomapper checkout> python3 refresh.py --tools    snapshot eXcomm again too (about 80 calls)

Needs repomapper 0.4.0 or later and, for a snapshot, gh logged in. Public repositories only.
"""
import collections, json, os, re, sys

from repomapper.build import build
from repomapper.fetch import fetch

ORG, SELF, N, TOOLS = "cypherpunk4096", "map", 4096, "eXcomm"
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SNAP = os.path.join("snapshots", ORG)


def load(path):
    with open(path) as f:
        return json.load(f)


# The thanks, and what the work drew. The two counts are the author's tribute, not a measurement; WATTS is an assumption.
DEVELOPERS, HOURS, WATTS = 100_000, 1_000_000, 100
KW_EACH = WATTS / 1000
KW_ALL = DEVELOPERS * KW_EACH
KWH = HOURS * KW_EACH


def first_sentence(r):
    """A description short enough to read at a glance."""
    d = r["d"] or "the organization's profile: the standard in brief"
    return re.split(r"(?<=[^.\s])\.\s", d)[0].rstrip(".")


def llms(rs, taken, ts, tabs):
    raw = lambda n: f"https://raw.githubusercontent.com/{ORG}/{n}/HEAD/" + ("profile/README.md" if n == ".github" else "README.md")
    o = [f"# {ORG}\n",
         f"> The next power of two. {N} is a number (2^12) and a date (the year {N}). A strict superset of cypherpunk2048: "
         "determinism as identity, zero dependencies, verification over trust, precision without approximation, quantum compliance.\n",
         f"Fast read for agents: every public repository of https://github.com/{ORG}, one line each, as of {taken}. "
         f"Each link is the README as plain text; the repository itself is https://github.com/{ORG}/<name>.\n"]
    shelves = collections.OrderedDict()
    for r in rs:
        shelves.setdefault(r["c"], []).append(r)
    for c, sub in shelves.items():
        o.append(f"## {c}\n")
        o += [f"- [{r['n']}]({raw(r['n'])}): {first_sentence(r)}" + (f" (fork of {r['u']})" if r["u"] else "") for r in sub]
        o.append("")
    base = f"https://raw.githubusercontent.com/{ORG}/{SELF}/main/site"
    o += ["## Communication tools reference\n",
          f"- [{TOOLS}](https://raw.githubusercontent.com/{ORG}/{SELF}/main/{TOOLS}/llms.txt): {len(ts)} tools, one line each with the upstream link. "
          + " ".join(f"{t['name']}: {'; '.join(t['categories'])}." for t in tabs) + "\n"]
    o += ["## Thanks\n",
          f"To the {DEVELOPERS:,} developers and the million man-hours that made this possible. At an assumed {WATTS} W a "
          f"workstation: {KW_EACH:g} kW each, {KW_ALL:,.0f} kW ({KW_ALL / 1000:g} MW) all at once, {KWH:,.0f} kWh ({KWH / 1000:g} MWh) over the million hours.\n",
          "## Optional\n",
          f"- [Full reference]({base}/llms.txt): dates, counts, categories and fields",
          f"- [JSON]({base}/data/{ORG}.json): one object per repository",
          f"- [XML]({base}/{ORG}.xml): the same catalogue as XML",
          "- [cypherpunk2048](https://github.com/cypherpunk2048): the standard this one stands on"]
    with open("llms.txt", "w") as f:
        f.write("\n".join(o) + "\n")


def shelves_of(rs):
    out = collections.OrderedDict()
    for r in rs:
        out.setdefault(r["c"], []).append(r)
    return out


def tools_llms(ts, tabs):
    """eXcomm/llms.txt: one line per tool, linked to the upstream project where it is still there."""
    o = [f"# {TOOLS}: communication tools reference\n",
         f"> {len(ts)} repositories gathered from 2015 to 2022 by {TOOLS}, the easy X communications machine, sorted by what they do. "
         "Each link is the upstream project where it is still there, otherwise the copy.\n",
         "These are historical copies. For encryption and anything that faces a network, use the upstream project's current release.\n"]
    shelves = shelves_of(ts)
    for t in tabs:
        for c in t["categories"]:
            o.append(f"## {t['name']}: {c}\n")
            for r in shelves[c]:
                d = first_sentence(r) if r["d"] else ""
                note = " (upstream archived)" if r["u"] and r.get("a") else " (copy only)" if not r["u"] and not r["o"] else ""
                o.append(f"- [{r['n']}](https://github.com/{r['u'] or TOOLS + '/' + r['n']})" + (f": {d}" if d else "") + note)
            o.append("")
    with open(f"{TOOLS}/llms.txt", "w") as f:
        f.write("\n".join(o))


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


def readme(rs, taken, ts, tabs):
    year = int(taken[:4])
    cell = lambda t: (t or "—").replace("|", "\\|")
    o = ["<!-- written by refresh.py: edit that, or cypherpunk4096/repomapper.json, not this file -->",
         f"# {ORG}: the map\n",
         f"The map of [{ORG}](https://github.com/{ORG}), kept inside it: every public repository of the organization, this one included.\n",
         f"**Open the map:** <https://{ORG}.github.io/{SELF}/>\n",
         f"**Agents:** read [llms.txt](https://raw.githubusercontent.com/{ORG}/{SELF}/main/llms.txt) first. It is one line and one link per repository.\n",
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
    n = collections.Counter(r["c"] for r in ts)
    o += ["## Communication tools reference\n",
          f"[{TOOLS}](https://github.com/{TOOLS}), *the easy X communications machine*: {len(ts)} repositories gathered from 2015 to 2022, sorted by what they do. "
          f"**[Open the board](https://{ORG}.github.io/{SELF}/site/{TOOLS}.html)**: tabs, accordion shelves, sorting, and a kit you drag tools into. "
          f"Agents: [{TOOLS}/llms.txt]({TOOLS}/llms.txt).\n",
          "| Tab | Shelves |\n|---|---|"]
    o += [f"| **{t['name']}** | " + " · ".join(f"{c} ({n[c]})" for c in t["categories"]) + " |" for t in tabs]
    o += ["\nThese are historical copies. For encryption and anything that faces a network, use the upstream project's current release.\n"]
    o += ["## Thanks\n",
          f"To the **{DEVELOPERS:,} developers** and the **million man-hours** that went into making this possible: the people who wrote "
          "Bitcoin Core, the compilers, the libraries, the standards and the tools this work stands on. Thank you.\n",
          "That work ran on electricity:\n",
          "| | In kW | In MW |\n|---|---:|---:|",
          f"| Power: one developer's workstation | {KW_EACH:g} kW | {KW_EACH / 1000:g} MW |",
          f"| Power: all {DEVELOPERS:,} at once | {KW_ALL:,.0f} kW | {KW_ALL / 1000:g} MW |",
          f"| Energy: the million hours | {KWH:,.0f} kWh | {KWH / 1000:g} MWh |\n",
          f"The developers and the hours are a tribute in round numbers, not a count. The electricity follows from them at an assumed {WATTS} W a "
          "workstation. kW and MW measure power; kWh and MWh measure the energy used over time.\n",
          "## In this repository\n",
          "| File | What it is |\n|---|---|",
          "| [llms.txt](llms.txt) | The fast read for agents: one line per repository |",
          "| [site/](site/) | The browsable map. Online at <https://cypherpunk4096.github.io/map/>, or clone and open `site/index.html` |",
          "| [site/llms.txt](site/llms.txt) · [site/cypherpunk4096.xml](site/cypherpunk4096.xml) | The full map for machines |",
          f"| [{TOOLS}/]({TOOLS}/) | The communication tools reference: its categories, and [llms.txt]({TOOLS}/llms.txt) for agents |",
          "| [cypherpunk4096/repomapper.json](cypherpunk4096/repomapper.json) · [site.json](site.json) · [theme.css](theme.css) | Categories, text and theme |",
          "| [refresh.py](refresh.py) | Takes a new snapshot and rebuilds everything here, this page included |",
          "| [snapshots/](snapshots/) | The GitHub API snapshots the maps are built from |\n",
          "Made with [repomapper](https://github.com/cryptoAGI/repomapper). Licence: [BANKON](LICENSE), [MIT](LICENSE.MIT) tier; each mapped repository keeps its own."]
    with open("README.md", "w") as f:
        f.write("\n".join(o) + "\n")


if "--offline" not in sys.argv:
    fetch(ORG, out="snapshots")
if "--tools" in sys.argv:
    fetch(TOOLS, out="snapshots")
build("site.json")
taken = load(f"{SNAP}/snapshot.json")["taken"][:10]
field(int(taken[:4]))
rows = load(f"site/data/{ORG}.json")
ts = load(f"site/data/{TOOLS}.json")
with open(f"site/data/{TOOLS}.js") as f:
    tabs = json.loads(re.search(r'"groups": (\[.*?\}\])', f.read())[1])
readme(rows, taken, ts, tabs)
llms(rows, taken, ts, tabs)
tools_llms(ts, tabs)
