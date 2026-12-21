#!/usr/bin/env python3
# Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE.
"""Builds Suci_JIRA_Traceability.xlsx from Suci's own records: product document, sprint plan, contracts, changelogs, tags and commits (main).

  uv run --no-project --with openpyxl --with scikit-learn tools/suci_jira_traceability.py ~/IdeaProjects/suchi-platform Suci_JIRA_Traceability.xlsx

Run again on an existing workbook, it keeps every ID, every Jira key and every Epic ID in it, and gives new items the next numbers.
Before a run, set SUCI_DONE to the last finished sprint. Every row names the file and line, or the commit, it came from.
"""
import re, subprocess, sys, collections, datetime as dt
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L

ROOT, OUT = Path(sys.argv[1]).expanduser(), Path(sys.argv[2])
PLAN = Path(__file__).resolve().parent.parent / "product/Suci_Sprint_Plan.md"
PRODUCTS = [("suci-server", "Suci Server"), ("suci-ui", "Suci Console"), ("suci-ml", "Suci ML"), ("suci-packs", "Suci Packs"), ("suci-lake", "Suci Lake"),
    ("suci-tools", "Suci Tools"), ("suci-testdata", "Suci Test Data"), ("suci-platform", "Suci Platform"), ("suchi-docs", "Suci Docs")]
SEEDED = {"suci-lake": r"0\.9", "suci-tools": r"1\.\d"}                      # Drishti's own releases, in the changelogs these two were seeded with
AREAS = [
    ("Directory, stacks and addressing", r"directory|\bstacks?\b|call number|\bdn\b|ltree|library_nodes|\bwing|\bnode move|volume"),
    ("Access control, roles and approvals", r"\bacl|access control|\brole|grant|permission|maker.checker|approv|entitle|library card|\bscim|group|principal|authority|separation"),
    ("Sign-in, keys and sessions", r"sign.?in|session|password|\btoken|personal key|api key|cookie"),
    ("Leakage and timing safety", r"leak|timing|k-?s test|hidden|probe|\b404"),
    ("Editions, publishing and Hold Shelf", r"edition|publish|publication|quarantin|hold shelf|supersede|visibility"),
    ("Trust: signing, encryption and shredding", r"\bsign(ed|ing|ature)|ml-dsa|encrypt|envelope|shred|\bkms|crypto|master.key|hash.chain"),
    ("Lake storage and Object Lock", r"\blake\b|delta|iceberg|object lock|parquet|\bs3\b|aerospike"),
    ("Receiving Dock and ingest", r"\bdock|ingest|saga|upload|acquisition|work queue"),
    ("Extraction: Tier 1 and Tier 2", r"tier.?1|tier.?2|gliner|extract|mention|identifier|onnx"),
    ("Tier 3 LLM gateway", r"tier.?3|\bllm|gateway|budget|redact|grounding|prompt"),
    ("Facts and document tables", r"\bfacts?\b|quantit|document table"),
    ("Ontology and SHACL", r"ontolog|shacl|linkml|\bowl\b|binding|vocabular"),
    ("Knowledge graph and SPARQL", r"graph|sparql|\brdf|domain kg|\bquads?|bulk load|slice|neighbourhood"),
    ("Graph Lens and epoch caches", r"\blens\b|epoch|visiblenow|outbox|cursor"),
    ("Search and embeddings", r"\bsearch|embedding|bm25|vector|chunk"),
    ("Agents and MCP", r"\bmcp|\bagents?\b"),
    ("Console screens", r"console|screen|\bui\b|rachana|elements|theme|sidebar|\bpage\b"),
    ("Cluster and resilience", r"cluster|failover|\blease|gossip|heartbeat|replica|fenc"),
    ("Audit, records and compliance", r"audit|retention|legal hold|dora|gdpr|osfi|17a-4"),
    ("Administration, API and CLI", r"\badmin|suci-admin|\brest\b|\bapi\b|idempoten|config|openapi"),
    ("Benchmark and performance", r"benchmark|\bbench|throughput|performance|faster|latency"),
    ("Documentation and design", r"\bdocs?\b|contract|sprint plan|design|readme|changelog|diagram|analysis"),
    ("Build, licences and release", r"\bbuild|maven|licen[cs]e|sbom|notice|dependen|\btests?\b|enforcer|seed|version"),
]
RX = [(a, re.compile(p, re.I)) for a, p in AREAS]
SUCI_DONE = 10                                                                # the last finished Suci sprint
PENDING = "r2 (not tagged yet)"
OTHER = "General enhancements"

def git(repo, *a):
    return subprocess.run(["git", "-C", str(ROOT / repo), *a], capture_output=True, text=True, errors="replace").stdout

def plain(s):
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    return re.sub(r"\s+", " ", re.sub(r"\*\*|`|(?<!\w)\*(?=\S)|(?<=\S)\*(?!\w)|^#+ ", "", s)).strip()

def cell(s):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)

