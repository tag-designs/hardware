#!/usr/bin/env python3
"""Board releases: the hw/ tags, and the orders that record them.

A release is a design as sent to a fab (tag-designs.github.io/decisions/0014).
Its tag, hw/<category>/<name>/r<N>, points at the design's commit; the fab
packages are made from the tag (fab_package.py) and kept as the assets of its
GitHub release. orders.toml records each order's release and that commit
(source). Releases before 2026-12 were tagged afterwards, from the orders. Categories: tag (BoardDesigns/Tags, and
tags in Obsolete/), support (everything else); case releases come with
decision 0015.

  hw_release.py status [DESIGN...]
      Each design's releases, whether each is tagged, and whether the design
      has changed since its last release.

  hw_release.py release DESIGN -m WHY --fab PROFILE [--fab ...] [--apply] [--no-github]
      Make the next release (decision 0016): check the design is committed and
      on origin/main, has a completed review (a review/<board>-<date> tag) and
      no change since but its labels (or --after-review WHY), its title blocks
      take ${RELEASE} and ${RELEASE_DATE}, it has a board code and the fab
      data is committed; tag it, push the tag,
      make the packages and the documentation (schematic PDF, renders, STEP,
      GLB, and the case inputs: outline DXF, board_outline.scad, geometry
      JSON) from the tag and create the GitHub release. Dry run
      without --apply. Run again after a stop: it resumes from the tag.

  hw_release.py package DESIGN --fab PROFILE [--release rN | --draft] [--package N] [--upload]
      Make a release's packages again, only from its pushed tag; --package 2
      for a correction of fab data (rotations) after the release; --draft
      from HEAD, untagged, to try in a fab's placement preview.

  hw_release.py titles [--fix] [DESIGN...]
      Check the title blocks a release needs; --fix writes their revision and
      date, and the project's own values of the release variables.

  hw_release.py tag [--apply] [--certain-only] [DESIGN...]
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
import os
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


def layouts(directory: Path) -> list[Path]:
    """The design's layout, as a list of one when there is one: the file named
    after the directory wins over a stray copy beside it (a backup saved as
    another .kicad_pcb, as CompassTag once had)."""
    pcbs = sorted(directory.glob("*.kicad_pcb"))
    named = [p for p in pcbs if p.stem == directory.name]
    return named if len(pcbs) > 1 and len(named) == 1 else pcbs


def layout_at(design: str, commit: str) -> str | None:
    """The design's layout path at a commit, following renames (hardware/<board>/
    until 2026-05, BoardDesigns/<board>/ until 2026-10, then the groups)."""
    pcbs = layouts(BOARDS / design)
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


# --- new (retired) --------------------------------------------------------------

def cmd_new(args) -> int:
    print("'new' made a release from a committed plugin package; releases are now made with\n"
          "  hw_release.py release DESIGN -m WHY --fab jlcpcb [--apply]\n"
          "(decision 0016).", file=sys.stderr)
    return 1


# --- title blocks --------------------------------------------------------------

def title_block_problems(design: str) -> list[str]:
    """The root schematic's and the layout's title blocks must have a title and
    take the revision and date from the release (decision 0016): the layout's
    revision is what each Gerber's X2 ProjectId carries."""
    root = BOARDS / design
    pcbs = layouts(root)
    if len(pcbs) != 1:
        return [f"expected one .kicad_pcb in BoardDesigns/{design}, found {len(pcbs)}"]
    want = {"title": None, "rev": ("${RELEASE}",), "date": ("${RELEASE_DATE}",)}
    problems = []
    for path in (pcbs[0].with_suffix(".kicad_sch"), pcbs[0]):
        if not path.exists():
            problems.append(f"{path.name}: missing")
            continue
        m = re.search(r"\(title_block\s(.*?)\n\t\)", path.read_text(), re.S)
        block = m.group(1) if m else ""
        for key, ok in want.items():
            v = re.search(rf'\({key} "((?:[^"\\]|\\.)*)"\)', block)
            got = v.group(1) if v else None
            if ok is None:          # any title: a description is worth keeping
                if not got:
                    problems.append(f"{path.name}: title block has no title")
                continue
            if got not in ok:
                problems.append(f"{path.name}: title block {key} is "
                                f"{'missing' if got is None else repr(got)}, not {' or '.join(map(repr, ok))}")
    return problems


