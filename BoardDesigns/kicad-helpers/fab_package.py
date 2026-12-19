#!/usr/bin/env python3
"""Make a design's fab packages with kicad-cli, and test them against the past.

A package is what a fab is sent: the Gerbers and drill files (zipped), the
BOM and the placement file, in the format the fab's profile names
(../fab-profiles.toml). It is made from a commit, normally a release tag,
never from the working tree (decision 0016 on the project site):

  1. the design's directory at the commit is copied out of git into a scratch
     directory;
  2. the copy's .kicad_pro is given the release's text variables (DESIGN,
     BOARD_CODE, RELEASE, RELEASE_NUM, RELEASE_DATE, GIT_HASH), which the
     silkscreen code and the title block read;
  3. kicad-cli plots it, and the plot dates are set to the release's date,
     so making the package again gives the same bytes;
  4. the BOM and placement file are written from the layout's footprints, the
     JLCPCB rotations from ../jlcpcb-rotations.toml;
  5. a manifest records the design, the release, the commit, the KiCad
     version, the profile, the rotation table's commit and each file's
     SHA-256.

hw_release.py's "package" and "release" commands call build(). Run directly:

  fab_package.py build DESIGN --commit C --label r2 --fab jlcpcb --out DIR [--date D]
  fab_package.py compare DESIGN --commit C --fab jlcpcb --gerbers ZIP --bom CSV --cpl CSV
  fab_package.py selftest [--only DESIGN|ORDER] [--data DIR]

"compare" makes the package of a past release and compares it, layer by layer
and part by part, with the package the fab was sent; "selftest" does so for
every order, with the files the fab was sent from the private data
repository's orders/ (--data), or else the package committed with the design.
Gerbers are compared as operations, each with its aperture's shape, so a
renumbered aperture is no difference. Neither is for upload: their packages
are marked "test".

What selftest found (2026-12-18), with the plugins' packages: every layer the
same except the plugin's F.Mask, which lacks the openings over NPTH pads (a
plugin bug); BOMs the same except LCSC numbers changed in the plugin after
the commit; rotations differing where the plugin's global table has since
changed (see ../jlcpcb-rotations.toml); PCBWay's toolkit package for
imutag-smps identical in every file.

Needs KiCad 10's kicad-cli.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hw_release  # noqa: E402
from board_facts import child, parse  # noqa: E402

BOARDS = HERE.parent
REPO = BOARDS.parent
PROFILES = BOARDS / "fab-profiles.toml"
ROTATIONS = BOARDS / "jlcpcb-rotations.toml"
SCRATCH = Path(os.environ.get("FAB_SCRATCH", "/Volumes/Code Development/Claude-tmp/fab-package"))


# --- kicad-cli -------------------------------------------------------------------

def kicad_cli() -> str:
    for c in (shutil.which("kicad-cli"), "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"):
        if c and Path(c).exists():
            return c
    raise SystemExit("kicad-cli not found (it ships inside KiCad 10)")


def kicad(*args: str, cwd: Path | None = None) -> str:
    r = subprocess.run([kicad_cli(), *args], capture_output=True, text=True, cwd=cwd)
    noise = re.compile(r"^Fontconfig ")
    err = "\n".join(l for l in r.stderr.splitlines() if not noise.match(l))
    if r.returncode:
        raise RuntimeError(f"kicad-cli {' '.join(args[:3])}: {err or r.stdout}")
    return r.stdout


def kicad_version() -> str:
    return kicad("version").strip()


# --- the design at a commit ------------------------------------------------------

def extract(design: str, commit: str, dest: Path) -> Path:
    """Copy the design's directory at the commit into dest, at the path it had
    then, with the 3D models its layout references from inside the repository
    (paths like ${KIPRJMOD}/../../kicad_libraries/...), so the renders and the
    STEP draw every part. Return the layout."""
    where = hw_release.directory_at(design, commit)
    def archive(paths: list[str]) -> None:
        data = subprocess.run(["git", "-C", str(REPO), "archive", "--format=tar", commit, "--", *paths],
                              capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", str(dest)], input=data, check=True)
    archive([f"{where}/"])
    pcbs = sorted((dest / where).glob("*.kicad_pcb"))
    if len(pcbs) != 1:
        raise SystemExit(f"{design} at {commit[:10]}: expected one .kicad_pcb in {where}, found {len(pcbs)}")
    wanted = set()
    for ref in set(re.findall(r'\(model "([^"]+)"', pcbs[0].read_text())):
        if not ref.startswith("${KIPRJMOD}"):
            continue          # a KiCad library model, resolved by the installation
        path = os.path.normpath(f"{where}/{ref[len('${KIPRJMOD}'):].lstrip('/')}")
        if path.startswith("..") or (dest / path).exists():
            continue
        wanted.add(path)
    if wanted:
        dirs = sorted({os.path.dirname(p) for p in wanted})
        listing = set(subprocess.run(["git", "-C", str(REPO), "ls-tree", "-r", "--name-only", commit, "--",
                                      *[d + "/" for d in dirs]], capture_output=True, text=True).stdout.split("\n"))
        stems = {os.path.splitext(p)[0] for p in wanted}
        found = sorted(p for p in listing if p and os.path.splitext(p)[0] in stems)   # .wrl and .step alike
        for i in range(0, len(found), 200):
            archive(found[i:i + 200])
    return pcbs[0]


def stamp(pcb: Path, variables: dict[str, str]) -> None:
    """Give the copy's project the release's text variables."""
    pro = pcb.with_suffix(".kicad_pro")
    data = json.loads(pro.read_text()) if pro.exists() else {}
    data.setdefault("text_variables", {}).update(variables)
    pro.write_text(json.dumps(data, indent=2))


def zero_mask_margin(pcb: Path) -> None:
    text = pcb.read_text()
    text = re.sub(r"\(pad_to_mask_clearance [-\d.]+\)", "(pad_to_mask_clearance 0)", text)
    text = re.sub(r"\(solder_mask_min_width [-\d.]+\)", "(solder_mask_min_width 0)", text)
    pcb.write_text(text)


def copper_layers(board: list) -> int:
    layers = child(board, "layers")
    return sum(1 for item in layers[1:] if isinstance(item, list) and len(item) > 2
               and str(item[1]).endswith(".Cu") and item[2] in ("signal", "power", "mixed", "jumper"))


def footprints(board: list) -> dict[str, dict]:
    """Every footprint by reference: name, side, attributes and fields."""
    out = {}
    for fp in board[1:]:
        if not (isinstance(fp, list) and fp and fp[0] == "footprint"):
            continue
        props = {p[1]: p[2] for p in fp[1:] if isinstance(p, list) and p and p[0] == "property" and len(p) > 2}
        for t in fp[1:]:   # KiCad 6 and 7 keep the reference and value as fp_text
            if isinstance(t, list) and t and t[0] == "fp_text" and t[1] in ("reference", "value"):
                props.setdefault(t[1].capitalize(), t[2])
        attr = child(fp, "attr")
        flags = set(attr[1:]) if attr else set()
        if child(fp, "dnp"):
            flags.add("dnp")
        layer = child(fp, "layer")
        ref = props.get("Reference", "")
        if not ref:
            continue
        out[ref] = {
            "name": str(fp[1]).split(":")[-1],
            "side": "bottom" if layer and layer[1] == "B.Cu" else "top",
            "smd": "smd" in flags,
            "through_hole": "through_hole" in flags,
            "no_bom": "exclude_from_bom" in flags or "board_only" in flags,
            "no_pos": "exclude_from_pos_files" in flags or "board_only" in flags,
            "dnp": "dnp" in flags,
            "fields": props,
        }
    return out


# --- Gerbers and drill -----------------------------------------------------------

DATES = [
    (re.compile(r"^%TF\.CreationDate,[^*]*\*%$", re.M), "%TF.CreationDate,{iso}*%"),
    (re.compile(r"^(G04 Created by KiCad \([^)]*\)) date [^*]*\*$", re.M), r"\1 date {plain}*"),
    (re.compile(r"^(; DRILL file \{?KiCad [^ ]*\}?) date .*$", re.M), r"\1 date {iso}"),
    (re.compile(r"^; #@! TF\.CreationDate,.*$", re.M), "; #@! TF.CreationDate,{iso}"),
]


def set_dates(path: Path, when: datetime.datetime) -> None:
    iso = when.isoformat(timespec="seconds")
    plain = when.strftime("%Y-%m-%d %H:%M:%S")
    text = path.read_text()
    for rx, sub in DATES:
        text = rx.sub(sub.replace("{iso}", iso).replace("{plain}", plain), text)
    path.write_text(text)


def plot(pcb: Path, profile: dict, out: Path, variables: dict[str, str], when: datetime.datetime) -> list[Path]:
    board = parse(pcb.read_text())
    n_inner = copper_layers(board) - 2
    layers, names = [], {}
    for layer in profile["layers"]:
        if layer == "inner":
            for i in range(1, n_inner + 1):
                layers.append(f"In{i}.Cu")
                names[f"In{i}.Cu"] = profile["names"]["inner"].format(n=i)
        else:
            layers.append(layer)
            names[layer] = profile["names"][layer]
    raw = out / "raw"
    raw.mkdir()
    defines = [x for k, v in variables.items() for x in ("-D", f"{k}={v}")]
    kicad("pcb", "export", "gerbers", "--no-protel-ext", "--layers", ",".join(layers),
          *profile["gerber_options"], *defines, "--output", f"{raw}/", str(pcb))
    kicad("pcb", "export", "drill", *profile["drill_options"], "--output", f"{raw}/", str(pcb))
    files = []
    stem = pcb.stem
    for layer in layers:
        src = raw / f"{stem}-{layer.replace('.', '_')}.gbr"
        if not src.exists():
            raise RuntimeError(f"kicad-cli wrote no {src.name}")
        dst = out / f"{stem}-{names[layer]}.gbr"
        src.rename(dst)
        files.append(dst)
    for drl in sorted(raw.glob("*.drl")):
        dst = out / drl.name
        drl.rename(dst)
        files.append(dst)
    shutil.rmtree(raw)
    for f in files:
        set_dates(f, when)
    return files


def write_zip(path: Path, files: list[Path], when: datetime.datetime) -> None:
    stamp_time = when.timetuple()[:6]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(files, key=lambda p: p.name):
            info = zipfile.ZipInfo(f.name, date_time=stamp_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, f.read_bytes())


# --- BOM and placement -----------------------------------------------------------

def natural(ref: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", ref)]


def field(fp: dict, *names: str) -> str:
    for n in names:
        v = fp["fields"].get(n, "").strip()
        if v and v not in ("~",):
            return v
    return ""


def bom_rows(fps: dict[str, dict], profile: dict, problems: list[str]) -> list[dict]:
    kind = profile["bom"]
    groups: dict[tuple, list[str]] = {}
    for ref, fp in sorted(fps.items(), key=lambda kv: natural(kv[0])):
        if fp["no_bom"] or (fp["dnp"] and kind == "jlcpcb"):
            continue
        missing = [r for r in profile["require"] if not field(fp, r)]
        if missing and not fp["dnp"]:
            problems.append(f"{ref} ({fp['fields'].get('Value', '')}) has no {', '.join(missing)}")
            if kind == "jlcpcb":
                continue
        if kind == "jlcpcb":
            key = (field(fp, "LCSC"), fp["fields"].get("Value", ""), fp["name"])
        else:
            key = (field(fp, "MPN"), field(fp, "MFN", "Manufacturer"), fp["fields"].get("Value", ""),
                   fp["name"], "DNS" if fp["dnp"] else ("SMD" if fp["smd"] else "THT"))
        groups.setdefault(key, []).append(ref)
    rows = []
    for i, (key, refs) in enumerate(sorted(groups.items(), key=lambda kv: natural(kv[1][0])), 1):
        if kind == "jlcpcb":
            lcsc, value, name = key
            rows.append({"Comment": value, "Designator": ",".join(refs), "Footprint": name,
                         "LCSC": lcsc, "Quantity": len(refs)})
        else:
            mpn, mfr, value, name, typ = key
            rows.append({"Item #": i, "Designator": ",".join(refs), "Qty": len(refs),
                         "Manufacturer": mfr, "Mfg Part #": mpn, "Description / Value": value,
                         "Package/Footprint": name, "Type": typ, "Your Instructions / Notes": ""})
    return rows


def rotation_table() -> dict:
    return tomllib.loads(ROTATIONS.read_text())


def jlcpcb_correction(table: dict, design: str, ref: str, value: str, name: str):
    part = table.get("parts", {}).get(design, {})
    if ref in part:
        return part[ref], (0.0, 0.0)
    patterns = table.get("pattern", [])
    for text in (ref, value, name):
        for anchored in (True, False):
            for p in patterns:
                rx = f"(?:{p['regex']})$" if anchored else p["regex"]
                if re.search(rx, text):
                    off = p.get("offset", [0.0, 0.0])
                    return p["rotation"], (float(off[0]), float(off[1]))
    return None


def placement_rows(pcb: Path, design: str, fps: dict[str, dict], profile: dict) -> list[dict]:
    text = kicad("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
                 "--use-drill-file-origin", "--output", "/dev/stdout", str(pcb))
    rows = []
    table = rotation_table() if profile["placement"] == "jlcpcb" else None
    for r in csv.DictReader(io.StringIO(text[text.index("Ref"):])):
        ref = r["Ref"]
        fp = fps.get(ref)
        if not fp or fp["no_pos"] or fp["dnp"]:
            continue
        x, y, rot = float(r["PosX"]), float(r["PosY"]), float(r["Rot"])
        side = r["Side"]
        if table is not None:
            if side == "bottom":
                rot = (180 - rot) % 360
            fix = jlcpcb_correction(table, design, ref, r["Val"], fp["name"])
            if fix:
                delta, (ox, oy) = fix
                if ox or oy:
                    a = math.radians(rot)
                    dx, dy = ox * math.cos(a) + oy * math.sin(a), -ox * math.sin(a) + oy * math.cos(a)
                    x, y = x + (-dx if side == "bottom" else dx), y - dy
                rot = (rot + delta) % 360
            rows.append({"Designator": ref, "Val": r["Val"], "Package": fp["name"],
                         "Mid X": round(x, 6), "Mid Y": round(y, 6), "Rotation": float(rot), "Layer": side})
        else:
            rows.append({"pos_x": round(x, 6), "pos_y": round(y, 6), "rotation": rot, "side": side,
                         "designator": ref, "mpn": field(fp, "MPN"), "pack": field(fp, "Pack", "Package"),
                         "footprint": fp["name"], "value": r["Val"],
                         "mount_type": "smt" if fp["smd"] else "tht"})
    rows.sort(key=lambda row: natural(row.get("Designator") or row["designator"]))
    return rows


def write_csv(path: Path, rows: list[dict], header: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


BOM_HEADER = {
    "jlcpcb": ["Comment", "Designator", "Footprint", "LCSC", "Quantity"],
    "pcbway": ["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value",
               "Package/Footprint", "Type", "Your Instructions / Notes"],
}
POS_HEADER = {
    "jlcpcb": ["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"],
    "pcbway": ["pos_x", "pos_y", "rotation", "side", "designator", "mpn", "pack", "footprint", "value",
               "mount_type"],
}


# --- a package -------------------------------------------------------------------

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --- the release's documentation -------------------------------------------------

GEOMETRY = REPO / "Mechanical" / "tools" / "board_geometry.py"
FIT = HERE / "fit_render.py"
# The settings of the board-docs CMake target (../CMakeLists.txt), so a
# release's renders look like the site's.
RENDER = ["--rotate", "0,0,90", "--zoom", "0.5", "--preset", "follow_pcb_editor", "--quality", "high",
          "--width", "2400", "--height", "2400", "--background", "transparent"]


def pillow_python() -> str | None:
    """An interpreter that can import Pillow, for fit_render.py."""
    for exe in (os.environ.get("FIT_PYTHON"), sys.executable, shutil.which("python3.13"),
                "/opt/homebrew/bin/python3.13", shutil.which("python3")):
        if exe and subprocess.run([exe, "-c", "import PIL"], capture_output=True).returncode == 0:
            return exe
    return None


def make_docs(pcb: Path, dest: Path, stem: str) -> list[str]:
    """The release's documentation, from the stamped copy: schematic PDF, top
    and bottom renders, STEP and GLB of the assembled board, and the case
    inputs (the Edge.Cuts outline as DXF, board_geometry.py's outline and
    geometry). Returns warnings."""
    dest.mkdir(parents=True, exist_ok=True)
    warnings = []
    sch = pcb.with_suffix(".kicad_sch")
    if sch.exists():
        kicad("sch", "export", "pdf", "--no-background-color", "--output", str(dest / f"{stem}-schematic.pdf"), str(sch))
    else:
        warnings.append(f"no {sch.name}: no schematic PDF")
    fit = pillow_python()
    for side in ("top", "bottom"):
        out = dest / f"{stem}-{side}.png"
        raw = dest / f"{stem}-{side}.raw.png"
        kicad("pcb", "render", "--side", side, *RENDER, "--output", str(raw), str(pcb))
        if fit:
            subprocess.run([fit, str(FIT), str(raw), "--output", str(out)], check=True, capture_output=True)
            raw.unlink()
        else:
            raw.rename(out)
            warnings.append("Pillow not found (set FIT_PYTHON): renders left untrimmed")
    kicad("pcb", "export", "step", "--subst-models", "--force", "--output", str(dest / f"{stem}.step"), str(pcb))
    kicad("pcb", "export", "glb", "--subst-models", "--force", "--include-pads", "--include-silkscreen",
          "--include-soldermask", "--output", str(dest / f"{stem}.glb"), str(pcb))
    kicad("pcb", "export", "dxf", "--layers", "Edge.Cuts", "--output-units", "mm", "--mode-single",
          "--output", str(dest / f"{stem}-outline.dxf"), str(pcb))
    r = subprocess.run([sys.executable, str(GEOMETRY), str(pcb), "--scad", str(dest / f"{stem}-board_outline.scad"),
                        "--json", str(dest / f"{stem}-geometry.json")], capture_output=True, text=True)
    if r.returncode:
        warnings.append(f"board_geometry.py: {(r.stderr or r.stdout).strip().splitlines()[-1]}")
        r = subprocess.run([sys.executable, str(GEOMETRY), str(pcb), "--json", str(dest / f"{stem}-geometry.json")],
                           capture_output=True, text=True)
    return warnings


def run_checks(pcb: Path, dest: Path) -> dict:
    """ERC and DRC on the stamped copy; the reports are kept with the packages."""
    dest.mkdir(parents=True, exist_ok=True)
    out = {}
    sch = pcb.with_suffix(".kicad_sch")
    for kind, args, src in (("erc", ["sch", "erc"], sch),
                            ("drc", ["pcb", "drc", "--schematic-parity"], pcb)):
        if not src.exists():
            out[kind] = {"skipped": f"no {src.name}"}
            continue
        report = dest / f"{kind}.json"
        try:
            kicad(*args, "--format", "json", "--severity-error", "--severity-warning",
                  "--output", str(report), str(src))
        except (RuntimeError, subprocess.CalledProcessError) as exc:
            out[kind] = {"failed": str(exc).splitlines()[0] if str(exc) else "kicad-cli failed"}
            continue
        data = json.loads(report.read_text())
        items = [v for s in data.get("sheets", []) for v in s.get("violations", [])] \
            + data.get("violations", []) + data.get("unconnected_items", []) \
            + data.get("schematic_parity", [])
        counts: dict[str, int] = {}
        for v in items:
            counts[v.get("severity", "?")] = counts.get(v.get("severity", "?"), 0) + 1
        out[kind] = counts
    return out


def source_files(pcb: Path) -> list[Path]:
    """The project, its layout, its root schematic and every sheet it uses."""
    files = [p for p in (pcb.with_suffix(".kicad_pro"), pcb) if p.exists()]
    todo, seen = [pcb.with_suffix(".kicad_sch")], set()
    while todo:
        sch = todo.pop()
        if sch in seen or not sch.exists():
            continue
        seen.add(sch)
        for ref in re.findall(r'\(property "Sheet ?[Ff]ile(?:name)?" "([^"]+)"', sch.read_text()):
            todo.append((sch.parent / ref).resolve())
    return files + sorted(seen)


def build(design: str, commit: str, label: str, fabs: list[str], out: Path,
          when: datetime.datetime | None = None, package: int = 1, test: bool = False,
          checks: bool = True, docs: bool = False) -> dict:
    """Make the packages of one design at one commit; return the manifest.

    label is the release (r3), "draft", or "test". Refuses, unless test, when
    a fitted part lacks a field its fab requires. Writes into
    out/<design>-<label>/: a directory per fab and package, the ERC and DRC
    reports (checks/), and manifest.json, which accumulates packages made
    from the same commit."""
    profiles = tomllib.loads(PROFILES.read_text())
    unknown = [f for f in fabs if f not in profiles]
    if unknown:
        raise SystemExit(f"no fab profile {', '.join(unknown)}; profiles: {', '.join(profiles)}")
    commit = hw_release.git("rev-parse", f"{commit}^{{commit}}")
    if when is None:
        when = datetime.datetime.fromisoformat(hw_release.git("log", "-1", "--format=%cI", commit))
    codes = tomllib.loads((BOARDS / "boards.toml").read_text()).get("codes", {})
    name = design.rsplit("/", 1)[-1]
    num = label[1:] if re.fullmatch(r"r\d+", label) else "?"
    variables = {
        "DESIGN": name, "BOARD_CODE": codes.get(design, "??"), "RELEASE": label,
        "RELEASE_NUM": num, "RELEASE_DATE": when.date().isoformat(), "GIT_HASH": commit[:12],
    }
    table_commit = hw_release.git("log", "-1", "--format=%H", "--", str(ROTATIONS.relative_to(REPO)),
                                  check=False)
    fab_data_changed = hw_release.git("status", "--porcelain", "--", str(ROTATIONS.relative_to(REPO)),
                                      str(PROFILES.relative_to(REPO)), check=False).splitlines()
    top = out / f"{name}-{label}"
    mpath = top / "manifest.json"
    old = json.loads(mpath.read_text()) if mpath.exists() else {}
    if old and old.get("commit") != commit and label in ("draft", "test"):
        shutil.rmtree(top)          # a draft or test of another commit: replaced
        old = {}
    if old and old.get("commit") != commit:
        raise SystemExit(f"{top} holds packages made from {old.get('commit', '?')[:10]}, "
                         f"not {commit[:10]}: move it aside first")
    manifest = {
        "design": design, "release": label, "code": f"{variables['BOARD_CODE']}{num}",
        "tag": hw_release.tag_name(design, label) if num != "?" else "",
        "commit": commit, "date": when.isoformat(timespec="seconds"),
        "kicad": kicad_version(), "test": test, "variables": variables,
        "fab_data_uncommitted": [l[3:] for l in fab_data_changed],
        "checks": old.get("checks", {}), "docs": old.get("docs", {}),
        "docs_warnings": old.get("docs_warnings", []), "packages": dict(old.get("packages", {})),
    }
    SCRATCH.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
        base_src = Path(tmp) / "design"
        base_src.mkdir()
        base_pcb = extract(design, commit, base_src)
        stamp(base_pcb, variables)
        if checks:
            manifest["checks"] = run_checks(base_pcb, top / "checks")
        if docs:
            shutil.rmtree(top / "docs", ignore_errors=True)
            manifest["docs_warnings"] = make_docs(base_pcb, top / "docs", f"{name}-{label}")
            manifest["docs"] = {f.name: sha256(f) for f in sorted((top / "docs").iterdir())}
        for fab in fabs:
            profile = profiles[fab]
            if profile.get("identity_layer"):
                raise SystemExit(f"{fab}: identity_layer is not implemented yet")
            src = Path(tmp) / f"design-{fab}"
            shutil.copytree(base_pcb.parent, src, symlinks=True)
            pcb = src / base_pcb.name
            dest = top / f"{fab}-{package}"
            if dest.exists():
                shutil.rmtree(dest)
            dest.mkdir(parents=True)
            stem = f"{name}-{label}-{fab}-{package}"
            problems: list[str] = []
            if profile.get("sources"):
                files = source_files(pcb)
                zpath = dest / f"{stem}-sources.zip"
                with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
                    for f in files:
                        info = zipfile.ZipInfo(f"{name}/{f.resolve().relative_to(pcb.parent.resolve()).as_posix()}",
                                               date_time=when.timetuple()[:6])
                        info.compress_type = zipfile.ZIP_DEFLATED
                        z.writestr(info, f.read_bytes())
            else:
                if profile["mask_margin_zero"]:
                    zero_mask_margin(pcb)
                work = Path(tmp) / f"plot-{fab}"
                work.mkdir()
                files = plot(pcb, profile, work, variables, when)
                write_zip(dest / f"{stem}-gerbers.zip", files, when)
                fps = footprints(parse(pcb.read_text()))
                write_csv(dest / f"{stem}-bom.csv", bom_rows(fps, profile, problems),
                          BOM_HEADER[profile["bom"]])
                write_csv(dest / f"{stem}-cpl.csv", placement_rows(pcb, design, fps, profile),
                          POS_HEADER[profile["placement"]])
                if profile.get("netlist"):
                    kicad("pcb", "export", "ipcd356", "--output", str(dest / f"{stem}-netlist.ipc"), str(pcb))
                    set_dates(dest / f"{stem}-netlist.ipc", when)
            if problems and not test:
                shutil.rmtree(dest)
                raise SystemExit(f"{design} for {profile['fab']}: fitted parts lack required fields:\n  "
                                 + "\n  ".join(problems))
            manifest["packages"][f"{fab}-{package}"] = {
                "fab": profile["fab"], "package": package, "profile": fab,
                "rotation_table_commit": table_commit if profile.get("placement") == "jlcpcb" else "",
                "warnings": problems,
                "files": {f.name: sha256(f) for f in sorted(dest.iterdir())},
            }
    mpath.write_text(json.dumps(manifest, indent=1) + "\n")
    return manifest


# --- comparing with what a fab was sent ------------------------------------------

SKIP = re.compile(r"^(G04|%TF\.CreationDate|%TF\.ProjectId|%TF\.GenerationSoftware|"
                  r";|M48|%$|FMAT|METRIC|INCH|M30|G90|G05|%TF\.SameCoordinates)")

# Layer names in file names, for files without X2 attributes: the plugins' names,
# KiCad's own and the protel extensions.
NAMES = [
    (r"(CuTop|F[._]Cu|\.gtl$)", "F.Cu"), (r"(CuBottom|B[._]Cu|\.gbl$)", "B.Cu"),
    (r"(CuIn(\d+)|In(\d+)[._]Cu|\.g(\d+)$)", "In.Cu"),
    (r"(SilkTop|F[._]Silk|\.gto$)", "F.Silk"), (r"(SilkBottom|B[._]Silk|\.gbo$)", "B.Silk"),
    (r"(MaskTop|F[._]Mask|\.gts$)", "F.Mask"), (r"(MaskBottom|B[._]Mask|\.gbs$)", "B.Mask"),
    (r"(PasteTop|F[._]Paste|\.gtp$)", "F.Paste"), (r"(PasteBottom|B[._]Paste|\.gbp$)", "B.Paste"),
    (r"(EdgeCuts|Edge[._]Cuts|\.gm1$|\.gko$)", "Edge.Cuts"),
    (r"(User[._]Comments|Cmts[._]User)", "User.Comments"), (r"(F[._]Fab)", "F.Fab"),
]
FUNCTIONS = {"Legend,Top": "F.Silk", "Legend,Bot": "B.Silk", "Soldermask,Top": "F.Mask",
             "Soldermask,Bot": "B.Mask", "Paste,Top": "F.Paste", "Paste,Bot": "B.Paste",
             "Profile,NP": "Edge.Cuts"}


def layer_key(name: str, text: str) -> str | None:
    """The layer a Gerber file holds, from its X2 file function or its name."""
    m = re.search(r"%TF\.FileFunction,([^*]*)\*%", text)
    if m:
        f = m.group(1)
        c = re.match(r"Copper,L(\d+),(Top|Bot|Inr)", f)
        if c:
            return {"Top": "F.Cu", "Bot": "B.Cu"}.get(c[2], f"In{int(c[1]) - 1}.Cu")
        if f in FUNCTIONS:
            return FUNCTIONS[f]
        if f.startswith("Profile"):
            return "Edge.Cuts"
    for pat, key in NAMES:
        m = re.search(pat, name, re.I)
        if m:
            if key == "In.Cu":
                return f"In{next(g for g in m.groups()[1:] if g)}.Cu"
            return key
    return None


def gerber_ops(text: str) -> list[str]:
    """A Gerber file as a list of operations, each carrying the shape of its
    aperture rather than its D code: two plots of the same layout number
    their apertures differently when one leaves some pads out."""
    defs, cur, region, out = {}, "?", False, []
    for line in re.split(r"(?<=\*)\n?|\n", text):
        line = line.strip()
        if not line or line == "%" or SKIP.match(line):
            continue
        m = re.match(r"%ADD(\d+)(.*?)\*%?$", line)
        if m:
            defs[m[1]] = m[2]
            continue
        m = re.match(r"^(?:G54)?D(\d+)\*$", line)
        if m and int(m[1]) >= 10:
            cur = defs.get(m[1], "?")
            continue
        if line.startswith("G36"):
            region = True
        elif line.startswith("G37"):
            region = False
        if re.search(r"D0?[123]\*$", line):
            out.append(("region" if region else cur) + "|" + line)
        elif not line.startswith("%TA") and not line.startswith("%TD"):
            out.append(line)
    return out


def drill_ops(text: str) -> list[str]:
    """A drill file as hits, each carrying its tool's diameter, in mm."""
    inch = "INCH" in text
    tools, cur, out = {}, "?", []
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r"^T(\d+)C([\d.]+)", line)
        if m:
            tools[int(m[1])] = round(float(m[2]) * (25.4 if inch else 1), 3)
            continue
        m = re.match(r"^T(\d+)$", line)
        if m:
            cur = tools.get(int(m[1]), "?")
            continue
        if line.startswith(("X", "Y", "G85", "G00", "G01", "M15", "M16")):
            out.append(f"{cur}|{line}")
    return out