def summary(text):
    m = re.match(r"\s*\*\*(.+?)\*\*", text, re.S)
    t = plain(m.group(1)) if m and len(plain(m.group(1))) >= 12 else plain(text)
    if not m or len(t) > 200:
        parts = re.split(r"(?<=[A-Za-z0-9)\]])([.;:])(?=\s)", t); t = parts[0]
        for sep, more in zip(parts[1::2], parts[2::2]):                        # "Added: ..." alone says nothing: take the next words too
            if len(t) >= 32: break
            t += sep + more
    elif len(t) < 32 and len(plain(text)) > len(t) + 20:
        rest = plain(text)[len(t):].lstrip(" .:;,"); t = t.rstrip(".:; ") + ": " + re.split(r"(?<=[a-z0-9)\]])[.;](?=\s)", rest)[0]
    t = t.rstrip(".:; ")
    return t if len(t) <= 240 else t[:237].rsplit(" ", 1)[0] + "..."

def area(title, body="", among=None):
    best, score = OTHER, 0
    for a, rx in RX:
        if among and a not in among:
            continue
        s = 4 * len(set(x.group(0).lower() for x in rx.finditer(title))) + min(3, len(set(x.group(0).lower() for x in rx.finditer(body[:600]))))
        if s > score:
            best, score = a, s
    return best

def blocks(text):
    """(line, indent, kind, text) for headings, bullets, numbered items and paragraphs; fenced code and comments are dropped."""
    out, cur, fence, comment = [], None, False, False
    for n, raw in enumerate(text.splitlines(), 1):
        if comment:
            comment = "-->" not in raw
            continue
        if raw.lstrip().startswith("<!--"):
            comment, cur = "-->" not in raw, None
            continue
        if raw.lstrip().startswith("```"):
            fence, cur = not fence, None
            continue
        if fence or not raw.strip():
            cur = None if not fence else cur
            continue
        h = re.match(r"(#{1,5}) (.*)", raw)
        b = re.match(r"(\s*)(?:[-*]|\d+\.) +(.*)", raw)
        if h:
            out.append([n, len(h[1]), "h", h[2]]); cur = None
        elif b:
            cur = [n, len(b[1]), "b", b[2]]; out.append(cur)
        elif raw.lstrip().startswith("|"):
            cur = None
        elif cur:
            cur[3] += " " + raw.strip()
        else:
            cur = [n, len(raw) - len(raw.lstrip()), "p", raw.strip()]; out.append(cur)
    return out

def itype(title, section):
    t = title.lower()
    if re.search(r"^fix(ed|es)?\b|\bfixed\b|^bug", t) or re.match(r"(bug )?fix", section.lower()): return "Bug"
    if re.search(r"known (limitation|issue)|limitation", section.lower() + " " + t[:40]): return "Task"
    if re.match(r"(docs?|documentation|tests?|build|for contributors|housekeeping)\b", t) or re.match(r"(docs?|documentation|tests?|build|guards)\b", section.lower()): return "Task"
    return "Story"

stories, subs, releases, commits = [], [], [], []

# --- what the workbook already holds: its IDs, Jira keys and epics stay ----------------------------------------------------------------------
OLD = {}                                                                       # sheet -> key -> [rows], in order, taken one by one
def remember(name, key):
    d = OLD[name] = collections.defaultdict(list)
    if OUT.exists() and name in old.sheetnames:
        it = old[name].iter_rows(values_only=True); head = next(it)
        for row in it: x = dict(zip(head, row)); d[key(x)].append(x)
if OUT.exists(): old = load_workbook(OUT, read_only=True, data_only=True)
origin = lambda src: re.split(r"[/@]", src)[0]
remember("Epics", lambda x: x["Epic Name"])
remember("Built Features", lambda x: (origin(x["Source"]), x["Summary"]))
remember("Planned Features", lambda x: (origin(x["Source"]), x["Summary"]))
remember("Sub-tasks", lambda x: (x["Parent ID"], x["Summary"]))
remember("Requirements", lambda x: x["Feature ID"])
KEY = "Jira Key (fill in)"
def number(name, items, key, idcol, fmt):
    """Gives each item its old ID and Jira key, or the next free number."""
    top = max([int(re.search(r"(\d+)$", x[idcol])[1]) for v in OLD[name].values() for x in v], default=0)
    for s in items:
        was = OLD[name][key(s)].pop(0) if OLD[name].get(key(s)) else None
        if was: s["id"], s["jira"], s["was"] = was[idcol], was[KEY], was
        else: top += 1; s["id"], s["jira"] = fmt % top, None

