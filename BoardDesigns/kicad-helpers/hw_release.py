#!/usr/bin/env python3
"""Board releases: the hw/ tags, and the orders that record them.

A release is a design as sent to a fab (tag-designs.github.io/decisions/0014).
Its tag, hw/<category>/<name>/r<N>, points at the commit that holds both the
design and the fab package made from it; orders.toml records each order's
release and that commit (source). Categories: tag (BoardDesigns/Tags, and
tags in Obsolete/), support (everything else); case releases come with
decision 0015.

  hw_release.py status [DESIGN...]
      Each design's releases, whether each is tagged, and whether the design
      has changed since its last release.

  hw_release.py new DESIGN [--apply]
      Before an order: check that the design and its fab package are committed
      and unchanged, then name the release HEAD would be (or the release it
      already is, for a reorder). --apply makes the tag.

  hw_release.py tag [--apply] [DESIGN...]
      Make the tags orders.toml names but the repository lacks, each at its
      order's source. Dry run without --apply. Tags are local until pushed:
      git push origin 'refs/tags/hw/*'.

  hw_release.py verify --data DIR [DESIGN...]
      Compare each order's files in the private data repository (DIR is
      data/orders) with its release: byte for byte where the release commit
      holds the package sent, otherwise by drill holes.

DESIGN is a directory relative to BoardDesigns/, as orders.toml writes it.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARDS = HERE.parent
REPO = BOARDS.parent
ORDERS = BOARDS / "orders.toml"

# What a fab package looks like inside a design directory: the fab plugins'
# output folders, and older hand-made gerber folders.
PACKAGE_DIRS = ("jlcpcb", "pcbway_production", "production", "gerbers", "gerber")


def git(*args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


def category(design: str) -> str:
    top, name = design.split("/", 1)[0], design.rsplit("/", 1)[-1]
    if top == "Tags":
        return "tag"
    if top in ("Obsolete", "Archive") and re.search(r"tag", name, re.I) \
            and not re.search(r"base|breakout|connetor|connector", name, re.I):
        return "tag"
    return "support"


def tag_name(design: str, release: str) -> str:
    return f"hw/{category(design)}/{design.rsplit('/', 1)[-1]}/{release}"


def orders() -> list[dict]:
    return tomllib.loads(ORDERS.read_text()).get("order", [])


def releases(selected: list[str] | None = None) -> dict[str, dict[str, dict]]:
    """design -> release -> {source, orders, evidence, uncertain}."""
    out: dict[str, dict[str, dict]] = {}
    for o in orders():
        if selected and o["design"] not in selected:
            continue
        if not o.get("release"):
            continue
        r = out.setdefault(o["design"], {}).setdefault(
            o["release"], {"source": o.get("source", ""), "orders": [], "evidence": set(),
                           "uncertain": []})
        r["orders"].append(o)
        r["evidence"].add(o.get("evidence", ""))
        if o.get("uncertain"):
            r["uncertain"].append(f"{o['id']}: {o['uncertain']}")
    return out


def rnum(release: str) -> int:
    return int(release[1:])


def tag_commit(tag: str) -> str | None:
    sha = git("rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}", check=False)
    return sha or None


def resolve(commit: str) -> str | None:
    return git("rev-parse", "-q", "--verify", f"{commit}^{{commit}}", check=False) or None


def layout_at(design: str, commit: str) -> str | None:
    """The design's layout path at a commit, following renames (hardware/<board>/
    until 2026-05, BoardDesigns/<board>/ until 2026-10, then the groups)."""
    pcbs = sorted((BOARDS / design).glob("*.kicad_pcb"))
    if len(pcbs) != 1:
        return None
    log = git("log", "--follow", "--format=@%H", "--name-only", "--",
              pcbs[0].relative_to(REPO).as_posix(), check=False)
    current = path = None
    for line in log.splitlines():
        if line.startswith("@"):
            current, path = line[1:], None
        elif line.strip() and path is None:
            path = line.strip()
            if subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor",
                               current, commit]).returncode == 0:
                return path
    return None


def directory_at(design: str, commit: str) -> str:
    path = layout_at(design, commit)
    return path.rsplit("/", 1)[0] if path else f"BoardDesigns/{design}"


def design_files(design: str, commit: str) -> dict[str, str]:
    """The design's KiCad sources at a commit, path -> blob, the fab package left out."""
    out = {}
    where = directory_at(design, commit)
    listing = git("ls-tree", "-r", commit, "--", f"{where}/", check=False)
    for line in listing.splitlines():
        meta, path = line.split("\t", 1)
        rel = path[len(f"{where}/"):]
        if rel.split("/", 1)[0] in PACKAGE_DIRS:
            continue
        if re.search(r"\.(kicad_sch|kicad_pcb|sch)$", rel):
            out[rel] = meta.split()[2]
    return out