def gerber_set(source) -> dict[str, list[str]]:
    """Layer -> its operations, from a zip or a directory."""
    items: dict[str, list[str]] = {}
    if isinstance(source, Path) and source.is_dir():
        pairs = [(p.name, p.read_text(errors="replace")) for p in source.iterdir()]
    else:
        z = zipfile.ZipFile(source)
        pairs = [(n, z.read(n).decode(errors="replace")) for n in z.namelist()
                 if not n.endswith("/") and not n.startswith("__MACOSX")]
    for name, text in pairs:
        low = name.lower()
        if low.endswith((".drl", ".xln", ".exc")):
            key = "drill " + ("NPTH" if "npth" in low else "PTH")
            items.setdefault(key, []).extend(drill_ops(text))
            continue
        if low.endswith((".pdf", ".gbrjob", ".ipc", ".csv", ".xls", ".txt", ".pos", ".rpt")):
            continue
        key = layer_key(name, text)
        if key:
            items[key] = gerber_ops(text)
    return items


def compare_gerbers(new: Path, old) -> list[str]:
    """Each layer's operations, ours against theirs, ignoring their order."""
    from collections import Counter
    a, b = gerber_set(new), gerber_set(old)
    report = []
    for key in sorted(set(a) | set(b)):
        if key not in a or key not in b:
            report.append(f"{key}: only in {'ours' if key in a else 'theirs'}")
            continue
        ca, cb = Counter(a[key]), Counter(b[key])
        plus, minus = ca - cb, cb - ca
        if plus or minus:
            def shapes(c):
                by = Counter()
                for op, n in c.items():
                    by[op.split("|", 1)[0] if "|" in op else "(other)"] += n
                return ", ".join(f"{n} x {s}" for s, n in by.most_common(3))
            report.append(f"{key}: {sum(plus.values())} of {len(a[key])} operations only in ours"
                          + (f" ({shapes(plus)})" if plus else "")
                          + f", {sum(minus.values())} of {len(b[key])} only in theirs"
                          + (f" ({shapes(minus)})" if minus else ""))
    return report