# --- built work: changelogs --------------------------------------------------------------------------------------------------------------
for repo, product in PRODUCTS:
    tags = {}
    for l in git(repo, "for-each-ref", "refs/tags", "--sort=creatordate", "--format=%(refname:short)|%(creatordate:short)").splitlines():
        t, d = l.split("|"); tags[t] = d
    seen = {}
    for sha in git(repo, "rev-list", "main").split(): seen[sha] = "Unreleased"
    for t in tags:
        for sha in git(repo, "rev-list", t).split():
            if seen.get(sha, "Unreleased") == "Unreleased": seen[sha] = t
    raw = git(repo, "log", "main", "--no-merges", "--name-only", "--date=short", "--format=%x1e%H%x1f%ad%x1f%s%x1f%b%x1f")
    for rec in raw.split("\x1e")[1:]:
        sha, d, s, body, files = rec.split("\x1f")
        fs = [f for f in files.split("\n") if f.strip()]
        mods = collections.Counter(f.split("/")[0] if "/" in f else "(root)" for f in fs)
        commits.append(dict(repo=repo, product=product, sha=sha, date=d, subject=s, body=body, release=seen.get(sha, "Unreleased"), files=len(fs),
            tests=[f for f in fs if re.search(r"(^|/)(tests?|it|conformance)/|Test\.java$|test_[^/]*\.py$|\.test\.", f)], mods=[m for m, _ in mods.most_common(3)]))
    blame = {}
    for m in re.finditer(r"^\^?([0-9a-f]+)\s.*?(\d{4}-\d{2}-\d{2}) +(\d+)\)", git(repo, "blame", "--date=short", "--abbrev=40", "-s", "main", "--", "CHANGELOG.md") and git(repo, "blame", "--date=short", "--abbrev=40", "main", "--", "CHANGELOG.md"), re.M): blame[int(m[3])] = (m[1][:40], m[2])
    first = min((c["date"] for c in commits if c["repo"] == repo), default="")
    text = git(repo, "show", "main:CHANGELOG.md")
    rel, date, section, parent, pending, order = None, None, "", None, None, []
    def add(n, txt):
        return dict(product=product, repo=repo, release=rel, date=date, section=section, text=txt, title=summary(txt), src=f"{repo}/CHANGELOG.md:{n}", line=n)
    mine = []
    for n, ind, k, txt in blocks(text):
        if k == "h" and ind == 1: continue
        if k == "h" and ind == 2:
            head = plain(txt); m = re.search(r"(\d{4}-\d{2}-\d{2})", head)
            rel = re.split(r" \(| — |: ", head)[0].strip(); date = m[1] if m else None; section = ""
            parent = None; pending = None
            if rel.startswith("Unreleased"): rel = head
            if re.match(SEEDED.get(repo, "$^"), rel): rel = None; continue
            order.append([product, rel, date, head, n])
        elif rel is None: continue
        elif k == "h":
            section = plain(txt); parent = None; pending = (n, section)
        elif k == "p":
            if pending and len(plain(txt)) > 40 and not txt.startswith("_"):     # a section told as prose, not as a list
                s = add(pending[0], f"**{pending[1]}.** {txt}"); s["prose"] = True; mine.append(s); parent = None; pending = None
            elif not pending and ind == 0 and re.match(r"\*\*", txt): mine.append(add(n, txt)); parent = mine[-1]
        else:
            if ind == 0 or parent is None:
                if len(plain(txt)) < 8: continue
                parent = add(n, txt); mine.append(parent); pending = None
            else:
                subs.append(dict(parent=parent, text=txt, title=summary(txt), src=f"{repo}/CHANGELOG.md:{n}"))
    last = None                                                                # an undated heading takes the date of the release above it
    for o in order:
        o.append("" if o[2] else "date taken from the release listed above it"); o[2] = o[2] or last or first; last = o[2]
    dates = {o[1]: o[2] for o in order}
    for s in mine:
        sha, s["date"] = blame.get(s["line"], ("", dates[s["release"]])); s["wrote"] = sha; s["fix"] = "r1" if seen.get(sha) == "r1" else PENDING
    if not mine:                                                               # no changelog: each commit that builds something is a story
        for c in commits:
            if c["repo"] == repo and len(c["subject"]) > 15 and not re.match(r"(merge|wip|docs?|readme|typo|bump|drishti jira|remove the drishti|traceability|jira tracker|sprint plan and jira)\b", c["subject"], re.I):
                body = c["subject"] + (". " + plain(c["body"]) if c["body"].strip() else "")
                s = dict(product=product, repo=repo, release=c["release"], date=c["date"], section="", text=body, title=summary(c["subject"]), src=f"{repo}@{c['sha'][:10]}", line=0, own=c["sha"], fix="r1" if c["release"] == "r1" else PENDING)
                mine.append(s)
        for t, d in tags.items(): order.append([product, t, d, "Git tag (no changelog)", None, ""])
    stories += mine; releases += order

for s in stories:
    s["type"] = itype(s["title"], s["section"])
    s["status"] = "Done"
    if s["repo"] == "suchi-docs": s["type"] = "Task"