def kicad_open(design: str) -> list[str]:
    """KiCad's lock files: a project open in KiCad must not be edited underneath it."""
    return sorted(p.name for p in (BOARDS / design).glob("*.lck"))


def fix_title_block(path: Path, title_fallback: str) -> bool:
    """Make the file's title block take the release's revision and date,
    keeping its title (or, for a layout without one, the schematic's)."""
    text = path.read_text()
    m = re.search(r"\n\t\(title_block\n(.*?)\n\t\)", text, re.S)
    lines = m.group(1).split("\n") if m else []
    def keep(key):
        return [l for l in lines if not re.match(rf"\t\t\({key} ", l)]
    title = next((l for l in lines if l.startswith("\t\t(title ")), None)
    others = [l for l in keep("title") if not re.match(r"\t\t\((date|rev) ", l)]
    if title is None:
        title = '\t\t(title "' + title_fallback.replace('"', '\\"') + '")'
    block = "\n\t(title_block\n" + "\n".join([title, '\t\t(date "${RELEASE_DATE}")',
                                              '\t\t(rev "${RELEASE}")'] + others) + "\n\t)"
    if m:
        new = text[:m.start()] + block + text[m.end():]
    else:
        p = re.search(r"\n\t\(paper [^\n]*\)", text)
        if not p:
            raise SystemExit(f"{path.name}: no (paper ...) to put a title block after")
        new = text[:p.end()] + block + text[p.end():]
    if new != text:
        path.write_text(new)
        return True
    return False


def fix_project_variables(pro: Path, design: str) -> bool:
    """The project's own values of the release variables, so a plot made
    outside a release says so: RELEASE "dev", the code without a number."""
    codes = tomllib.loads((BOARDS / "boards.toml").read_text()).get("codes", {})
    text = pro.read_text()
    m = re.search(r'\n  "text_variables": (\{\}|\{\n.*?\n  \})', text, re.S)
    if not m:
        raise SystemExit(f"{pro.name}: no text_variables")
    import json
    have = json.loads(m.group(1))
    want = {"DESIGN": design.rsplit("/", 1)[-1], "BOARD_CODE": codes.get(design, "??"),
            "RELEASE": "dev", "RELEASE_NUM": "?", "RELEASE_DATE": "", "GIT_HASH": ""}
    merged = {**have, **{k: v for k, v in want.items() if k not in have or k == "BOARD_CODE"}}
    if merged == have:
        return False
    # Sorted, as KiCad saves them, so opening the project does not change the file.
    body = json.dumps(merged, indent=2, ensure_ascii=False, sort_keys=True).replace("\n", "\n  ")
    pro.write_text(text[:m.start()] + f'\n  "text_variables": {body}' + text[m.end():])
    return True


def fix_titles(design: str) -> list[str]:
    root = BOARDS / design
    if kicad_open(design):
        raise SystemExit(f"{design} is open in KiCad ({', '.join(kicad_open(design))}): close it first")
    pcb = layouts(root)[0]
    sch = pcb.with_suffix(".kicad_sch")
    changed = []
    st = re.search(r'\(title_block\s+\(title "((?:[^"\\]|\\.)*)"\)', sch.read_text()) if sch.exists() else None
    fallback = st.group(1) if st else design.rsplit("/", 1)[-1]
    for path in (sch, pcb):
        if path.exists() and fix_title_block(path, fallback):
            changed.append(path.name)
    pro = pcb.with_suffix(".kicad_pro")
    if pro.exists() and fix_project_variables(pro, design):
        changed.append(pro.name)
    return changed


# --- the design review ----------------------------------------------------------

