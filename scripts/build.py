#!/usr/bin/env python3
"""zen-material build script: src/ templates + palette -> a ready chrome folder.

Writes into --out STAGING_DIR exactly what belongs in the user's Zen
``chrome/`` folder:

    palette.css  userChrome.css  userContent.css  [icons.css  icons/*.png]
    zen-material.json   (manifest: options used + files written)

install.sh runs this into a temp dir and then copies the result into the
profile. You can also run it by hand:

    python3 scripts/build.py --out /tmp/stage --icons md3 --seed '#4a90d9'

Python 3 standard library only; ImageMagick (``magick``) is needed to tint the
icon PNGs (not needed with ``--icons zen``).
"""

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import palette  # noqa: E402  (needs the sys.path entry above)

VERSION = "1.0.0"
ROOT = SCRIPTS_DIR.parent
SRC_CHROME = ROOT / "src" / "chrome"
SRC_ICONS = ROOT / "src" / "icons"
ICON_PACKS = ("plumpy", "md3", "solar", "iconsax", "zen")
FEATURES = ("frame", "transparent-newtab", "solid-menus", "bold-menus")
FEATURE_DEFAULTS = {"frame": True, "transparent-newtab": True,
                    "solid-menus": False, "bold-menus": False}
ICONS_BEGIN = "/* @icons-begin */"
ICONS_END = "/* @icons-end */"
ICONS_IMPORT_RE = re.compile(r'^\s*@import\s+url\(\s*["\']?icons\.css["\']?\s*\)\s*;?\s*$')
IMPORT_RE = re.compile(r'^\s*@import\b')
PENCIL_PLACEHOLDER = "{{PENCIL_DATA_URI}}"
ICON_DATA_URI_RE = re.compile(r"\{\{ICON_DATA_URI:([A-Za-z0-9_.-]+)\}\}")
ICON_REF_RE = re.compile(r'icons/([A-Za-z0-9_.-]+\.png)')


class BuildError(Exception):
    """A build or validation failure with a user-readable message."""


def need_magick():
    if shutil.which("magick") is None:
        raise BuildError("ImageMagick 'magick' was not found in PATH. Install it "
                         "(e.g. 'sudo pacman -S imagemagick' or 'sudo apt install "
                         "imagemagick'), or build with --icons zen to keep Zen's own icons.")


def run_magick(args):
    env = dict(os.environ, MAGICK_THREAD_LIMIT="1")
    proc = subprocess.run(["magick", *args], capture_output=True, env=env)
    if proc.returncode != 0:
        raise BuildError("magick failed: " + proc.stderr.decode("utf-8", "replace").strip())
    return proc.stdout


def tint_args(src, hex_color, dst):
    return [str(src), "-alpha", "on", "(", "+clone", "-alpha", "extract", ")",
            "(", "+clone", "-fill", hex_color, "-colorize", "100", ")",
            "-delete", "0", "+swap", "-compose", "CopyOpacity", "-composite",
            f"PNG32:{dst}"]


def tint_icons(pack, hex_color, out_dir):
    """Tint every top-level PNG of the pack into out_dir. Returns file names."""
    pack_dir = SRC_ICONS / pack
    pngs = sorted(p for p in pack_dir.glob("*.png") if p.is_file())
    if not pngs:
        raise BuildError(f"icon pack '{pack}' has no PNG files in {pack_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(run_magick, tint_args(p, hex_color, out_dir / p.name))
                   for p in pngs]
        for fut in futures:
            fut.result()  # re-raises BuildError
    return [p.name for p in pngs]


def icon_data_uri(png_path, size=32):
    data = run_magick([str(png_path), "-resize", f"{size}x{size}", "PNG32:-"])
    if not data.startswith(b"\x89PNG"):
        raise BuildError(f"magick did not produce a PNG for {png_path.name}")
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def pencil_data_uri(rename_png):
    return icon_data_uri(rename_png, size=40)


def strip_icon_regions(text, name):
    """Delete icons-begin..icons-end regions (inclusive) and the icons.css import."""
    out, inside, count = [], False, 0
    for line in text.splitlines(keepends=True):
        if not inside and ICONS_BEGIN in line:
            inside = True
            count += 1
        if inside:
            if ICONS_END in line:
                inside = False
            continue
        if ICONS_IMPORT_RE.match(line):
            continue
        out.append(line)
    if inside:
        raise BuildError(f"{name}: '{ICONS_BEGIN}' without a matching '{ICONS_END}'")
    return "".join(out)