# --- planned work ------------------------------------------------------------------------------------------------------------------------
planned = []
SKIP = re.compile(r"^(\d+(\.\d+)*\.?\s*)?(contents|summary|sources|references|scope|principles|decisions|open questions|why|status|how every sprint runs|roadmap|where we are|where drishti is|what exists|mock-?ups|tests?|appendix|risks|recommendation|background|what others do|what a figma|what is wrong|what it is for|measured|the shape|the bold|the acceptance|acceptance|glossary|effort|verdict|alternatives|order of|comparison|overview|introduction|where |how |who |principle|licen|review|the answer|related|risks and|recommend|steps$|build plan|a design|not in|out of scope|limits$|vocabulary|terms)", re.I)
def plan(product, repo, path, theme, title, txt, n, target, kind):
    planned.append(dict(product=product, repo=repo, theme=theme, title=title, text=txt, src=f"{repo}/{path}:{n}", target=target, kind=kind, type="Story"))
suci, rel = [], ""
for n, l in enumerate(PLAN.read_text().splitlines(), 1):
    if l.startswith("## "): rel = plain(l)
    x = re.match(r"\| (S\d+(?:–S\d+)?) \| (.*) \|(?: (.*?) \|)?\s*$", l)
    if not x: continue
    work, feats = (x[2], x[3]) if x[3] is not None else (x[2].rsplit(" | ", 1) + [""])[:2]
    if not re.search(r"F-[A-Z]", feats): work, feats = x[2] + (" " + x[3] if x[3] else ""), " ".join(re.findall(r"F-[A-Z]+-\d+", l))
    feats = feats.strip(" |—"); num = int(re.search(r"\d+", x[1])[0]); carried = re.search(r"\*\*Carried into (S\d+):\*\* (.*)", work)
    done = num <= SUCI_DONE
    if carried and int(carried[1][1:]) > SUCI_DONE:
        for part in re.split(r";\s+(?![^(]*\))|\. (?=Before)", carried[2].split("**Closed")[0]): plan("Suci Server", "suchi-docs", "product/Suci_Sprint_Plan.md", f"Carried into {carried[1]}", summary(part[:1].upper() + part[1:]), part, n, carried[1], "Sprint plan: carried over")
    for part in re.split(r";\s+(?![^(]*\))", work.split("· **done")[0]):
        part = part.strip(" ·|")
        if len(part) < 6: continue
        suci.append([rel, x[1], summary(part), plain(part), feats, "Done" if done else "To Do", f"suchi-docs/product/Suci_Sprint_Plan.md:{n}"])
        if not done and not ((PLAN.parent.parent / f"design/{x[1]}_Contract.md").exists() and rel.startswith("R")):
            plan("Suci Server", "suchi-docs", "product/Suci_Sprint_Plan.md", rel, summary(part), part + (f" Feature IDs: {feats}." if feats else ""), n, x[1], "Sprint plan")
SKIPC = re.compile(r"owner decisions|evidence|lanes|risks|deferred|carried", re.I)
for f in sorted((PLAN.parent.parent / "design").glob("S*_Contract.md")):       # a sprint with a contract: its sections are the stories, their points the sub-tasks
    sp = f.name.split("_")[0]; parent = None
    if int(sp[1:]) <= SUCI_DONE: continue
    bl = blocks(f.read_text()); name = re.sub(r"^Sprint \d+ contract: ", "", plain(bl[0][3]))
    for i, (n, ind, k, txt) in enumerate(bl):
        if k == "h":
            h = re.sub(r"^\d+[a-z]?\.\s+", "", plain(txt)); parent = None
            if ind != 2 or SKIPC.search(h): continue
            told = " ".join(plain(b[3]) for b in bl[i + 1:next((j for j in range(i + 1, len(bl)) if bl[j][2] == "h" and bl[j][1] <= 2), len(bl))])
            plan("Suci Server", "suchi-docs", "design/" + f.name, f"{sp}: {name}", h[:240], told, n, sp, "Sprint contract"); parent = planned[-1]
        elif k == "b" and ind == 0 and parent is not None and len(plain(txt)) > 15:
            subs.append(dict(parent=parent, text=txt, title=summary(txt), src=f"suchi-docs/design/{f.name}:{n}"))
reqs, group = [], ""
DOC = PLAN.parent / "Suci_Product_Document.md"
for n, l in enumerate(DOC.read_text().splitlines(), 1):
    if l.startswith("#"): group = plain(l)
    h = re.match(r"#+ (F-[A-Z]+-\d+) (.*?)\s*(?:\*\*\[.*)? · ([^·]*)$", l)   # a signature feature has a section of its own
    if h and h[1] not in {q["fid"] for q in reqs}: reqs.append(dict(fid=h[1], text=plain(h[2]), rel=plain(h[3]), group="Signature features", src=f"suchi-docs/product/{DOC.name}:{n}"))
    m = re.match(r"\| \**(F-[A-Z]+-\d+)\** \| (.*) \| ([^|]*) \|\s*$", l)
    if m and m[1] not in {q["fid"] for q in reqs}: reqs.append(dict(fid=m[1], text=plain(m[2]), rel=plain(m[3]), group=group, src=f"suchi-docs/product/{DOC.name}:{n}"))