def review_tags(design: str) -> list[tuple[str, str]]:
    """(tag, commit) of the design's review/ tags, oldest first."""
    name = design.rsplit("/", 1)[-1]
    out = git("for-each-ref", "--sort=creatordate", "--format=%(refname:short) %(objectname) %(*objectname)",
              f"refs/tags/review/{name}-*")
    tags = []
    for line in out.splitlines():
        tag, obj, peeled = (line.split() + [""])[:3]
        if re.fullmatch(rf"review/{re.escape(name)}-\d{{4}}-\d\d-\d\d[a-z]?", tag):
            tags.append((tag, peeled or obj))
    return tags


def _without_labels(text: str) -> str:
    """A KiCad file without what a release may change after the review: the
    title block, the project's text variables, and a text carrying the code."""
    text = re.sub(r"\n\t\(title_block\n.*?\n\t\)", "", text, flags=re.S)
    text = re.sub(r'\n\t\(gr_text "[^"]*\$\{BOARD_CODE\}.*?\n\t\)', "", text, flags=re.S)
    return text


def changed_since_review(design: str, commit: str) -> list[str]:
    """Design sources whose content, labels aside, differs between the review's
    commit and the working tree."""
    then = design_files(design, commit)
    where = directory_at(design, commit)
    out = []
    root = BOARDS / design
    now = {p.relative_to(root).as_posix() for p in root.rglob("*")
           if p.is_file() and re.search(r"\.(kicad_sch|kicad_pcb)$", p.name)
           and p.relative_to(root).as_posix().split("/", 1)[0] not in PACKAGE_DIRS}
    for rel in sorted(set(then) | now):
        if not rel.endswith((".kicad_sch", ".kicad_pcb")):
            continue
        a = git("show", f"{commit}:{where}/{rel}", check=False) if rel in then else None
        b = (root / rel).read_text() if rel in now else None
        if a is None or b is None or _without_labels(a) != _without_labels(b.rstrip("\n")):
            out.append(rel)
    return out


def review_problems(design: str, after_review: str | None) -> tuple[list[str], str]:
    """Problems with the design's review, and a line for the release note."""
    tags = review_tags(design)
    if not tags:
        return ([f"no completed design review: no review/{design.rsplit('/', 1)[-1]}-<date> tag "
                 "(the design-review skill)"], "")
    tag, commit = tags[-1]
    changed = changed_since_review(design, commit)
    if changed and not after_review:
        return ([f"changed since the review ({tag}), beyond the labels: {', '.join(changed)}; "
                 "review again, or give --after-review with what changed and why it needs no review"], "")
    note = f"Review: {tag}" + (f"; changed since ({', '.join(changed)}): {after_review}" if changed else "")
    return [], note


# --- releases and packages ------------------------------------------------------

FAB_OUT = Path(os.environ.get("FAB_OUT", "/Volumes/Code Development/Build/fab-packages"))


def remote_tag(tag: str) -> str | None:
    """The commit a tag names on origin, or None."""
    out = git("ls-remote", "--tags", "origin", f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}")
    found = {}
    for line in out.splitlines():
        sha, ref = line.split("\t")
        found[ref] = sha
    return found.get(f"refs/tags/{tag}^{{}}") or found.get(f"refs/tags/{tag}")


def tag_date(tag: str):
    import datetime
    iso = git("for-each-ref", f"refs/tags/{tag}", "--format=%(taggerdate:iso-strict)")
    return datetime.datetime.fromisoformat(iso) if iso else None


def design_tags(design: str, remote: bool = False) -> dict[str, str]:
    """release -> tag, for the design's hw/ tags, locally or on origin."""
    name = design.rsplit("/", 1)[-1]
    if remote:
        refs = [l.split("\t")[1][len("refs/tags/"):] for l in
                git("ls-remote", "--tags", "origin", f"refs/tags/hw/*/{name}/r*").splitlines()]
    else:
        refs = git("tag", "--list", f"hw/*/{name}/r*").splitlines()
    out = {}
    for t in refs:
        if t.endswith("^{}"):
            continue
        m = re.fullmatch(rf"hw/[^/]+/{re.escape(name)}/(r\d+)", t)
        if m:
            out[m[1]] = t
    return out


def fab_package():
    sys.path.insert(0, str(HERE))
    import fab_package as fp  # noqa: E402
    return fp