def expand_refs(text: str) -> list[str]:
    refs = []
    for tok in re.split(r"[,\s]+", text or ""):
        m = re.match(r"^([A-Za-z_]+)(\d+)-(?:[A-Za-z_]+)?(\d+)$", tok)
        if m and int(m[3]) >= int(m[2]):
            refs += [f"{m[1]}{n}" for n in range(int(m[2]), int(m[3]) + 1)]
        elif tok:
            refs.append(tok)
    return refs


def read_rows(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig", errors="replace").lstrip("\ufeff")
    return [{(k or "").strip().strip('"').lstrip("\ufeff"): (v or "").strip().strip('"')
             for k, v in r.items()} for r in csv.DictReader(io.StringIO(text))]


def col(row: dict, *names: str) -> str:
    for n in names:
        if n in row:
            return row[n]
    return ""


def ref_map(path: Path, kind: str) -> dict[str, str]:
    out = {}
    for row in read_rows(path):
        if kind == "jlcpcb":
            val = col(row, "LCSC", "LCSC Part #", "LCSC Part", "JLCPCB Part #")
        else:
            val = col(row, "Mfg Part #*", "Mfg Part #", "MPN")
            if col(row, "Type").upper() == "DNS" or col(row, "DNP").strip() not in ("", "0", "False"):
                val = "(not fitted)"
        for ref in expand_refs(col(row, "Designator*", "Designator", "designator", "Ref")):
            out[ref] = val.strip()
    return out


def compare_bom(new: Path, old: Path, kind: str) -> list[str]:
    a, b = ref_map(new, kind), ref_map(old, kind)
    return [f"{r}: ours {a.get(r) or '(none)'}, theirs {b.get(r) or '(none)'}"
            for r in sorted(set(a) | set(b), key=natural) if (a.get(r) or "") != (b.get(r) or "")]


def placements(path: Path) -> dict[str, tuple]:
    out = {}
    for r in read_rows(path):
        ref = col(r, "Designator", "designator", "Ref")
        x = col(r, "Mid X", "pos_x", "PosX")
        if not ref or not x:
            continue
        y = col(r, "Mid Y", "pos_y", "PosY")
        rot = col(r, "Rotation", "rotation", "Rot")
        side = col(r, "Layer", "side", "Side").lower()
        side = "bottom" if side.startswith("b") else "top"
        num = lambda s: float(re.sub(r"[^\d.\-]", "", s))
        out[ref] = (num(x), num(y), num(rot) % 360, side)
    return out


def compare_cpl(new: Path, old: Path, kind: str) -> list[str]:
    """Positions and rotations by reference. A whole board moved by one offset,
    or drawn with Y the other way up, is reported once, not part by part."""
    a, b = placements(new), placements(old)
    common = [r for r in a if r in b]
    report = []
    best = (0.0, 0.0, 1)
    if common:
        fits = []
        for sy in (1, -1):
            dx = sorted(b[r][0] - a[r][0] for r in common)[len(common) // 2]
            dy = sorted(b[r][1] - sy * a[r][1] for r in common)[len(common) // 2]
            ok = sum(math.hypot(a[r][0] + dx - b[r][0], sy * a[r][1] + dy - b[r][1]) < 0.005 for r in common)
            fits.append((ok, dx, dy, sy))
        ok, dx, dy, sy = max(fits)
        if (abs(dx) > 0.005 or abs(dy) > 0.005 or sy < 0) and ok > len(common) / 2:
            best = (dx, dy, sy)
            report.append(f"(all: theirs = ours{' with Y negated' if sy < 0 else ''}"
                          f" + ({dx:.3f}, {dy:.3f}) mm: a different origin)")
    dx, dy, sy = best
    for ref in sorted(set(a) | set(b), key=natural):
        if ref not in a or ref not in b:
            report.append(f"{ref}: only in {'ours' if ref in a else 'theirs'}")
            continue
        (x1, y1, r1, s1), (x2, y2, r2, s2) = a[ref], b[ref]
        bits = []
        if math.hypot(x1 + dx - x2, sy * y1 + dy - y2) > 0.005:
            bits.append(f"position {x1:.3f},{y1:.3f} vs {x2:.3f},{y2:.3f}")
        if abs((r1 - r2 + 180) % 360 - 180) > 0.01:
            bits.append(f"rotation {r1:.0f} vs {r2:.0f}")
        if s1 != s2:
            bits.append(f"side {s1} vs {s2}")
        if bits:
            report.append(f"{ref}: " + "; ".join(bits))
    return report


_built: dict[tuple, dict] = {}


def compare(design: str, commit: str, fab: str, gerbers, bom: Path | None, cpl: Path | None,
            out: Path) -> dict[str, list[str]]:
    key = (design, commit, fab)
    if key not in _built:
        shutil.rmtree(out / f"{design.rsplit('/', 1)[-1]}-test", ignore_errors=True)
        manifest = build(design, commit, "test", [fab], out, test=True, checks=False)
        dest = out / f"{design.rsplit('/', 1)[-1]}-test" / f"{fab}-1"
        keep = out / "built" / f"{design.replace('/', '_')}-{commit[:10]}-{fab}"
        shutil.rmtree(keep, ignore_errors=True)
        shutil.copytree(dest, keep)
        _built[key] = {"dir": keep, "warnings": manifest["packages"][f"{fab}-1"]["warnings"]}
    got = _built[key]
    profile = tomllib.loads(PROFILES.read_text())[fab]
    ours = {p.name.rsplit("-", 1)[-1]: p for p in got["dir"].iterdir()}
    result = {"gerbers": compare_gerbers(ours["gerbers.zip"], gerbers)}
    if bom:
        result["bom"] = compare_bom(ours["bom.csv"], bom, profile["bom"])
    if cpl:
        result["cpl"] = compare_cpl(ours["cpl.csv"], cpl, profile["placement"])
    result["warnings"] = got["warnings"]
    return result


def committed_package(design: str, commit: str, fab: str) -> dict | None:
    """The package a fab was sent, as committed with the design."""
    where = hw_release.directory_at(design, commit)
    listing = hw_release.git("ls-tree", "-r", "--name-only", commit, "--", f"{where}/").splitlines()
    def pick(pattern):
        hits = sorted(p for p in listing if re.search(pattern, p))
        return hits[-1] if hits else None
    if fab == "jlcpcb":
        files = {"gerbers": pick(r"/jlcpcb/production_files/GERBER-[^/]*\.zip$"),
                 "bom": pick(r"/jlcpcb/production_files/BOM-[^/]*\.csv$"),
                 "cpl": pick(r"/jlcpcb/production_files/CPL-[^/]*\.csv$")}
    else:
        files = {"gerbers": pick(r"/pcbway_production/[^/]+/[^/]*gerber\.zip$"),
                 "bom": pick(r"/pcbway_production/[^/]+/[^/]*bom\.csv$"),
                 "cpl": pick(r"/pcbway_production/[^/]+/[^/]*positions\.csv$")}
    return files if files["gerbers"] else None


def sent_package(o: dict, data: Path) -> dict | None:
    """The files a fab was sent for an order, from the fab's downloads (data/orders)."""
    fab, note = o["fab"].lower(), o.get("note", "")
    if fab == "jlcpcb":
        zips = sorted(data.glob(f"jlcpcb/*/{o['fab_order']}/*.zip"))
        asm = re.findall(r"SMT\d+", note)
        extra = sorted(data.glob(f"jlcpcb/*/{asm[0]}/*")) if asm and o.get("assembled") else []
    elif fab == "pcbway":
        zips = sorted(data.glob(f"pcbway/{o['fab_order']}/W*/*.zip"))
        asm = re.findall(r"T-\w+", note)
        extra = sorted(data.glob(f"pcbway/{o['fab_order']}/{asm[0]}/*")) if asm else []
        zips = zips or [p for p in extra if p.suffix == ".zip"]
    else:
        return None
    zips = [z for z in zips if z.stat().st_size]
    if not zips:
        return None
    extra = [p for p in extra if p.stat().st_size and p.suffix.lower() in (".csv", ".xls")]
    pick = lambda pat: next((p for p in extra if re.search(pat, p.name, re.I)), None)
    return {"gerbers": zips[0], "bom": pick(r"bom"), "cpl": pick(r"cpl|pos|centroid")}


def generator(files: dict) -> str:
    """What made a sent package, from its file names."""
    g = files["gerbers"].name
    if g.startswith("GERBER-"):
        return "jlcpcb plugin"
    if g.endswith(".kicad_pcb.zip") or (files.get("bom") and files["bom"].name == "bom.csv"):
        return "fabrication toolkit"
    if g.endswith("-PCBWay.zip") or (files.get("cpl") and files["cpl"].name.endswith(("_cpl_jlc.csv", "_pos_pcb_way.csv"))):
        return "kibot"
    return "unknown"


def selftest(out: Path, only: str | None, data: Path | None) -> int:
    """Make the package of every ordered release again and compare it with the
    files the fab was sent: from the fabs' downloads when data/orders is here,
    else from the packages committed with the designs."""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    profiles = tomllib.loads(PROFILES.read_text())
    summary = []
    for o in hw_release.orders():
        fab = o["fab"].lower()
        if fab not in profiles or not o.get("source") or (only and only not in (o["design"], o["id"])):
            continue
        commit = hw_release.resolve(o["source"])
        tmp = None
        files = sent_package(o, data) if data else None
        origin = "sent"
        if not files:
            c = committed_package(o["design"], commit, fab)
            if not c:
                summary.append((o, "-", "no package to compare", "", ""))
                continue
            tmp = tempfile.TemporaryDirectory(dir=SCRATCH)
            files = {}
            for k, path in c.items():
                if path:
                    p = Path(tmp.name) / Path(path).name
                    p.write_bytes(subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{path}"],
                                                 capture_output=True, check=True).stdout)
                    files[k] = p
            origin = "committed"
        made_by = generator(files)
        print(f"== {o['id']}  {o['design']} {o['release']} at {commit[:10]}"
              f"  ({o.get('evidence')}; {origin}, {made_by})")
        try:
            result = compare(o["design"], commit, fab, files["gerbers"], files.get("bom"),
                             files.get("cpl"), out)
        except (RuntimeError, SystemExit, subprocess.CalledProcessError, OSError) as exc:
            print(f"   could not build: {str(exc).splitlines()[0] if str(exc) else exc!r}")
            summary.append((o, made_by, "could not build", "", ""))
            continue
        finally:
            if tmp:
                tmp.cleanup()
        verdict = []
        for part in ("gerbers", "bom", "cpl"):
            lines = result.get(part)
            if lines is None:
                print(f"   {part}: not sent")
                verdict.append("-")
            elif not lines:
                print(f"   {part}: same")
                verdict.append("same")
            else:
                print(f"   {part}: {len(lines)} differences")
                for line in lines[:14]:
                    print(f"     {line}")
                if len(lines) > 14:
                    print(f"     ... and {len(lines) - 14} more")
                verdict.append(f"{len(lines)} diff")
        for w in result.get("warnings", []):
            print(f"   warning: {w}")
        summary.append((o, made_by, *verdict))
    print("\nsummary: order, design, release, evidence, made by, gerbers, bom, cpl")
    for o, made_by, *v in summary:
        print(f"  {o['id']:24} {o['design']:40} {o['release']:3} {o.get('evidence', ''):9} {made_by:20} "
              + "  ".join(f"{x:10}" for x in v))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("design"); b.add_argument("--commit", required=True); b.add_argument("--label", required=True)
    b.add_argument("--fab", action="append", required=True); b.add_argument("--out", required=True, type=Path)
    b.add_argument("--package", type=int, default=1)
    c = sub.add_parser("compare")
    c.add_argument("design"); c.add_argument("--commit", required=True); c.add_argument("--fab", required=True)
    c.add_argument("--gerbers", required=True, type=Path); c.add_argument("--bom", type=Path)
    c.add_argument("--cpl", type=Path); c.add_argument("--out", type=Path, default=SCRATCH / "compare")
    s = sub.add_parser("selftest")
    s.add_argument("--only", help="a design or an order id")
    s.add_argument("--out", type=Path, default=SCRATCH / "selftest")
    s.add_argument("--data", type=Path, default=REPO.parent / "data" / "orders",
                   help="the fabs' downloads (the private data repository's orders/)")
    args = ap.parse_args()
    if args.cmd == "build":
        m = build(args.design, args.commit, args.label, args.fab, args.out, package=args.package)
        print(json.dumps(m, indent=1))
        return 0
    if args.cmd == "compare":
        r = compare(args.design, args.commit, args.fab, args.gerbers, args.bom, args.cpl, args.out)
        print(json.dumps(r, indent=1))
        return 1 if any(r[k] for k in ("gerbers", "bom", "cpl") if k in r) else 0
    SCRATCH.mkdir(parents=True, exist_ok=True)
    return selftest(args.out, args.only, args.data if args.data.is_dir() else None)


if __name__ == "__main__":
    sys.exit(main())