def named(fid, feats):                                                         # "F-LAKE-01/02" and "F-RM-01..03" name several
    for fam, nums in re.findall(r"(F-[A-Z]+)((?:-\d+)(?:(?:/|\.\.)\d+)*)?", feats):
        if not nums:                                                           # "F-RBAC" alone names the whole family
            if fid.rsplit("-", 1)[0] == fam: return True
            continue
        n = [int(x) for x in re.findall(r"\d+", nums)]; n = range(n[0], n[-1] + 1) if ".." in nums else n
        if fid in {f"{fam}-{x:02d}" for x in n}: return True
    return False

# --- epics -------------------------------------------------------------------------------------------------------------------------------
for s in stories: s["area"] = area(s["title"] + " " + s["section"], s["text"])
count = collections.Counter((s["product"], s["area"]) for s in stories)
for s in stories:
    if count[s["product"], s["area"]] < 3:                                     # too small for an epic of its own: the nearest larger one
        big = [a for (p, a), c in count.items() if p == s["product"] and c >= 3]
        s["area"] = area(s["title"], s["text"], big) if big else OTHER
prod = [p for _, p in PRODUCTS]; names = [a for a, _ in AREAS] + [OTHER]
epics = {}
for p in prod:
    for a in names:
        if any(s["product"] == p and s["area"] == a for s in stories):
            epics[p, a] = dict(name=f"{p}: {a}", product=p, area=a, horizon="Built")
for s in stories: s["epic"] = epics[s["product"], s["area"]]
for s in planned:
    key = (s["product"], "PLAN", s["theme"])
    if key not in epics: epics[key] = dict(name=f"[Planned] {s['product']}: {s['theme']}"[:240], product=s["product"], area=s["theme"], horizon="Planned")
    s["epic"] = epics[key]
rank = {p: i for i, p in enumerate(prod)}
stories.sort(key=lambda s: (s["date"] or "", rank[s["product"]], s["line"]))
number("Epics", epics.values(), lambda e: e["name"], "Epic ID", "SUCI-E%03d")
number("Built Features", stories, lambda s: (s["repo"], s["title"]), "Issue ID", "SUCI-%05d")
number("Planned Features", planned, lambda s: (s["repo"], s["title"]), "Issue ID", "SUCI-P%04d")
byid = {e["id"]: e for e in epics.values()}
for s in stories + planned:
    if s.get("was"): s["epic"] = byid.get(s["was"]["Epic ID"], s["epic"])     # an issue moved by hand stays where it was put
for s in subs: s["id"] = None
nth = collections.Counter(); subs = [s for s in subs if s["parent"].get("id")]
for v in OLD["Sub-tasks"].values():
    for x in v: nth[x["Parent ID"]] = max(nth[x["Parent ID"]], int(x["Sub-task ID"].rsplit(".", 1)[1]))
for s in subs:
    pid = s["parent"]["id"]; was = OLD["Sub-tasks"].get((pid, s["title"]))
    if was: x = was.pop(0); s["id"], s["jira"] = x["Sub-task ID"], x[KEY]
    else: nth[pid] += 1; s["id"], s["jira"] = f"{pid}.{nth[pid]}", None

# --- commits to stories: the most similar wording in the same repository, in the weeks before the release that tells it -----------------------
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np
day = lambda d: dt.date.fromisoformat(d).toordinal()
for s in stories:                                                              # the commit that wrote the changelog line
    c = next((c for c in commits if c["sha"] == s.get("wrote")), None)
    if c: s.setdefault("commits", []).append(dict(c, sim=1.0)); c.setdefault("story", s); c["conf"], c["sim"] = "Exact", 1.0
for repo, _ in PRODUCTS:
    ss = [s for s in stories if s["repo"] == repo]; cs = [c for c in commits if c["repo"] == repo]
    if not ss or not cs: continue
    own = {s["own"]: s for s in ss if "own" in s}
    if own:
        for c in cs:
            if c["sha"] in own: c["story"], c["conf"], c["sim"] = own[c["sha"]], "Exact", 1.0
        continue
    vec = TfidfVectorizer(stop_words="english", sublinear_tf=True, min_df=1, token_pattern=r"[A-Za-z][A-Za-z0-9]{2,}").fit([s["text"] for s in ss] + [c["subject"] for c in cs])
    S = vec.transform([s["text"] + " " + s["title"] for s in ss]); C = vec.transform([c["subject"] + " " + c["body"][:600] for c in cs]); sd = np.array([day(s["date"]) for s in ss])
    for i in range(0, len(cs), 500):
        M = (C[i:i + 500] @ S.T).toarray()
        for j, row in enumerate(M):
            c = cs[i + j]; cd = day(c["date"]); row = np.where((sd >= cd - 2) & (sd <= cd + 35), row, 0); k = int(row.argmax()); v = float(row[k])
            if v >= 0.25 and "story" not in c: c["story"], c["conf"], c["sim"] = ss[k], "High" if v >= 0.45 else "Medium", round(v, 2)