def insert_after_imports(text, header):
    """Put header after the leading @import lines (imports stay first)."""
    lines = text.splitlines(keepends=True)
    last = -1
    for i, line in enumerate(lines):
        stripped = line.strip()
        if IMPORT_RE.match(line):
            last = i
        elif stripped and not stripped.startswith("/*") and last >= 0:
            break
        elif stripped and not stripped.startswith("/*") and last < 0 and i > 20:
            break
    if last < 0:
        return header + text
    return "".join(lines[:last + 1]) + "\n" + header + "".join(lines[last + 1:])


def make_header(kind, options, pack, features):
    feats = ", ".join(f for f in FEATURES if features[f]) or "none"
    return (f"/* {kind} - GENERATED by zen-material {VERSION} (scripts/build.py).\n"
            f"   Do not edit by hand: re-run install.sh instead.\n"
            f"   preset: {options.get('preset') or '(none)'}  seed: {options['seed']}  "
            f"icons: {pack}  radius: {options['radius']}\n"
            f"   features: {feats} */\n")


def read_template(name):
    path = SRC_CHROME / name
    if not path.is_file():
        raise BuildError(f"missing template {path}")
    return path.read_text(encoding="utf-8")


def append_features(text, kind, features):
    """Append features/<name>.<kind>.css for each enabled feature."""
    for feat in FEATURES:
        if not features[feat]:
            continue
        path = SRC_CHROME / "features" / f"{feat}.{kind}.css"
        if path.is_file():
            if not text.endswith("\n"):
                text += "\n"
            text += f"\n/* ---- feature: {feat} ---- */\n" + path.read_text(encoding="utf-8")
    return text


def check_features_exist(features):
    for feat in FEATURES:
        if features[feat]:
            have = [k for k in ("chrome", "content")
                    if (SRC_CHROME / "features" / f"{feat}.{k}.css").is_file()]
            if not have:
                raise BuildError(f"feature '{feat}' has no files in src/chrome/features/")


