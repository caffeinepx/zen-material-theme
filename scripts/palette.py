#!/usr/bin/env python3
"""zen-material palette generator: one seed colour -> palette.css.

Generates a dark, "Material You"-style tonal palette from a single seed
colour and writes it as ONE ``:root { ... }`` block containing every
``--zm-*`` variable listed in docs/CONTRACT.md section 1 (colours, radii,
``--zm-icon-size``). Python 3 standard library only.

Colour maths
------------
* sRGB <-> OKLab <-> OKLCH using Bjorn Ottosson's published matrices
  (https://bottosson.github.io/posts/oklab/).
* Gamut mapping: keep L and hue, binary-search the largest chroma whose
  linear-sRGB channels all lie in [0, 1].
* Colour difference: "Delta E OK" = Euclidean distance in OKLab x 100
  (so 1.0 is roughly a just-noticeable difference; < 3 counts as a match).
* Contrast: WCAG 2.x contrast ratio from relative luminance.

Role rules
----------
Every palette role uses the seed's hue. Its lightness is an absolute OKLab L
target (or, for the "bright" accent family, an offset from the normalised
seed L) and its chroma is a factor of the seed's chroma, so other hues and
saturations scale sensibly and a gray seed gives a neutral palette. The
factors were fitted so that seed #d7a542 with menu/sidebar opacity 74/70
reproduces the contract's Marble values with Delta E OK < 3 (see --check).

Public API (for scripts/build.py: ``import palette``)
-----------------------------------------------------
    parse_hex(text) -> (r, g, b)                 # raises ValueError
    list_presets(presets_dir=None) -> [dict]     # each preset JSON + "id"
    load_preset(name, presets_dir=None) -> dict  # raises ValueError
    resolve_options(preset=None, seed=None, menu_opacity=None,
                    sidebar_opacity=None, radius=None, icon_color=None,
                    presets_dir=None) -> dict
        # merges preset + explicit args (explicit args win) into the keyword
        # arguments for build_palette() plus "preset"; feed it to render_css
        # as meta too.
    build_palette(seed="#d7a542", menu_opacity=74, sidebar_opacity=70,
                  radius="default", icon_color=None, overrides=None) -> dict
        # {"--zm-name": "css value", ...} in contract order
    icon_hex(palette_dict) -> "#rrggbb"          # hex of --zm-icon
    render_css(palette_dict, meta) -> str        # full palette.css text
    contrast_report(palette_dict) -> dict        # WCAG text contrasts

CLI: run with --help. Typical uses:
    python3 scripts/palette.py --preset marble-blue --out palette.css
    python3 scripts/palette.py --seed '#4a90d9' --radius round --json
    python3 scripts/palette.py --check
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

DEFAULT_SEED = "#d7a542"
DEFAULT_MENU_OPACITY = 74
DEFAULT_SIDEBAR_OPACITY = 70
DEFAULT_FRAME_OPACITY = 100
DEFAULT_RADIUS = "default"
DEFAULT_PRESET = "marble-yellow"
DELTA_E_LIMIT = 3.0
MIN_TEXT_CONTRAST = 7.0

# Below this OKLCH chroma the seed counts as gray: hue is meaningless.
ACHROMATIC_CHROMA = 0.004
# Seed chroma used as the reference for the chroma factors is capped, so a
# neon seed does not turn the dark surfaces into coloured mud.
SEED_CHROMA_CAP = 0.17
# accent-bright = seed with its L clamped into this range (stays visible on
# the dark surfaces without glaring).
BRIGHT_L_RANGE = (0.66, 0.82)

RADII = {
    "--zm-radius-menu": {"compact": 12, "default": 20, "round": 24},
    "--zm-radius-item": {"compact": 8, "default": 12, "round": 16},
    "--zm-radius-sidebar": {"compact": 16, "default": 24, "round": 28},
    "--zm-radius-tab": {"compact": 10, "default": 14, "round": 18},
    "--zm-radius-tile": {"compact": 10, "default": 14, "round": 18},
    "--zm-radius-field": {"compact": 10, "default": 13, "round": 18},
    "--zm-radius-frame": {"compact": 12, "default": 20, "round": 24},
    "--zm-radius-pill": {"compact": 99, "default": 99, "round": 99},
}
RADIUS_CHOICES = ("compact", "default", "round")
ICON_SIZE = "16px"

# Role table, in contract order. Kinds:
#   seed    the input colour as given
#   tone    (L, chroma factor, alpha): absolute OKLab L, C = factor * seed C
#   bright  (dL, chroma factor): offset from the normalised seed L
#   white / black (alpha): neutral overlays, never tinted
#   copy    (other var, alpha or None): same RGB as another role
#   icon    --zm-text unless --icon-color is given
#   alpha   ("menu" | "sidebar"): surface-opaque RGB with an opacity arg
ROLES = [
    ("--zm-seed", "seed", ()),
    ("--zm-text", "tone", (0.972, 0.124, None)),
    ("--zm-text-muted", "copy", ("--zm-text", 0.67)),
    ("--zm-text-disabled", "copy", ("--zm-text", 0.38)),
    ("--zm-page", "tone", (0.215, 0.126, None)),
    ("--zm-frame", "frame_alpha", ()),
    ("--zm-sidebar-solid", "tone", (0.197, 0.110, None)),
    ("--zm-card", "tone", (0.250, 0.151, None)),
    ("--zm-card-hover", "tone", (0.280, 0.164, None)),
    ("--zm-surface-opaque", "tone", (0.228, 0.137, None)),
    ("--zm-surface", "alpha", ("menu",)),
    ("--zm-surface-sidebar", "alpha", ("sidebar",)),
    ("--zm-surface-solid", "copy", ("--zm-page", 0.94)),
    ("--zm-fill", "tone", (0.930, 0.534, 0.08)),
    ("--zm-fill-hover", "tone", (0.903, 0.235, 0.13)),
    ("--zm-fill-edge", "white", (0.03,)),
    ("--zm-edge", "white", (0.07,)),
    ("--zm-edge-strong", "white", (0.16,)),
    ("--zm-edge-hover", "white", (0.26,)),
    ("--zm-separator", "white", (0.10,)),
    ("--zm-accent", "tone", (0.426, 0.466, None)),
    ("--zm-accent-hover", "tone", (0.451, 0.543, None)),
    ("--zm-accent-bright", "bright", (0.0, 1.0)),
    ("--zm-accent-bright-hover", "bright", (0.051, 0.971)),
    ("--zm-accent-bright-active", "bright", (-0.056, 0.947)),
    ("--zm-accent-light", "bright", (0.112, 0.753)),
    ("--zm-link-hover", "bright", (0.073, 0.936)),
    ("--zm-link-active", "bright", (-0.047, 0.969)),
    ("--zm-essential-selected", "tone", (0.337, 0.201, 0.92)),
    ("--zm-essential-selected-hover", "tone", (0.372, 0.235, 0.92)),
    ("--zm-backdrop", "black", (0.45,)),
    ("--zm-icon", "icon", ()),
]

# Contract section 1 "Marble value today" (seed #d7a542, opacity 74/70).
# --zm-edge is unified to the chrome value .07.
MARBLE_REFERENCE = {
    "--zm-seed": (215, 165, 66, None),
    "--zm-text": (251, 245, 234, None),
    "--zm-text-muted": (251, 245, 234, 0.67),
    "--zm-text-disabled": (251, 245, 234, 0.38),
    "--zm-page": (29, 25, 17, None),
    "--zm-frame": (29, 25, 17, None),
    "--zm-sidebar-solid": (24, 21, 14, None),
    "--zm-card": (38, 33, 23, None),
    "--zm-card-hover": (46, 40, 29, None),
    "--zm-surface-opaque": (32, 28, 19, None),
    "--zm-surface": (32, 28, 19, 0.74),
    "--zm-surface-sidebar": (32, 28, 19, 0.70),
    "--zm-surface-solid": (29, 25, 17, 0.94),
    "--zm-fill": (253, 229, 180, 0.08),
    "--zm-fill-hover": (232, 222, 201, 0.13),
    "--zm-fill-edge": (255, 255, 255, 0.03),
    "--zm-edge": (255, 255, 255, 0.07),
    "--zm-edge-strong": (255, 255, 255, 0.16),
    "--zm-edge-hover": (255, 255, 255, 0.26),
    "--zm-separator": (255, 255, 255, 0.10),
    "--zm-accent": (94, 76, 38, None),
    "--zm-accent-hover": (104, 82, 36, None),
    "--zm-accent-bright": (215, 165, 66, None),
    "--zm-accent-bright-hover": (230, 182, 88, None),
    "--zm-accent-bright-active": (195, 148, 55, None),
    "--zm-accent-light": (240, 205, 135, None),
    "--zm-link-hover": (235, 190, 100, None),
    "--zm-link-active": (200, 150, 55, None),
    "--zm-essential-selected": (62, 54, 40, 0.92),
    "--zm-essential-selected-hover": (72, 63, 46, 0.92),
    "--zm-backdrop": (0, 0, 0, 0.45),
    "--zm-icon": (251, 245, 234, None),
}

# Extra seeds exercised by --check (besides every preset).
TEST_SEEDS = ["#4a90d9", "#3fae6a", "#d9534f", "#8e6ad9", "#e070b0", "#8a8a8a"]


def default_presets_dir():
    """Return zen-material/src/presets next to this script's parent."""
    return Path(__file__).resolve().parent.parent / "src" / "presets"