for c in commits:
    s = c.get("story")
    if s:
        if c["sha"] not in {x["sha"] for x in s.setdefault("commits", [])}: s["commits"].append(c)
        c["epic"] = s["epic"]
    else:
        among = [k[1] for k, e in epics.items() if k[0] == c["product"] and e["horizon"] == "Built"]
        a = area(c["subject"], c["body"], among); c["epic"] = epics.get((c["product"], a)) or epics[c["product"], among[-1]]

# --- workbook ----------------------------------------------------------------------------------------------------------------------------
wb = Workbook(); F = "Arial"; HEAD = PatternFill("solid", fgColor="1F3864"); INPUT = PatternFill("solid", fgColor="FFF2CC")
FORMULA = re.compile(r"=(COUNTIFS?|SUM)\([^ ]*('|\$|[A-Z]\d)")
def sheet(name, cols, rows, inputs=()):
    ws = wb.create_sheet(name); ws.append([c for c, _ in cols])
    for r in rows: ws.append([cell(v) if isinstance(v, str) else v for v in r])
    f, top = Font(name=F, size=9), Alignment(vertical="top", wrap_text=False)
    for row in ws.iter_rows(min_row=2):
        for x in row:
            x.font = f; x.alignment = top
            if x.data_type == "f" and not (name in ("Epics", "Releases", "Coverage Matrix") and FORMULA.match(x.value)): x.data_type = "s"    # text that starts with "="
    for i, (c, w) in enumerate(cols, 1):
        h = ws.cell(1, i); h.font = Font(name=F, size=10, bold=True, color="FFFFFF"); h.fill = HEAD; h.alignment = Alignment(vertical="center", wrap_text=True); ws.column_dimensions[L(i)].width = w
        if c in inputs:
            h.fill = PatternFill("solid", fgColor="BF8F00")
            for r in range(2, ws.max_row + 1): ws.cell(r, i).fill = INPUT
    ws.freeze_panes = "C2"; ws.auto_filter.ref = ws.dimensions; ws.row_dimensions[1].height = 30
    return ws
def desc(s): return (plain(s["text"]))[:8000]
J = "Jira Key (fill in)"
el = list(epics.values()); ns, nc, nsub, np_ = len(stories) + 1, len(commits) + 1, len(subs) + 1, len(planned) + 1
def erow(i, e):
    r = i + 2; tab = "Built Features" if e["horizon"] == "Built" else "Planned Features"; n = ns if e["horizon"] == "Built" else np_
    g = lambda col: f"'{tab}'!${col}$2:${col}${n}"
    built = [s for s in stories if s["epic"] is e]
    return [e["id"], e["jira"], "Epic", e["name"], e["product"], e["area"], e["horizon"], f"=COUNTIF({g('F')},A{r})", f'=COUNTIFS({g("F")},A{r},{g("C")},"Story")', f'=COUNTIFS({g("F")},A{r},{g("C")},"Bug")',
        f'=COUNTIFS({g("F")},A{r},{g("C")},"Task")', f"=COUNTIF('Commits'!$G$2:$G${nc},A{r})", min((s["date"] for s in built), default=""), max((s["date"] for s in built), default="")]
sheet("Epics", [("Epic ID", 11), (J, 14), ("Issue Type", 10), ("Epic Name", 70), ("Product", 24), ("Area", 48), ("Horizon", 10), ("Issues", 9), ("Stories", 9), ("Bugs", 8), ("Tasks", 8), ("Commits", 10), ("First release", 13), ("Latest release", 13)],
    [erow(i, e) for i, e in enumerate(el)], [J])
def srow(s):
    cs = s.get("commits", []); order = sorted(cs, key=lambda c: -c["sim"]); mods = collections.Counter(m for c in cs for m in c["mods"]); tests = sorted({t for c in cs for t in c["tests"]})
    return [s["id"], s["jira"], s["type"], s["title"], desc(s), s["epic"]["id"], s["epic"]["name"], s["product"], s["area"], s["fix"], s["date"], s["status"], (s["release"] + " / " + s["section"]).strip(" /"), len(cs) or None,
        ", ".join(c["sha"][:10] for c in order[:12]), ", ".join(m for m, _ in mods.most_common(5)), len(tests) or None, "\n".join(tests[:5]), s["src"]]
sheet("Built Features", [("Issue ID", 11), (J, 14), ("Issue Type", 10), ("Summary", 80), ("Description", 80), ("Epic ID", 11), ("Epic Name", 45), ("Product", 22), ("Component", 34), ("Fix Version", 18), ("Recorded On", 12), ("Status", 11),
    ("Changelog Section", 34), ("Linked Commits", 10), ("Commit SHAs (closest 12)", 34), ("Modules Touched", 34), ("Test Files", 9), ("Test Evidence (first 5)", 44), ("Source", 34)], [srow(s) for s in stories], [J])
sheet("Planned Features", [("Issue ID", 11), (J, 14), ("Issue Type", 10), ("Summary", 80), ("Description", 80), ("Epic ID", 11), ("Epic Name", 55), ("Product", 22), ("Target", 34), ("Status", 10), ("Basis", 44), ("Source", 48)],
    [[s["id"], s["jira"], s["type"], s["title"], desc(s), s["epic"]["id"], s["epic"]["name"], s["product"], s["target"] or "Not scheduled", "To Do", s["kind"], s["src"]] for s in planned], [J])