def changed_since(design: str, commit: str) -> list[str]:
    """Design sources that differ between a commit and the working tree.

    Compared by content, so a release made before the directory moved (the
    2026 reorganisation) still compares; a KiCad format upgrade shows as a
    change, which it is."""
    then = design_files(design, commit)
    now = {}
    root = BOARDS / design
    for p in root.rglob("*"):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and rel.split("/", 1)[0] not in PACKAGE_DIRS \
                and re.search(r"\.(kicad_sch|kicad_pcb|sch)$", rel):
            data = p.read_bytes()
            now[rel] = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    if not then:   # the release predates the directory's current name
        return ["(cannot compare: the release's files are under another path)"]
    return sorted(k for k in then.keys() | now.keys() if then.get(k) != now.get(k))


# --- status ------------------------------------------------------------------

def cmd_status(args) -> int:
    rel = releases(args.designs)
    for design in sorted(rel):
        rs = rel[design]
        print(design)
        for name in sorted(rs, key=rnum):
            r = rs[name]
            tag = tag_name(design, name)
            at = tag_commit(tag)
            state = "tagged" if at else "not tagged"
            if at and r["source"] and not at.startswith(resolve(r["source"]) or "?"):
                state = f"TAG MISMATCH ({at[:10]} vs source {r['source']})"
            flag = " (uncertain)" if r["uncertain"] else ""
            ids = ", ".join(o["id"] for o in r["orders"])
            print(f"  {name}  {r['source'] or '-':10}  {state:10}  {'/'.join(sorted(r['evidence']))}{flag}: {ids}")
        last = rs[max(rs, key=rnum)]
        if last["source"]:
            diff = changed_since(design, last["source"])
            if diff:
                print(f"  changed since {max(rs, key=rnum)}: {', '.join(diff[:6])}{' ...' if len(diff) > 6 else ''}")
    return 0


# --- new ---------------------------------------------------------------------