def release_assets(manifest: dict, top: Path, keys: list[str]) -> list[Path]:
    """The files of the named packages, the manifest and the check reports,
    renamed so that they can sit side by side in a GitHub release."""
    stage = top / "assets"
    stage.mkdir(exist_ok=True)
    stem = top.name
    files = []
    for key in keys:
        files += sorted((top / key).iterdir())
    if (top / "docs").is_dir():
        files += sorted((top / "docs").iterdir())
    for src, name in ((top / "manifest.json", f"{stem}-manifest.json"),
                      (top / "checks" / "erc.json", f"{stem}-erc.json"),
                      (top / "checks" / "drc.json", f"{stem}-drc.json")):
        if src.exists():
            dst = stage / name
            dst.write_bytes(src.read_bytes())
            files.append(dst)
    return files


def report_checks(manifest: dict) -> None:
    for kind, counts in manifest.get("checks", {}).items():
        text = ", ".join(f"{n} {k}" for k, n in sorted(counts.items())) or "clean"
        print(f"  {kind.upper()}: {text}")


def publish_assets(tag: str, title: str, files: list[Path]) -> None:
    """Add files to the tag's GitHub release, creating it from the tag's
    message if it does not exist (a release tagged before the packager)."""
    exists = subprocess.run(["gh", "release", "view", tag], cwd=REPO, capture_output=True).returncode == 0
    if exists:
        subprocess.run(["gh", "release", "upload", tag, "--clobber", *map(str, files)], cwd=REPO, check=True)
    else:
        note = git("for-each-ref", f"refs/tags/{tag}", "--format=%(contents)")
        subprocess.run(["gh", "release", "create", tag, "--verify-tag", "--latest=false",
                        "--title", title, "--notes", note, *map(str, files)], cwd=REPO, check=True)


def cmd_package(args) -> int:
    design = args.design.strip("/")
    if not args.fab and not args.docs:
        print("give --fab, --docs, or both", file=sys.stderr)
        return 1
    fp = fab_package()
    if args.draft:
        commit = git("rev-parse", "HEAD")
        label, when = "draft", None
        dirty = git("status", "--porcelain", "--", f"BoardDesigns/{design}/")
        if dirty:
            print("note: a draft is made from HEAD; these uncommitted changes are not in it:\n  "
                  + "\n  ".join(dirty.splitlines()))
        fab_data = git("status", "--porcelain", "--", "BoardDesigns/jlcpcb-rotations.toml",
                       "BoardDesigns/fab-profiles.toml")
        if fab_data:
            print("note: the rotation table and fab profiles are used as they are in the working tree "
                  "(uncommitted changes included), so a draft can try a correction before it is committed")
    else:
        tags = design_tags(design)
        if not tags:
            print(f"{design} has no release tag: make one with 'release', or use --draft", file=sys.stderr)
            return 1
        label = args.release or max(tags, key=rnum)
        if label not in tags:
            print(f"{design} has no tag for {label}", file=sys.stderr)
            return 1
        tag = tags[label]
        commit = tag_commit(tag)
        on_origin = remote_tag(tag)
        if on_origin != commit:
            print(f"{tag} is {'not on origin' if not on_origin else 'different on origin'}: a release's "
                  "packages are made only from a pushed tag (decision 0016)", file=sys.stderr)
            return 1
        when = tag_date(tag)
    out = Path(args.out)
    manifest = fp.build(design, commit, label, args.fab, out, when=when, package=args.package,
                        docs=args.docs)
    top = out / f"{design.rsplit('/', 1)[-1]}-{label}"
    keys = [f"{fab}-{args.package}" for fab in args.fab]
    print(f"{design} {label} ({manifest['code']}) from {commit[:10]}: {top}")
    report_checks(manifest)
    for name in manifest.get("docs", {}) if args.docs else []:
        print(f"  docs/{name}")
    for w in manifest.get("docs_warnings", []) if args.docs else []:
        print(f"  warning (documentation): {w}")
    for key in keys:
        for name in manifest["packages"][key]["files"]:
            print(f"  {key}/{name}")
        for w in manifest["packages"][key]["warnings"]:
            print(f"  warning: {w}")
    if args.upload:
        if args.draft:
            print("a draft is not uploaded to a release", file=sys.stderr)
            return 1
        files = release_assets(manifest, top, keys)
        publish_assets(hw_tag(design, label), f"{design.rsplit('/', 1)[-1]} {label} ({manifest['code']})", files)
        print(f"uploaded to the GitHub release {hw_tag(design, label)}")
    return 0