sheet("Sub-tasks", [("Sub-task ID", 13), (J, 14), ("Parent ID", 11), ("Issue Type", 10), ("Summary", 80), ("Description", 90), ("Parent Summary", 60), ("Product", 22), ("Source", 34)],
    [[s["id"], s["jira"], s["parent"]["id"], "Sub-task", s["title"], desc(s), s["parent"]["title"], s["parent"]["product"], s["src"]] for s in subs], [J])
sheet("Releases", [("Product", 24), ("Release", 26), ("Date", 12), ("Changelog Heading", 90), ("Issues", 9), ("Date Note", 38)],
    [[p, r, d, h, f"=COUNTIFS('Built Features'!$H$2:$H${ns},A{i},'Built Features'!$M$2:$M${ns},B{i}&\"*\")", note] for i, (p, r, d, h, _, note) in enumerate(releases, 2)])
bp = [p for p in prod if any(s["product"] == p for s in stories)]; ba = [a for a in names if any(s["area"] == a for s in stories)]
m = [[a] + [f"=COUNTIFS('Built Features'!$I$2:$I${ns},$A{i},'Built Features'!$H$2:$H${ns},{L(j)}$1)" for j in range(2, len(bp) + 2)] + [f"=SUM(B{i}:{L(len(bp) + 1)}{i})"] for i, a in enumerate(ba, 2)]
m.append(["Total"] + [f"=SUM({L(j)}2:{L(j)}{len(ba) + 1})" for j in range(2, len(bp) + 3)])
sheet("Coverage Matrix", [("Area", 48)] + [(p, 13) for p in bp] + [("Total", 10)], m)
commits.sort(key=lambda c: (c["date"], c["repo"]))
sheet("Commits", [("Commit", 12), ("Repository", 22), ("Date", 11), ("Subject", 90), ("Linked Issue ID", 13), ("Link Confidence", 11), ("Epic ID", 11), ("First Tag Containing It", 20), ("Files", 8), ("Test Files", 8), ("Modules", 36)],
    [[c["sha"][:10], c["repo"], c["date"], c["subject"][:500], c["story"]["id"] if "story" in c else None, c.get("conf", "Epic only"), c["epic"]["id"], c["release"], c["files"], len(c["tests"]) or None, ", ".join(c["mods"])] for c in commits])
imp, ids = [], {}
def iid(k): return ids.setdefault(k, len(ids) + 1)
for e in el: imp.append([iid(e["id"]), None, "Epic", e["name"], f"{e['name']}. Groups the {e['horizon'].lower()} work of this area.", e["product"], None, "Done" if e["horizon"] == "Built" else "To Do", "suci", e["id"]])
for s in stories: imp.append([iid(s["id"]), iid(s["epic"]["id"]), s["type"], s["title"], desc(s), s["product"], s["fix"], s["status"], re.sub(r"[^a-z0-9]+", "-", s["area"].lower()).strip("-"), s["id"]])
for s in planned: imp.append([iid(s["id"]), iid(s["epic"]["id"]), "Story", s["title"], desc(s), s["product"], None, "To Do", "planned", s["id"]])
for s in subs: imp.append([iid(s["id"]), iid(s["parent"]["id"]), "Sub-task", s["title"], desc(s), s["parent"]["product"], None, s["parent"].get("status", "To Do"), "sub-task", s["id"]])
sheet("Jira Import", [("Work item ID", 10), ("Parent", 9), ("Work type", 10), ("Summary", 80), ("Description", 80), ("Component", 22), ("Fix version", 32), ("Status", 11), ("Labels", 34), ("External ID", 13)], imp)
number("Requirements", reqs, lambda q: q["fid"], "Feature ID", "%s")
for q in reqs:
    q["id"] = q["fid"]; hit = [x for x in suci if named(q["fid"], x[4])] or [x for x in suci if named(q["fid"], x[0])]; q["sprints"] = sorted({x[1] for x in hit}, key=lambda v: int(re.search(r"\d+", v)[0]))
    st = {x[5] for x in hit}; q["status"] = "Not in the sprint plan" if not st else "Planned" if st == {"To Do"} else "Built (planned sprints done)" if st == {"Done"} else "Partly built"
sheet("Requirements", [("Feature ID", 13), (J, 14), ("Requirement", 110), ("Group", 44), ("Release", 10), ("Sprints", 22), ("Status by Sprint Plan", 26), ("Source", 48)],
    [[q["fid"], q["jira"], q["text"], q["group"], q["rel"], ", ".join(q["sprints"]), q["status"], q["src"]] for q in reqs], [J])
sheet("Sprint Plan", [("Release or Thread", 50), ("Sprint", 10), ("Work", 90), ("Full Text", 80), ("Feature IDs", 30), ("Status", 10), ("Source", 44)], suci)