def balanced_braces(css):
    """True if { } balance, ignoring comments and string contents."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', '""', css)
    depth = 0
    for ch in css:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def validate(out, pack, css_names):
    problems = []
    for name in css_names:
        text = (out / name).read_text(encoding="utf-8")
        if not balanced_braces(text):
            problems.append(f"{name}: unbalanced braces")
        if "{{" in text or "}}" in text:
            problems.append(f"{name}: leftover '{{{{' / '}}}}' placeholder")
        if pack == "zen":
            if ICON_REF_RE.search(re.sub(r"/\*.*?\*/", "", text, flags=re.S)):
                problems.append(f"{name}: still references icons/*.png with --icons zen")
            if "@icons-begin" in text or "@icons-end" in text:
                problems.append(f"{name}: leftover icon markers")
        else:
            for ref in sorted(set(ICON_REF_RE.findall(text))):
                if not (out / "icons" / ref).is_file():
                    problems.append(f"{name}: references missing icons/{ref}")
    if problems:
        raise BuildError("validation failed:\n  " + "\n  ".join(problems))


def build(args):
    out = Path(args.out)
    pack = args.icons
    features = {
        "frame": not args.no_frame,
        "transparent-newtab": not args.no_transparent_newtab,
        "solid-menus": args.solid_menus,
        "bold-menus": args.bold_menus,
    }
    if pack != "zen":
        need_magick()
        if not (SRC_ICONS / pack).is_dir():
            raise BuildError(f"icon pack folder not found: {SRC_ICONS / pack}")
    check_features_exist(features)

    try:
        options = palette.resolve_options(
            preset=args.preset, seed=args.seed, menu_opacity=args.menu_opacity,
            sidebar_opacity=args.sidebar_opacity, frame_opacity=args.frame_opacity,
            radius=args.radius, icon_color=args.icon_color)
        pal = palette.build_palette(**palette.build_kwargs(options))
    except ValueError as exc:
        raise BuildError(str(exc)) from exc
    icon_hex = palette.icon_hex(pal)

    out.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(out / "icons", ignore_errors=True)
    written = []

    meta = dict(options)
    meta["icons"] = pack
    meta["features"] = [f for f in FEATURES if features[f]]
    (out / "palette.css").write_text(palette.render_css(pal, meta), encoding="utf-8")
    written.append("palette.css")

    pencil = None
    data_uri_cache = {}
    if pack != "zen":
        names = tint_icons(pack, icon_hex, out / "icons")
        written += [f"icons/{n}" for n in names]
        shutil.copyfile(SRC_CHROME / "icons.css", out / "icons.css")
        written.append("icons.css")

    def replace_icon_data_uri(match):
        icon_name = match.group(1)
        if icon_name not in data_uri_cache:
            png = out / "icons" / f"{icon_name}.png"
            if not png.is_file():
                raise BuildError(f"icons/{icon_name}.png is missing, cannot embed data URI")
            data_uri_cache[icon_name] = icon_data_uri(png, size=32)
        return data_uri_cache[icon_name]

    templates = {"userChrome.css": "chrome", "userContent.css": "content"}
    for name, kind in templates.items():
        text = append_features(read_template(name), kind, features)
        if pack == "zen":
            text = strip_icon_regions(text, name)
        else:
            if PENCIL_PLACEHOLDER in text:
                if pencil is None:
                    rename = out / "icons" / "rename.png"
                    if not rename.is_file():
                        raise BuildError("icons/rename.png is missing, cannot build the pencil icon")
                    pencil = pencil_data_uri(rename)
                text = text.replace(PENCIL_PLACEHOLDER, pencil)
            if ICON_DATA_URI_RE.search(text):
                text = ICON_DATA_URI_RE.sub(replace_icon_data_uri, text)
        text = insert_after_imports(text, make_header(name, options, pack, features))
        (out / name).write_text(text, encoding="utf-8")
        written.append(name)

    css_names = ["userChrome.css", "userContent.css", "palette.css"]
    if pack != "zen":
        css_names.append("icons.css")
    validate(out, pack, css_names)

    manifest = {
        "name": "zen-material",
        "version": VERSION,
        "built": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "options": {
            "icons": pack,
            "preset": options.get("preset"),
            "seed": options["seed"],
            "icon_color": options.get("icon_color"),
            "icon_hex": icon_hex,
            "menu_opacity": options["menu_opacity"],
            "sidebar_opacity": options["sidebar_opacity"],
            "frame_opacity": options["frame_opacity"],
            "radius": options["radius"],
            "features": features,
        },
        "files": sorted(written) + ["zen-material.json"],
    }
    (out / "zen-material.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                           encoding="utf-8")
    return manifest


def make_parser():
    p = argparse.ArgumentParser(
        description="Build zen-material (palette.css, userChrome.css, userContent.css, "
                    "icons) into a staging directory.")
    p.add_argument("--out", required=True, metavar="STAGING_DIR",
                   help="directory to write the chrome files into (created if missing)")
    p.add_argument("--icons", choices=ICON_PACKS, default="plumpy",
                   help="icon pack (default plumpy); 'zen' keeps Zen's own icons")
    p.add_argument("--preset", help="preset name from src/presets/ (default marble-yellow)")
    p.add_argument("--seed", type=palette._hex_arg, help="seed colour #rgb/#rrggbb (overrides preset)")
    p.add_argument("--icon-color", type=palette._hex_arg, help="icon tint colour (default: text colour)")
    p.add_argument("--menu-opacity", type=palette._opacity_arg, help="glass menu opacity 0-100")
    p.add_argument("--sidebar-opacity", type=palette._opacity_arg, help="sidebar opacity 0-100")
    p.add_argument("--frame-opacity", type=palette._opacity_arg,
                   help="frame and docked sidebar opacity 0-100")
    p.add_argument("--radius", choices=palette.RADIUS_CHOICES, help="corner radius set")
    p.add_argument("--no-frame", action="store_true", help="disable the frame feature")
    p.add_argument("--no-transparent-newtab", action="store_true",
                   help="disable the transparent-newtab feature")
    p.add_argument("--solid-menus", action="store_true", help="enable the solid-menus feature")
    p.add_argument("--bold-menus", action="store_true", help="enable the bold-menus feature")
    return p


def main(argv=None):
    args = make_parser().parse_args(argv)
    try:
        manifest = build(args)
    except BuildError as exc:
        print(f"build.py: error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"build.py: error: {exc}", file=sys.stderr)
        return 1
    opts = manifest["options"]
    print(f"built {len(manifest['files'])} files into {args.out} "
          f"(icons={opts['icons']}, preset={opts['preset'] or '-'}, seed={opts['seed']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