def cmd_new(args) -> int:
    design = args.design.strip("/")
    root = BOARDS / design
    if not root.is_dir():
        print(f"no design directory BoardDesigns/{design}", file=sys.stderr)
        return 1
    problems = []
    dirty = git("status", "--porcelain", "--", f"BoardDesigns/{design}/")
    if dirty:
        problems.append("uncommitted changes in the design directory:\n    "
                        + "\n    ".join(dirty.splitlines()))
    packages = [d for d in PACKAGE_DIRS if (root / d).is_dir()]
    if not packages:
        problems.append("no fab package in the design directory (plot it with the fab's "
                        "plugin, e.g. jlcpcb/production_files/, and commit it with the design)")
    else:
        newest_pkg = git("log", "-1", "--format=%ct", "--", *[f"BoardDesigns/{design}/{d}" for d in packages])
        sources = [str(p.relative_to(REPO)) for p in root.glob("*.kicad_*")
                   if p.suffix in (".kicad_pcb", ".kicad_sch")]
        newest_src = git("log", "-1", "--format=%ct", "--", *sources) if sources else ""
        if newest_pkg and newest_src and int(newest_src) > int(newest_pkg):
            problems.append("the layout or schematic was committed after the fab package: "
                            "plot the package again from the committed design and commit it")
    head = git("rev-parse", "HEAD")
    rs = releases([design]).get(design, {})
    tags = [t for t in git("tag", "--list", f"hw/*/{design.rsplit('/', 1)[-1]}/r*").splitlines()]
    numbers = [rnum(r) for r in rs] + [int(t.rsplit("/r", 1)[1]) for t in tags]
    latest = max(numbers, default=0)
    if latest:
        last = f"r{latest}"
        last_commit = tag_commit(tag_name(design, last)) or resolve(rs.get(last, {}).get("source", "") or "")
        if last_commit and not changed_since(design, last_commit):
            print(f"{design}: unchanged since {last} ({last_commit[:10]}); an order now is a reorder of {last}.")
            print(f"Record it in orders.toml with release = \"{last}\", source = \"{last_commit[:10]}\".")
            return 0
    name = f"r{latest + 1}"
    tag = tag_name(design, name)
    print(f"{design}: the next release is {name}, tag {tag}, at HEAD {head[:10]}")
    if problems:
        print("Not ready:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    if not args.apply:
        print("Ready. Run again with --apply to make the tag; then send the committed package, "
              f"and record the order with release = \"{name}\", source = \"{head[:10]}\", "
              "evidence = \"committed\".")
        return 0
    msg = args.message or f"{design} {name}"
    git("tag", "-a", tag, "-m", msg, head)
    print(f"Tagged {tag}. Push it with: git push origin {tag}")
    return 0


# --- tag ---------------------------------------------------------------------

def cmd_tag(args) -> int:
    rel = releases(args.designs)
    made = bad = 0
    for design in sorted(rel):
        for name, r in sorted(rel[design].items(), key=lambda kv: rnum(kv[0])):
            tag = tag_name(design, name)
            if not r["source"]:
                print(f"skip {tag}: no source")
                continue
            sha = resolve(r["source"])
            if not sha:
                print(f"error {tag}: source {r['source']} is not a commit here", file=sys.stderr)
                bad += 1
                continue
            at = tag_commit(tag)
            if at:
                if at != sha:
                    print(f"error {tag}: tagged at {at[:10]}, orders.toml says {r['source']}", file=sys.stderr)
                    bad += 1
                continue
            lines = [f"{design} {name} (retroactive: tagged from the order history)", "",
                     "Orders: " + ", ".join(o["id"] for o in r["orders"]),
                     "Evidence: " + ", ".join(sorted(r["evidence"]))]
            if r["uncertain"]:
                lines += ["", "Uncertain:"] + [f"- {u}" for u in r["uncertain"]]
            if args.apply:
                git("tag", "-a", tag, "-m", "\n".join(lines), sha)
            print(f"{'tagged' if args.apply else 'would tag'} {tag} at {sha[:10]}"
                  f"{'  (uncertain)' if r['uncertain'] else ''}")
            made += 1
    if made and not args.apply:
        print("Dry run: --apply makes these tags.")
    return 1 if bad else 0


# --- verify ------------------------------------------------------------------

def blob_id(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def order_files(data: Path, o: dict) -> list[Path]:
    fab = o["fab"].lower()
    pats = {"jlcpcb": f"jlcpcb/*/{o['fab_order']}/*", "pcbway": f"pcbway/{o['fab_order']}/*/*"}
    if fab not in pats:
        return []
    return [p for p in sorted(data.glob(pats[fab]))
            if p.is_file() and p.name not in ("README.md", "MANIFEST.sha256")]


def cmd_verify(args) -> int:
    sys.path.insert(0, str(HERE))
    import match_orders  # noqa: E402
    data = Path(args.data)
    bad = 0
    for o in orders():
        if args.designs and o["design"] not in args.designs:
            continue
        files = order_files(data, o)
        if not files or not o.get("source"):
            continue
        sha = resolve(o["source"])
        tree = set(l.split()[2] for l in git("ls-tree", "-r", sha).splitlines())
        sent = [f for f in files if f.suffix.lower() == ".zip"]
        if not sent:
            print(f"{o['id']}: no zip to compare")
            continue
        members = []
        for f in sent:
            with zipfile.ZipFile(f) as z:
                members += [blob_id(z.read(n)) for n in z.namelist() if not n.endswith("/")
                            and not n.lower().endswith((".gbrjob", ".pdf"))]
        if any(blob_id(f.read_bytes()) in tree for f in sent) or (members and all(m in tree for m in members)):
            verdict = "same bytes"
        else:
            fab_holes, _ = match_orders.order_holes(sent[0])
            pcb = layout_at(o["design"], sha)
            if not pcb:
                verdict = "layout not found at source"
            else:
                m, nf, nd = match_orders.score(fab_holes, match_orders.layout_holes(git("show", f"{sha}:{pcb}")))
                verdict = "holes match" if m == nf == nd else f"HOLES DIFFER ({m} of {nf} sent, {nd} in layout)"
        ok = verdict in ("same bytes", "holes match")
        expected = {"committed": "same bytes"}.get(o.get("evidence"))
        if expected and verdict != expected:
            ok = False
        flag = ""
        if not ok:
            flag = "  (marked uncertain)" if o.get("uncertain") else "  <-- check"
            bad += not o.get("uncertain")
        print(f"{o['id']:26} {o['release']:3} {o['source']}  {verdict}{flag}")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status"); s.add_argument("designs", nargs="*"); s.set_defaults(fn=cmd_status)
    s = sub.add_parser("new"); s.add_argument("design"); s.add_argument("--apply", action="store_true")
    s.add_argument("-m", "--message", help="the tag message: what changed and why"); s.set_defaults(fn=cmd_new)
    s = sub.add_parser("tag"); s.add_argument("designs", nargs="*"); s.add_argument("--apply", action="store_true")
    s.set_defaults(fn=cmd_tag)
    s = sub.add_parser("verify"); s.add_argument("designs", nargs="*"); s.add_argument("--data", required=True)
    s.set_defaults(fn=cmd_verify)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