ws = wb["Sheet"]; ws.title = "Read Me"; dates = sorted(c["date"] for c in commits); linked = sum("story" in c for c in commits)
lines = [("Suci: Jira traceability", None), (f"Every feature Suci's records show, {dates[0]} to {dates[-1]}, and the planned work. Generated {dt.date.today()}.", None), ("", None), ("Totals", None),
    ("Epics", f"=COUNTA(Epics!A2:A{len(el) + 1})"), ("Built issues (stories, bugs, tasks)", f"=COUNTA('Built Features'!A2:A{ns})"), ("   of these, stories", f"=COUNTIF('Built Features'!C2:C{ns},\"Story\")"), ("   of these, bugs", f"=COUNTIF('Built Features'!C2:C{ns},\"Bug\")"),
    ("   of these, tasks", f"=COUNTIF('Built Features'!C2:C{ns},\"Task\")"), ("Requirements", f"=COUNTA(Requirements!A2:A{len(reqs) + 1})"), ("Planned issues", f"=COUNTA('Planned Features'!A2:A{np_})"), ("Sub-tasks", f"=COUNTA('Sub-tasks'!A2:A{nsub})"), ("Commits (merges left out)", f"=COUNTA(Commits!A2:A{nc})"),
    ("   linked to an issue", f"=COUNTA(Commits!E2:E{nc})"), ("Jira keys filled in (built)", f"=COUNTA('Built Features'!B2:B{ns})"), ("", None), ("Sheets", None),
    ("Epics", "One per product and area. Planned epics start with [Planned]."), ("Built Features", "One issue per changelog entry; for a repository without a changelog, one per commit."), ("Planned Features", "The sprint plan after the last finished sprint, what was carried over, and the sections of the sprint contracts."),
    ("Sub-tasks", "The nested points of a changelog or roadmap entry, and the parts of a design."), ("Releases", "Every release in the changelogs, with its number of issues."), ("Coverage Matrix", "Issues by area and product."), ("Requirements", "The product document's numbered features, with their sprints and status."), ("Sprint Plan", "The whole plan, S1 to S36, line by line."), ("Commits", "Every commit, with the issue and epic it belongs to."),
    ("Jira Import", "All issues, parents first, ready to save as CSV for Jira's importer."), ("", None), ("How to use it", None),
    ("1. Fill in", "The yellow Jira Key columns, after import. Example: SUCI-00001 -> KAN-1"), ("2. Trace", "Epic ID -> Built Features -> Commit SHAs and Test Evidence -> Commits. Use the filters."), ("", None), ("What to know before relying on it", None),
    ("Epics are inferred", "Words in each entry decide its area. Move an issue by changing its Epic ID."), ("Commit links are inferred", "By similar wording near the release date. High: strong match. Medium: check it. Exact: the commit wrote the changelog entry, or is the issue. Epic only: no match good enough."),
    ("Test evidence", "Test files changed by the linked commits. It does not prove the test covers the feature."), ("Issue type", "Bug: the entry says it was fixed. Task: tests, docs, build, known limitations. Story: the rest."),
    ("Status", "Done: merged to main. Fix Version says whether it is in r1 or waits for the r2 tag. To Do: planned. A requirement's status follows its sprints; it is not a test result."), ("Not included", "Estimates, priorities, assignees and acceptance criteria: the records do not hold them."),
    ("Left out", "What suci-lake and suci-tools inherited from Drishti before they were seeded."), ("Sources", "main of the suci-platform repositories")]
for a, b in lines: ws.append([a, b])
for r in ws.iter_rows():
    for x in r: x.font = Font(name=F, size=10); x.alignment = Alignment(wrap_text=True, vertical="top", horizontal="left")
for r in ws.iter_rows(max_col=1):
    if r[0].value in ("Totals", "Sheets", "How to use it", "What to know before relying on it"): r[0].font = Font(name=F, size=11, bold=True, color="1F3864")
ws["A1"].font = Font(name=F, size=16, bold=True); ws["A1"].alignment = ws["A2"].alignment = Alignment(wrap_text=False); ws.column_dimensions["A"].width = 40; ws.column_dimensions["B"].width = 100
for r in range(5, 16): ws.cell(r, 2).number_format = "#,##0"
wb.save(OUT)
print("epics", len(el), "built", len(stories), collections.Counter(s["type"] for s in stories), "planned", len(planned), "subs", len(subs), "commits", len(commits), "linked", linked, collections.Counter(c.get("conf") for c in commits), "suci", len(suci))
print("stories with commits", sum("commits" in s for s in stories)); print(collections.Counter(s["area"] for s in stories).most_common()); print(collections.Counter(s["product"] for s in stories))
new = sum("was" not in s for s in stories + planned); print("new issues", new)
for name, d in OLD.items():                                                    # rows whose source text is gone or reworded: look before pushing
    gone = [x for v in d.values() for x in v]
    if gone: print("GONE from", name, len(gone), "| with a Jira key:", [(next(iter(x.values())), x[KEY]) for x in gone if x[KEY]])