def hw_tag(design: str, label: str) -> str:
    return design_tags(design).get(label) or tag_name(design, label)


def cmd_release(args) -> int:
    design = args.design.strip("/")
    root = BOARDS / design
    if not root.is_dir():
        print(f"no design directory BoardDesigns/{design}", file=sys.stderr)
        return 1
    codes = tomllib.loads((BOARDS / "boards.toml").read_text()).get("codes", {})
    problems = []
    if design not in codes:
        problems.append(f"no board code for {design} in boards.toml [codes]")
    dirty = git("status", "--porcelain", "--", f"BoardDesigns/{design}/")
    if dirty:
        problems.append("uncommitted changes in the design directory:\n    "
                        + "\n    ".join(dirty.splitlines()))
    head = git("rev-parse", "HEAD")
    git("fetch", "--quiet", "origin", "main")
    if subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", head, "FETCH_HEAD"]).returncode:
        problems.append("HEAD is not on origin/main: push the design before releasing it")
    problems += title_block_problems(design)
    review, review_note = review_problems(design, args.after_review)
    problems += review
    if kicad_open(design):
        problems.append(f"open in KiCad ({', '.join(kicad_open(design))}): close it, so the files are as committed")
    fab_data = git("status", "--porcelain", "--", "BoardDesigns/jlcpcb-rotations.toml",
                   "BoardDesigns/fab-profiles.toml", "BoardDesigns/boards.toml")
    if fab_data:
        problems.append("commit the fab data first (a package names the commit of the table it used):\n    "
                        + "\n    ".join(fab_data.splitlines()))

    local, remote = design_tags(design), design_tags(design, remote=True)
    numbers = [rnum(r) for r in releases([design]).get(design, {})] \
        + [rnum(r) for r in local] + [rnum(r) for r in remote]
    latest = max(numbers, default=0)
    resume = None
    if latest:
        last = f"r{latest}"
        last_tag = local.get(last) or remote.get(last)
        last_commit = (tag_commit(last_tag) if last_tag else None) \
            or resolve(releases([design]).get(design, {}).get(last, {}).get("source", "") or "")
        if last_tag and last_commit == head:
            resume = last          # tagged already: finish what a stopped run began
        elif last_commit and not changed_since(design, last_commit):
            print(f"{design}: unchanged since {last} ({last_commit[:10]}): an order now is a reorder "
                  f"of {last}.")
            if not last_tag:
                print(f"{last} is not tagged yet: make its tag with 'hw_release.py tag --apply {design}' "
                      f"and push it (git push origin {tag_name(design, last)}), then")
            print(f"make its packages with 'package {design} --release {last} --fab ...'.")
            return 0
    name = resume or f"r{latest + 1}"
    tag = local.get(name) or tag_name(design, name)
    print(f"{design}: release {name} ({codes.get(design, '??')}{name[1:]}), tag {tag}, at {head[:10]}"
          + ("  (tagged already; resuming)" if resume else ""))
    if problems and not resume:
        print("Not ready:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    if not args.message and not resume:
        print("a release needs -m: what changed and why (the release note)", file=sys.stderr)
        return 1
    if not args.apply:
        print(f"Ready. With --apply: tag {tag}, push it, make the {', '.join(args.fab)} packages "
              f"into {args.out}" + ("" if args.no_github else ", and create the GitHub release") + ".")
        return 0

    if not resume:
        git("tag", "-a", tag, "-m", f"{design} {name}\n\n{args.message}"
            + (f"\n\n{review_note}" if review_note else ""), head)
        print(f"tagged {tag}")
    if remote_tag(tag) != head:
        git("push", "origin", f"refs/tags/{tag}")
        print(f"pushed {tag}")
    if remote_tag(tag) != head:
        print(f"{tag} did not reach origin; nothing made", file=sys.stderr)
        return 1
    fp = fab_package()
    out = Path(args.out)
    manifest = fp.build(design, head, name, args.fab, out, when=tag_date(tag), package=1, docs=True)
    top = out / f"{design.rsplit('/', 1)[-1]}-{name}"
    print(f"made {', '.join(args.fab)} packages and the documentation in {top}")
    for w in manifest.get("docs_warnings", []):
        print(f"  warning (documentation): {w}")
    report_checks(manifest)
    for fab in args.fab:
        for w in manifest["packages"][f"{fab}-1"]["warnings"]:
            print(f"  warning ({fab}): {w}")
    if args.no_github:
        return 0
    files = release_assets(manifest, top, [f"{fab}-1" for fab in args.fab])
    publish_assets(tag, f"{design.rsplit('/', 1)[-1]} {name} ({manifest['code']})", files)
    print(f"GitHub release {tag}: {len(files)} files")
    return 0


def cmd_titles(args) -> int:
    codes = tomllib.loads((BOARDS / "boards.toml").read_text()).get("codes", {})
    designs = args.designs or sorted(codes)
    bad = 0
    for design in designs:
        if args.fix:
            changed = fix_titles(design)
            if changed:
                print(f"{design}: fixed {', '.join(changed)}")
        problems = title_block_problems(design)
        print(f"{design}: {'ok' if not problems else ''}")
        for p in problems:
            print(f"  - {p}")
        bad += bool(problems)
    print(f"{bad} of {len(designs)} designs need their title blocks corrected"
          + ("" if args.fix or not bad else " (--fix corrects them)"))
    return 1 if bad else 0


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
            if args.certain_only and r["uncertain"]:
                print(f"held {tag}: uncertain")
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
    s = sub.add_parser("new"); s.add_argument("design", nargs="?"); s.add_argument("--apply", action="store_true")
    s.add_argument("-m", "--message"); s.set_defaults(fn=cmd_new)
    s = sub.add_parser("release", help="tag, push, package and publish the next release")
    s.add_argument("design"); s.add_argument("-m", "--message", help="what changed and why: the release note")
    s.add_argument("--fab", action="append", required=True, help="a profile in fab-profiles.toml; repeat")
    s.add_argument("--out", default=str(FAB_OUT)); s.add_argument("--apply", action="store_true")
    s.add_argument("--no-github", action="store_true", help="tag, push and package, but make no GitHub release")
    s.add_argument("--after-review", help="accept changes since the last review, saying what and why")
    s.set_defaults(fn=cmd_release)
    s = sub.add_parser("package", help="make a release's packages again, or a draft's")
    s.add_argument("design"); s.add_argument("--fab", action="append", default=[],
                                             help="a profile; none with --docs makes the documentation alone")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--draft", action="store_true", help="from HEAD, untagged: silkscreen <code>?, headers 'draft'")
    g.add_argument("--release", help="the release, e.g. r3; default the latest tagged")
    s.add_argument("--package", type=int, default=1, help="2, 3...: a correction of fab data after the release")
    s.add_argument("--out", default=str(FAB_OUT))
    s.add_argument("--upload", action="store_true", help="add the package to the release's GitHub release")
    s.add_argument("--docs", action="store_true",
                   help="also make the documentation: schematic PDF, renders, STEP, GLB, case inputs")
    s.set_defaults(fn=cmd_package)
    s = sub.add_parser("titles", help="check the title blocks of designs")
    s.add_argument("designs", nargs="*")
    s.add_argument("--fix", action="store_true",
                   help="write the title blocks' revision and date, and the project's default variables")
    s.set_defaults(fn=cmd_titles)
    s = sub.add_parser("tag"); s.add_argument("designs", nargs="*"); s.add_argument("--apply", action="store_true")
    s.add_argument("--certain-only", action="store_true",
                   help="skip releases marked uncertain: a pushed tag can never be moved")
    s.set_defaults(fn=cmd_tag)
    s = sub.add_parser("verify"); s.add_argument("designs", nargs="*"); s.add_argument("--data", required=True)
    s.set_defaults(fn=cmd_verify)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