# --------------------------------------------------------------------------
# Colour maths
# --------------------------------------------------------------------------

def srgb_to_linear(c):
    """sRGB channel 0..1 -> linear-light 0..1."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c):
    """Linear-light channel 0..1 -> sRGB 0..1."""
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (c ** (1 / 2.4)) - 0.055


def rgb_to_oklab(rgb):
    """(r, g, b) 0..255 -> (L, a, b) OKLab."""
    r, g, b = (srgb_to_linear(v / 255.0) for v in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def oklab_to_linear_rgb(lab):
    """(L, a, b) OKLab -> linear sRGB floats (may fall outside 0..1)."""
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def oklab_to_oklch(lab):
    """(L, a, b) -> (L, C, h degrees)."""
    L, a, b = lab
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360.0


def oklch_to_oklab(lch):
    """(L, C, h degrees) -> (L, a, b)."""
    L, C, h = lch
    rad = math.radians(h)
    return L, C * math.cos(rad), C * math.sin(rad)


def rgb_to_oklch(rgb):
    """(r, g, b) 0..255 -> (L, C, h)."""
    return oklab_to_oklch(rgb_to_oklab(rgb))


def in_gamut(linear, eps=1e-7):
    """True if every linear-sRGB channel is within [0, 1]."""
    return all(-eps <= v <= 1 + eps for v in linear)


def gamut_clamp(lch):
    """Reduce chroma (keeping L and hue) until the colour fits in sRGB."""
    L, C, h = lch
    L = min(max(L, 0.0), 1.0)
    if in_gamut(oklab_to_linear_rgb(oklch_to_oklab((L, C, h)))):
        return L, C, h
    lo, hi = 0.0, C
    for _ in range(30):
        mid = (lo + hi) / 2
        if in_gamut(oklab_to_linear_rgb(oklch_to_oklab((L, mid, h)))):
            lo = mid
        else:
            hi = mid
    return L, lo, h


def oklch_to_rgb(lch):
    """(L, C, h) -> (r, g, b) 0..255 ints, gamut-clamped first."""
    linear = oklab_to_linear_rgb(oklch_to_oklab(gamut_clamp(lch)))
    return tuple(
        int(round(min(max(linear_to_srgb(min(max(v, 0.0), 1.0)), 0.0), 1.0) * 255))
        for v in linear
    )


def delta_e_ok(rgb1, rgb2):
    """Delta E OK: Euclidean distance in OKLab, scaled x100."""
    return 100.0 * math.dist(rgb_to_oklab(rgb1), rgb_to_oklab(rgb2))


def relative_luminance(rgb):
    """WCAG relative luminance of an opaque (r, g, b) 0..255 colour."""
    r, g, b = (srgb_to_linear(v / 255.0) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg):
    """WCAG 2.x contrast ratio between two opaque colours."""
    l1, l2 = sorted((relative_luminance(fg), relative_luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


# --------------------------------------------------------------------------
# Parsing / formatting
# --------------------------------------------------------------------------

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_CSS_RGB_RE = re.compile(
    r"^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([0-9.]+)\s*)?\)$"
)


def parse_hex(text):
    """'#abc', 'abc', '#aabbcc' or 'aabbcc' -> (r, g, b). Raises ValueError."""
    match = _HEX_RE.match(str(text).strip())
    if not match:
        raise ValueError(f"invalid hex colour {text!r} (want #rgb or #rrggbb)")
    digits = match.group(1)
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(rgb):
    """(r, g, b) -> '#rrggbb'."""
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def format_alpha(alpha):
    """0.70 -> '0.7', 0.74 -> '0.74', 1 -> '1' (2 decimals, trailing zeros cut)."""
    text = f"{alpha:.2f}".rstrip("0").rstrip(".")
    return text or "0"


def css_color(rgb, alpha=None):
    """(r, g, b) [+ alpha] -> 'rgb(r, g, b)' or 'rgba(r, g, b, a)'."""
    r, g, b = rgb
    if alpha is None:
        return f"rgb({r}, {g}, {b})"
    return f"rgba({r}, {g}, {b}, {format_alpha(alpha)})"


def parse_css_color(value):
    """'rgb(..)' / 'rgba(..)' / hex -> (r, g, b, alpha or None), else None."""
    value = value.strip()
    match = _CSS_RGB_RE.match(value)
    if match:
        r, g, b, a = match.groups()
        return int(r), int(g), int(b), (float(a) if a is not None else None)
    try:
        return parse_hex(value) + (None,)
    except ValueError:
        return None


# --------------------------------------------------------------------------
# Palette construction
# --------------------------------------------------------------------------

def seed_lch(seed_rgb):
    """Seed OKLCH, with gray seeds forced to C=0, h=0 (no stray hue)."""
    L, C, h = rgb_to_oklch(seed_rgb)
    if C < ACHROMATIC_CHROMA:
        return L, 0.0, 0.0
    return L, C, h


def tone(seed, lightness, chroma_factor):
    """A tonal role: absolute L, chroma = factor x (capped) seed chroma."""
    _, C, h = seed
    return oklch_to_rgb((lightness, chroma_factor * min(C, SEED_CHROMA_CAP), h))


def bright(seed, delta_l, chroma_factor):
    """A bright-accent role: normalised seed L + delta, scaled seed chroma."""
    L, C, h = seed
    lo, hi = BRIGHT_L_RANGE
    base = min(max(L, lo), hi)
    return oklch_to_rgb((base + delta_l, chroma_factor * C, h))


def _check_opacity(value, name):
    """Validate a 0-100 opacity percentage and return it as 0..1."""
    if not 0 <= float(value) <= 100:
        raise ValueError(f"{name} must be 0-100, got {value}")
    return float(value) / 100.0


def compute_role_colors(seed_rgb, menu_alpha, sidebar_alpha, icon_rgb=None,
                        frame_alpha=1.0):
    """Evaluate ROLES -> {var: (r, g, b, alpha or None)}."""
    seed = seed_lch(seed_rgb)
    out = {}
    for var, kind, params in ROLES:
        if kind == "seed":
            out[var] = tuple(seed_rgb) + (None,)
        elif kind == "tone":
            lightness, factor, alpha = params
            out[var] = tone(seed, lightness, factor) + (alpha,)
        elif kind == "bright":
            out[var] = bright(seed, *params) + (None,)
        elif kind == "white":
            out[var] = (255, 255, 255, params[0])
        elif kind == "black":
            out[var] = (0, 0, 0, params[0])
        elif kind == "copy":
            source, alpha = params
            out[var] = out[source][:3] + (alpha,)
        elif kind == "alpha":
            alpha = menu_alpha if params[0] == "menu" else sidebar_alpha
            out[var] = out["--zm-surface-opaque"][:3] + (alpha,)
        elif kind == "frame_alpha":
            alpha = None if frame_alpha >= 1.0 else frame_alpha
            out[var] = out["--zm-page"][:3] + (alpha,)
        elif kind == "icon":
            rgb = tuple(icon_rgb) if icon_rgb else out["--zm-text"][:3]
            out[var] = rgb + (None,)
        else:  # pragma: no cover - table typo guard
            raise ValueError(f"unknown role kind {kind!r} for {var}")
    return out


def build_palette(seed=DEFAULT_SEED, menu_opacity=DEFAULT_MENU_OPACITY,
                  sidebar_opacity=DEFAULT_SIDEBAR_OPACITY, radius=DEFAULT_RADIUS,
                  icon_color=None, overrides=None,
                  frame_opacity=DEFAULT_FRAME_OPACITY):
    """Build the full palette.

    seed / icon_color: hex strings (with or without '#', 3 or 6 digits) or
    (r, g, b) tuples. menu_opacity / sidebar_opacity / frame_opacity: 0-100.
    radius: 'compact' | 'default' | 'round'. overrides: optional
    {var: css value} applied last (a non-colour value is passed through
    verbatim).

    Returns {"--zm-name": "css value"} with every contract variable.
    Raises ValueError on bad input.
    """
    seed_rgb = parse_hex(seed) if isinstance(seed, str) else tuple(seed)
    icon_rgb = None
    if icon_color:
        icon_rgb = parse_hex(icon_color) if isinstance(icon_color, str) else tuple(icon_color)
    if radius not in RADIUS_CHOICES:
        raise ValueError(f"radius must be one of {RADIUS_CHOICES}, got {radius!r}")
    colors = compute_role_colors(
        seed_rgb,
        _check_opacity(menu_opacity, "menu opacity"),
        _check_opacity(sidebar_opacity, "sidebar opacity"),
        icon_rgb,
        _check_opacity(frame_opacity, "frame opacity"),
    )
    palette = {var: css_color(rgba[:3], rgba[3]) for var, rgba in colors.items()}
    for var, sizes in RADII.items():
        palette[var] = f"{sizes[radius]}px"
    palette["--zm-icon-size"] = ICON_SIZE
    for var, value in (overrides or {}).items():
        if not var.startswith("--zm-"):
            raise ValueError(f"override {var!r} is not a --zm-* variable")
        palette[var] = str(value)
    return palette


def palette_rgba(palette, var):
    """Parse one palette entry back to (r, g, b, alpha or None)."""
    parsed = parse_css_color(palette[var])
    if parsed is None:
        raise ValueError(f"{var} is not an rgb()/rgba()/hex colour: {palette[var]!r}")
    return parsed


def icon_hex(palette):
    """'#rrggbb' of --zm-icon (build.py tints the icon PNGs with it)."""
    return to_hex(palette_rgba(palette, "--zm-icon")[:3])


def contrast_report(palette):
    """WCAG contrast of --zm-text on --zm-page and on --zm-surface-opaque."""
    text = palette_rgba(palette, "--zm-text")[:3]
    return {
        "text_on_page": contrast_ratio(text, palette_rgba(palette, "--zm-page")[:3]),
        "text_on_surface_opaque": contrast_ratio(
            text, palette_rgba(palette, "--zm-surface-opaque")[:3]),
    }


# --------------------------------------------------------------------------
# Presets and option resolution
# --------------------------------------------------------------------------

def list_presets(presets_dir=None):
    """All presets in presets_dir as dicts (plus "id" = file stem), sorted."""
    directory = Path(presets_dir) if presets_dir else default_presets_dir()
    presets = []
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        data["id"] = path.stem
        presets.append(data)
    return presets


def load_preset(name, presets_dir=None):
    """Load src/presets/<name>.json. Raises ValueError if missing/invalid."""
    if not re.match(r"^[A-Za-z0-9_-]+$", name or ""):
        raise ValueError(f"invalid preset name {name!r}")
    directory = Path(presets_dir) if presets_dir else default_presets_dir()
    path = directory / f"{name}.json"
    if not path.is_file():
        known = ", ".join(p["id"] for p in list_presets(directory)) or "none"
        raise ValueError(f"unknown preset {name!r} (available: {known})")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"preset {path} is not valid JSON: {exc}") from exc
    if "seed" not in data:
        raise ValueError(f"preset {path} has no \"seed\"")
    data["id"] = name
    return data


def resolve_options(preset=None, seed=None, menu_opacity=None, sidebar_opacity=None,
                    radius=None, icon_color=None, presets_dir=None,
                    frame_opacity=None):
    """Merge a preset with explicit options; explicit (non-None) values win.

    With neither preset nor seed, the default preset (marble-yellow) is used
    if it exists, else DEFAULT_SEED. Returns a dict with the build_palette()
    keyword arguments plus "preset" (name or None).
    """
    data = {}
    if preset is None and seed is None:
        try:
            data = load_preset(DEFAULT_PRESET, presets_dir)
            preset = DEFAULT_PRESET
        except ValueError:
            data = {}
    elif preset is not None:
        data = load_preset(preset, presets_dir)

    def pick(explicit, key, default):
        if explicit is not None:
            return explicit
        return data.get(key, default)

    return {
        "preset": preset,
        "seed": pick(seed, "seed", DEFAULT_SEED),
        "menu_opacity": pick(menu_opacity, "menu_opacity", DEFAULT_MENU_OPACITY),
        "sidebar_opacity": pick(sidebar_opacity, "sidebar_opacity", DEFAULT_SIDEBAR_OPACITY),
        "frame_opacity": pick(frame_opacity, "frame_opacity", DEFAULT_FRAME_OPACITY),
        "radius": pick(radius, "radius", DEFAULT_RADIUS),
        "icon_color": pick(icon_color, "icon_color", None),
        "overrides": dict(data.get("overrides", {})),
    }


def build_kwargs(options):
    """Keep only the build_palette() keyword arguments from resolve_options()."""
    keys = ("seed", "menu_opacity", "sidebar_opacity", "frame_opacity", "radius", "icon_color", "overrides")
    return {k: options[k] for k in keys if k in options}


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------

def _comment_safe(text):
    """Make text safe inside a /* */ comment."""
    return str(text).replace("*/", "* /")


def render_css(palette, meta=None):
    """Render palette.css: a header comment plus one :root { ... } block.

    meta (all optional): preset, seed, menu_opacity, sidebar_opacity, radius,
    icon_color, overrides - only used for the header comment.
    """
    meta = meta or {}
    seed = meta.get("seed") or palette.get("--zm-seed", "?")
    if isinstance(seed, str):
        try:
            seed = to_hex(parse_hex(seed))
        except ValueError:
            pass
    lines = [
        "/* zen-material palette - GENERATED by scripts/palette.py, do not edit by hand.",
        f" * preset: {_comment_safe(meta.get('preset') or '(none)')}",
        f" * seed: {_comment_safe(seed)}",
        f" * menu opacity: {meta.get('menu_opacity', DEFAULT_MENU_OPACITY)}"
        f"  sidebar opacity: {meta.get('sidebar_opacity', DEFAULT_SIDEBAR_OPACITY)}"
        f"  frame opacity: {meta.get('frame_opacity', DEFAULT_FRAME_OPACITY)}"
        f"  radius: {_comment_safe(meta.get('radius', DEFAULT_RADIUS))}",
        f" * icon colour: {_comment_safe(meta.get('icon_color') or 'text colour')}",
    ]
    if meta.get("overrides"):
        lines.append(f" * overrides: {_comment_safe(', '.join(sorted(meta['overrides'])))}")
    lines += [
        " * To regenerate, re-run install.sh with the colour/shape options you want",
        " * (it calls scripts/palette.py), or directly:",
        " *   python3 scripts/palette.py --preset NAME | --seed HEX [--menu-opacity N]",
        " *     [--sidebar-opacity N] [--radius compact|default|round] --out palette.css",
        " */",
        ":root {",
    ]
    lines += [f"  {var}: {value};" for var, value in palette.items()]
    lines.append("}")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# Check / preview
# --------------------------------------------------------------------------

def calibration_rows():
    """[(var, expected css, generated css, deltaE, alpha_ok)] for the Marble seed."""
    palette = build_palette(DEFAULT_SEED, DEFAULT_MENU_OPACITY, DEFAULT_SIDEBAR_OPACITY)
    rows = []
    for var, (r, g, b, alpha) in MARBLE_REFERENCE.items():
        gr, gg, gb, galpha = palette_rgba(palette, var)
        dE = delta_e_ok((r, g, b), (gr, gg, gb))
        alpha_ok = (alpha is None and galpha is None) or (
            alpha is not None and galpha is not None and abs(alpha - galpha) < 1e-9)
        rows.append((var, css_color((r, g, b), alpha), palette[var], dE, alpha_ok))
    return rows


def contrast_cases(presets_dir=None):
    """[(label, seed hex, contrast dict)] for every preset and TEST_SEEDS."""
    cases = []
    for preset in list_presets(presets_dir):
        opts = resolve_options(preset=preset["id"], presets_dir=presets_dir)
        pal = build_palette(**build_kwargs(opts))
        cases.append((f"preset {preset['id']}", to_hex(parse_hex(opts["seed"])),
                      contrast_report(pal)))
    for seed in TEST_SEEDS:
        cases.append((f"seed {seed}", seed, contrast_report(build_palette(seed))))
    return cases


def run_check(presets_dir=None, out=sys.stdout):
    """Print the calibration + contrast tables. Return 0 on pass, 1 on fail."""
    failed = False
    rows = calibration_rows()
    width = max(len(r[0]) for r in rows)
    out.write(f"Calibration: seed {DEFAULT_SEED}, menu {DEFAULT_MENU_OPACITY}, "
              f"sidebar {DEFAULT_SIDEBAR_OPACITY} (Delta E OK = 100 x OKLab distance, "
              f"limit < {DELTA_E_LIMIT:g})\n")
    out.write(f"{'variable':<{width}} | {'expected':<26} | {'generated':<26} | dE\n")
    out.write("-" * (width + 68) + "\n")
    for var, expected, generated, dE, alpha_ok in rows:
        flag = ""
        if dE >= DELTA_E_LIMIT or not alpha_ok:
            flag = "  FAIL" + ("" if alpha_ok else " (alpha)")
            failed = True
        out.write(f"{var:<{width}} | {expected:<26} | {generated:<26} | {dE:5.2f}{flag}\n")
    max_dE = max(r[3] for r in rows)
    mean_dE = sum(r[3] for r in rows) / len(rows)
    out.write(f"max dE = {max_dE:.2f}, mean dE = {mean_dE:.2f}\n\n")

    out.write(f"Text contrast (WCAG, need >= {MIN_TEXT_CONTRAST:g})\n")
    out.write(f"{'case':<26} {'seed':<8}  text/page  text/surface-opaque\n")
    for label, seed, report in contrast_cases(presets_dir):
        low = min(report.values()) < MIN_TEXT_CONTRAST
        failed |= low
        out.write(f"{label:<26} {seed:<8}  {report['text_on_page']:9.2f}  "
                  f"{report['text_on_surface_opaque']:9.2f}{'  FAIL' if low else ''}\n")
    out.write("\nRESULT: " + ("FAIL" if failed else "PASS") + "\n")
    return 1 if failed else 0


def render_preview(palette, use_color=True):
    """Human-readable listing with truecolor swatches and contrast numbers."""
    lines = []
    for var, value in palette.items():
        parsed = parse_css_color(value)
        swatch = "      "
        if parsed and use_color:
            r, g, b, _ = parsed
            swatch = f"\x1b[48;2;{r};{g};{b}m      \x1b[0m"
        lines.append(f"{swatch} {var:<30} {value}")
    report = contrast_report(palette)
    lines.append("")
    lines.append(f"contrast text/page = {report['text_on_page']:.2f}, "
                 f"text/surface-opaque = {report['text_on_surface_opaque']:.2f} "
                 f"(need >= {MIN_TEXT_CONTRAST:g})")
    lines.append(f"icon_hex = {icon_hex(palette)}")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def _hex_arg(text):
    """argparse type: validated hex colour, normalised to '#rrggbb'."""
    try:
        return to_hex(parse_hex(text))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def _opacity_arg(text):
    """argparse type: number 0-100."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number: {text!r}") from None
    if not 0 <= value <= 100:
        raise argparse.ArgumentTypeError(f"must be 0-100, got {text}")
    return int(value) if value.is_integer() else value


def make_parser():
    """Build the argparse parser."""
    p = argparse.ArgumentParser(
        description="Generate zen-material palette.css from one seed colour.")
    p.add_argument("--seed", type=_hex_arg, help="seed colour, #rgb or #rrggbb "
                   "(overrides the preset's seed)")
    p.add_argument("--preset", help="load src/presets/NAME.json "
                   f"(default {DEFAULT_PRESET} when no --seed)")
    p.add_argument("--menu-opacity", type=_opacity_arg,
                   help=f"glass menu opacity 0-100 (default {DEFAULT_MENU_OPACITY})")
    p.add_argument("--sidebar-opacity", type=_opacity_arg,
                   help=f"floating sidebar opacity 0-100 (default {DEFAULT_SIDEBAR_OPACITY})")
    p.add_argument("--frame-opacity", type=_opacity_arg,
                   help=f"frame and docked sidebar opacity 0-100 (default {DEFAULT_FRAME_OPACITY})")
    p.add_argument("--radius", choices=RADIUS_CHOICES,
                   help=f"corner radius set (default {DEFAULT_RADIUS})")
    p.add_argument("--icon-color", type=_hex_arg,
                   help="override --zm-icon (default: the text colour)")
    p.add_argument("--out", help="write palette.css here (default: stdout)")
    p.add_argument("--presets-dir", help="presets directory (default: src/presets)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--list-presets", action="store_true", help="list presets and exit")
    mode.add_argument("--check", action="store_true",
                      help="verify Marble calibration (dE < 3) and text contrast (>= 7)")
    mode.add_argument("--json", action="store_true",
                      help="print the resolved palette as JSON (+ icon_hex)")
    mode.add_argument("--preview", action="store_true",
                      help="print the palette with colour swatches and contrast")
    return p


def main(argv=None):
    """CLI entry point. Returns the process exit code."""
    parser = make_parser()
    args = parser.parse_args(argv)

    if args.list_presets:
        for preset in list_presets(args.presets_dir):
            print(f"{preset['id']:<16} {preset.get('seed', '?'):<8}  "
                  f"{preset.get('description', '')}")
        return 0
    if args.check:
        return run_check(args.presets_dir)

    try:
        options = resolve_options(args.preset, args.seed, args.menu_opacity,
                                  args.sidebar_opacity, args.radius, args.icon_color,
                                  args.presets_dir, frame_opacity=args.frame_opacity)
        palette = build_palette(**build_kwargs(options))
    except ValueError as exc:
        parser.error(str(exc))

    if args.json:
        text = json.dumps({**palette, "icon_hex": icon_hex(palette)}, indent=2) + "\n"
    elif args.preview:
        text = render_preview(palette, use_color=sys.stdout.isatty() and not args.out)
    else:
        text = render_css(palette, options)

    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
