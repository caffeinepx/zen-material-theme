#!/usr/bin/env bash
# zen-material installer: builds the theme and copies it into a Zen chrome folder.
# Run ./install.sh --help for all options.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PALETTE_PY="$SCRIPT_DIR/scripts/palette.py"
BUILD_PY="$SCRIPT_DIR/scripts/build.py"

PREF_NAME="toolkit.legacyUserProfileCustomizations.stylesheets"
PREF_LINE="user_pref(\"$PREF_NAME\", true);"
OWN_ITEMS=(userChrome.css userContent.css palette.css icons.css icons zen-material.json)

# ---------------------------------------------------------------- helpers ---
info() { printf '%s\n' "$*"; }
warn() { printf 'warning: %s\n' "$*" >&2; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<'EOF'
zen-material installer

Usage:
  ./install.sh -p CHROME_DIR [options]
  ./install.sh --list-presets
  ./install.sh -p CHROME_DIR --uninstall

Required (except with --list-presets / --help):
  -p, --path DIR           Zen profile's chrome folder (see "Finding the path").
                           A profile folder (the one holding prefs.js) also works:
                           its chrome/ subfolder is used and created if missing.

Look:
  -i, --icons PACK         plumpy | md3 | solar | iconsax | zen      (default: plumpy)
                           "zen" keeps Zen's own icons (no icons/ folder is installed).
  -c, --color HEX          Seed colour as rrggbb or rgb WITHOUT '#' (e.g. 74358C;
                           an unquoted '#' breaks the shell command). Overrides the
                           preset's seed.
      --preset NAME        Start from a preset (see --list-presets)
                           (default: marble-yellow when no --color is given).
      --icon-color HEX     Tint icons this colour (default: the palette's text colour).
      --menu-opacity N     Glass menu opacity, 0-100                  (default: 74)
      --sidebar-opacity N  Floating sidebar opacity, 0-100            (default: 70)
      --frame-opacity N    Frame & docked sidebar opacity, 0-100      (default: 100)
      --radius NAME        compact | default | round                  (default: default)

Features (frame and transparent new tab are ON by default, the other two OFF):
      --no-frame               Do not draw the frame band around the page.
      --no-transparent-newtab  New tab / home page uses the solid page colour.
      --solid-menus            Opaque menus and panels instead of glass.
      --bold-menus             Bold (600) menu and panel text.

Actions:
      --list-presets       Print the available presets and exit.
      --enable-userchrome  Add user_pref("toolkit.legacyUserProfileCustomizations.stylesheets",
                           true) to <profile>/user.js if missing (Zen normally has it
                           enabled already).
      --dry-run            Build, show what would be written and backed up, change nothing.
      --uninstall          Remove the files listed in <chrome>/zen-material.json and
                           restore the newest backup (chrome.zen-material-backup-*) that holds
                           your own files (backups of an older zen-material install are skipped).
      --no-backup          Overwrite existing files without keeping a backup.
  -h, --help               Show this help.

Before overwriting, existing userChrome.css, userContent.css, palette.css, icons.css,
icons/ and zen-material.json are moved to
  <profile>/chrome.zen-material-backup-YYYYmmdd-HHMMSS/
Other files in your chrome folder are never touched.

Finding the path:
  1. In Zen, open  about:support
  2. Find the "Profile Directory" row and click "Open Directory" (or copy the path
     shown there).
  3. Append /chrome to that path. The folder is created if it does not exist yet.
  Typical places to look:
     ~/.config/zen/<random>.Default (twilight)/
     ~/.zen/<random>.Default (release)/
     ~/.var/app/app.zen_browser.zen/.zen/<random>.Default (release)/   (Flatpak)
  Paths with spaces or parentheses need quotes.

Examples:
  ./install.sh -p "$HOME/.config/zen/xxxx.Default (twilight)/chrome"
  ./install.sh -p "$HOME/.config/zen/xxxx.Default (twilight)/chrome" -i md3 -c 4a90d9
  ./install.sh -p "$HOME/.config/zen/xxxx.Default (twilight)" --preset marble-green --radius compact
  ./install.sh -p "$HOME/.config/zen/xxxx.Default (twilight)/chrome" --solid-menus --dry-run
  ./install.sh -p "$HOME/.config/zen/xxxx.Default (twilight)/chrome" --uninstall

Restart Zen after installing.
EOF
}

need_value() { # option, remaining arg count
  [[ "$2" -ge 2 ]] || die "option $1 needs a value (see --help)"
}

normalize_hex() { # prints '#rrggbb' or '#rgb', returns 1 if invalid
  local v="$1"
  [[ "$v" == \#* ]] || v="#$v"
  [[ "$v" =~ ^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$ ]] || return 1
  printf '%s' "$v"
}

check_percent() { # name value
  local name="$1" value="$2"
  [[ "$value" =~ ^[0-9]+(\.[0-9]+)?$ ]] || die "$name must be a number between 0 and 100, got '$value'"
  awk -v v="$value" 'BEGIN { exit !(v >= 0 && v <= 100) }' \
    || die "$name must be between 0 and 100, got '$value'"
}

# ----------------------------------------------------------------- options ---
CHROME_ARG=""
ICONS="plumpy"
SEED=""
PRESET=""
ICON_COLOR=""
MENU_OPACITY=""
SIDEBAR_OPACITY=""
FRAME_OPACITY=""
RADIUS=""
NO_FRAME=0
NO_NEWTAB=0
SOLID_MENUS=0
BOLD_MENUS=0
ENABLE_USERCHROME=0
DRY_RUN=0
UNINSTALL=0
NO_BACKUP=0
LIST_PRESETS=0
SHOW_HELP=0

# Split --opt=value into --opt value.
ARGS=()
for a in "$@"; do
  if [[ "$a" == --*=* ]]; then
    ARGS+=("${a%%=*}" "${a#*=}")
  else
    ARGS+=("$a")
  fi
done
set -- ${ARGS[@]+"${ARGS[@]}"}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -p|--path) need_value "$1" $#; CHROME_ARG="$2"; shift 2 ;;
    -i|--icons) need_value "$1" $#; ICONS="$2"; shift 2 ;;
    -c|--color|--colour) need_value "$1" $#; SEED="$2"; shift 2 ;;
    --preset) need_value "$1" $#; PRESET="$2"; shift 2 ;;
    --icon-color|--icon-colour) need_value "$1" $#; ICON_COLOR="$2"; shift 2 ;;
    --menu-opacity) need_value "$1" $#; MENU_OPACITY="$2"; shift 2 ;;
    --sidebar-opacity) need_value "$1" $#; SIDEBAR_OPACITY="$2"; shift 2 ;;
    --frame-opacity) need_value "$1" $#; FRAME_OPACITY="$2"; shift 2 ;;
    --radius) need_value "$1" $#; RADIUS="$2"; shift 2 ;;
    --no-frame) NO_FRAME=1; shift ;;
    --no-transparent-newtab) NO_NEWTAB=1; shift ;;
    --solid-menus) SOLID_MENUS=1; shift ;;
    --bold-menus) BOLD_MENUS=1; shift ;;
    --enable-userchrome) ENABLE_USERCHROME=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    --no-backup) NO_BACKUP=1; shift ;;
    --list-presets) LIST_PRESETS=1; shift ;;
    -h|--help) SHOW_HELP=1; shift ;;
    *) die "unknown option '$1' (see ./install.sh --help)" ;;
  esac
done

if [[ "$SHOW_HELP" -eq 1 ]]; then usage; exit 0; fi

command -v python3 >/dev/null 2>&1 || die "python3 is required but was not found in PATH"
[[ -f "$PALETTE_PY" && -f "$BUILD_PY" ]] || die "scripts/palette.py or scripts/build.py is missing next to install.sh"

if [[ "$LIST_PRESETS" -eq 1 ]]; then
  python3 "$PALETTE_PY" --list-presets
  exit 0
fi

# ------------------------------------------------------------- validation ---
[[ -n "$CHROME_ARG" ]] || die "no path given. Use -p DIR (the chrome folder of your Zen profile). Run ./install.sh --help to see how to find it."

case "$ICONS" in
  plumpy|md3|solar|iconsax|zen) ;;
  *) die "unknown icon pack '$ICONS' (choose: plumpy, md3, solar, iconsax, zen)" ;;
esac

if [[ -n "$SEED" ]]; then
  norm="$(normalize_hex "$SEED")" || die "invalid colour '$SEED': use rrggbb or rgb without '#', e.g. -c 4a90d9"
  SEED="$norm"
fi
if [[ -n "$ICON_COLOR" ]]; then
  norm="$(normalize_hex "$ICON_COLOR")" || die "invalid icon colour '$ICON_COLOR': use #rgb or #rrggbb"
  ICON_COLOR="$norm"
fi
[[ -z "$MENU_OPACITY" ]] || check_percent "--menu-opacity" "$MENU_OPACITY"
[[ -z "$SIDEBAR_OPACITY" ]] || check_percent "--sidebar-opacity" "$SIDEBAR_OPACITY"
[[ -z "$FRAME_OPACITY" ]] || check_percent "--frame-opacity" "$FRAME_OPACITY"
if [[ -n "$RADIUS" ]]; then
  case "$RADIUS" in
    compact|default|round) ;;
    *) die "unknown radius '$RADIUS' (choose: compact, default, round)" ;;
  esac
fi
if [[ -n "$PRESET" ]]; then
  preset_list="$(python3 "$PALETTE_PY" --list-presets)" || die "could not list presets"
  if ! printf '%s\n' "$preset_list" | awk '{print $1}' | grep -Fxq -- "$PRESET"; then
    die "unknown preset '$PRESET'. Available: $(printf '%s\n' "$preset_list" | awk '{print $1}' | paste -sd' ' -)"
  fi
fi

if [[ "$UNINSTALL" -eq 0 && "$ICONS" != "zen" ]]; then
  command -v magick >/dev/null 2>&1 || die "ImageMagick ('magick') is required to tint the icons. Install it (e.g. 'sudo pacman -S imagemagick' / 'sudo apt install imagemagick') or use -i zen."
fi

# ------------------------------------------------------- locate chrome dir ---
case "$CHROME_ARG" in
  "~") CHROME_ARG="$HOME" ;;
  "~/"*) CHROME_ARG="$HOME/${CHROME_ARG#\~/}" ;;
esac
while [[ "${#CHROME_ARG}" -gt 1 && "$CHROME_ARG" == */ ]]; do CHROME_ARG="${CHROME_ARG%/}"; done

if [[ ! -e "$CHROME_ARG" ]]; then
  parent_probe="$(dirname -- "$CHROME_ARG")"
  [[ -d "$parent_probe" ]] || die "path not found: $CHROME_ARG (run ./install.sh --help for how to find it; quote paths with spaces)"
fi

CREATE_CHROME=0
if [[ "$(basename -- "$CHROME_ARG")" == "chrome" ]]; then
  CHROME="$CHROME_ARG"
  PROFILE="$(dirname -- "$CHROME")"
  if [[ ! -d "$CHROME" ]]; then
    [[ -f "$PROFILE/prefs.js" ]] \
      || die "$CHROME does not exist and its parent has no prefs.js, so it does not look like a Zen profile. Check the path (about:support -> Profile Directory, then append /chrome)."
    CREATE_CHROME=1
  fi
elif [[ -d "$CHROME_ARG/chrome" ]]; then
  CHROME="$CHROME_ARG/chrome"
  PROFILE="$CHROME_ARG"
  info "Using the profile's chrome folder: $CHROME"
elif [[ -f "$CHROME_ARG/prefs.js" ]]; then
  CHROME="$CHROME_ARG/chrome"
  PROFILE="$CHROME_ARG"
  CREATE_CHROME=1
  info "$CHROME_ARG is a profile folder (it has prefs.js); using $CHROME"
else
  die "$CHROME_ARG is neither a chrome folder nor a Zen profile (no prefs.js). Open about:support in Zen, read 'Profile Directory', and use that path (or that path + /chrome)."
fi
BACKUP_PARENT="$(dirname -- "$CHROME")"

# ---------------------------------------------------------------- uninstall ---
newest_backup() {
  local d newest=""
  for d in "$BACKUP_PARENT"/chrome.zen-material-backup-*; do
    [[ -d "$d" ]] || continue
    # Backups that are themselves an older zen-material install are skipped: the
    # point of uninstalling is to get the user's own files back.
    [[ ! -e "$d/zen-material.json" ]] || continue
    if [[ -z "$newest" || "$d" > "$newest" ]]; then newest="$d"; fi
  done
  printf '%s' "$newest"
}

do_uninstall() {
  local manifest="$CHROME/zen-material.json"
  [[ -d "$CHROME" ]] || die "$CHROME does not exist, nothing to uninstall"
  [[ -f "$manifest" ]] || die "no zen-material.json in $CHROME: zen-material does not seem to be installed here"

  local files
  files="$(python3 - "$manifest" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
for f in data.get("files", []):
    parts = f.split("/")
    if not f or f.startswith("/") or ".." in parts:
        sys.stderr.write("skipping unsafe path in manifest: %r\n" % f)
        continue
    print(f)
PY
)" || die "could not read $manifest"

  local f removed=0
  local mode="Removing"
  [[ "$DRY_RUN" -eq 0 ]] || mode="Would remove"
  while IFS= read -r f; do
    [[ -n "$f" ]] || continue
    if [[ -e "$CHROME/$f" ]]; then
      info "$mode: $CHROME/$f"
      if [[ "$DRY_RUN" -eq 0 ]]; then rm -f -- "${CHROME:?}/${f:?}"; fi
      removed=$((removed + 1))
    fi
  done <<<"$files"
  if [[ "$DRY_RUN" -eq 0 && -d "$CHROME/icons" ]]; then
    rmdir "$CHROME/icons" 2>/dev/null || warn "$CHROME/icons still holds files that are not part of zen-material; left in place"
  fi
  info "$mode $removed file(s)."

  local backup item name renamed
  backup="$(newest_backup)"
  if [[ -n "$backup" ]]; then
    if [[ "$DRY_RUN" -eq 1 ]]; then
      info "Would restore the newest backup: $backup"
    else
      info "Restoring the newest backup: $backup"
      for item in "$backup"/* "$backup"/.[!.]*; do
        [[ -e "$item" ]] || continue
        name="$(basename -- "$item")"
        if [[ -e "$CHROME/$name" ]]; then
          warn "$CHROME/$name already exists, not restoring it from the backup"
        else
          cp -R -- "$item" "$CHROME/"
        fi
      done
      renamed="${backup/chrome.zen-material-backup-/chrome.zen-material-restored-}"
      mv -- "$backup" "$renamed"
      info "The backup folder was renamed to $renamed (kept, not deleted)."
    fi
  else
    info "No backup folder found; nothing to restore."
  fi
  if [[ "$DRY_RUN" -eq 1 ]]; then info "Dry run: nothing was changed."; else info "Uninstalled. Restart Zen to apply."; fi
}

if [[ "$UNINSTALL" -eq 1 ]]; then
  do_uninstall
  exit 0
fi

# -------------------------------------------------------------------- build ---
if command -v pgrep >/dev/null 2>&1; then
  if pgrep -x zen >/dev/null 2>&1 || pgrep -x zen-bin >/dev/null 2>&1 || pgrep -x zen-browser >/dev/null 2>&1; then
    warn "Zen appears to be running. Restart it after installing for the changes to show."
  fi
fi

STAGE="$(mktemp -d)"
cleanup() { if [[ -n "${STAGE:-}" ]]; then rm -rf -- "${STAGE:?}"; fi; }
trap cleanup EXIT

BUILD_ARGS=(--out "$STAGE" --icons "$ICONS")
[[ -z "$PRESET" ]] || BUILD_ARGS+=(--preset "$PRESET")
[[ -z "$SEED" ]] || BUILD_ARGS+=(--seed "$SEED")
[[ -z "$ICON_COLOR" ]] || BUILD_ARGS+=(--icon-color "$ICON_COLOR")
[[ -z "$MENU_OPACITY" ]] || BUILD_ARGS+=(--menu-opacity "$MENU_OPACITY")
[[ -z "$SIDEBAR_OPACITY" ]] || BUILD_ARGS+=(--sidebar-opacity "$SIDEBAR_OPACITY")
[[ -z "$FRAME_OPACITY" ]] || BUILD_ARGS+=(--frame-opacity "$FRAME_OPACITY")
[[ -z "$RADIUS" ]] || BUILD_ARGS+=(--radius "$RADIUS")
[[ "$NO_FRAME" -eq 0 ]] || BUILD_ARGS+=(--no-frame)
[[ "$NO_NEWTAB" -eq 0 ]] || BUILD_ARGS+=(--no-transparent-newtab)
[[ "$SOLID_MENUS" -eq 0 ]] || BUILD_ARGS+=(--solid-menus)
[[ "$BOLD_MENUS" -eq 0 ]] || BUILD_ARGS+=(--bold-menus)

info "Building zen-material (icons: $ICONS) ..."
python3 "$BUILD_PY" "${BUILD_ARGS[@]}" || die "build failed, nothing was changed in $CHROME"

SUMMARY="$(python3 - "$STAGE/zen-material.json" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
o = m["options"]
on = [k for k, v in o["features"].items() if v]
print("  icons:           %s" % o["icons"])
print("  preset:          %s" % (o["preset"] or "(none)"))
print("  seed colour:     %s" % o["seed"])
print("  icon colour:     %s" % o["icon_hex"])
print("  menu opacity:    %s    sidebar opacity: %s    frame opacity: %s" % (o["menu_opacity"], o["sidebar_opacity"], o["frame_opacity"]))
print("  radius:          %s" % o["radius"])
print("  features:        %s" % (", ".join(on) or "none"))
print("  files:           %d" % len(m["files"]))
PY
)"

# Items of ours already present in the chrome folder.
EXISTING=()
for item in "${OWN_ITEMS[@]}"; do
  if [[ -e "$CHROME/$item" ]]; then EXISTING+=("$item"); fi
done

BACKUP_DIR=""
if [[ "${#EXISTING[@]}" -gt 0 && "$NO_BACKUP" -eq 0 ]]; then
  BACKUP_DIR="$BACKUP_PARENT/chrome.zen-material-backup-$(date +%Y%m%d-%H%M%S)"
  n=1
  while [[ -e "$BACKUP_DIR" ]]; do
    BACKUP_DIR="$BACKUP_PARENT/chrome.zen-material-backup-$(date +%Y%m%d-%H%M%S)-$n"
    n=$((n + 1))
  done
fi

# ----------------------------------------------------------------- dry run ---
if [[ "$DRY_RUN" -eq 1 ]]; then
  info ""
  info "Dry run: nothing will be written to the profile."
  if [[ "$CREATE_CHROME" -eq 1 ]]; then info "Would create $CHROME"; fi
  if [[ -n "$BACKUP_DIR" ]]; then
    info "Would back up to $BACKUP_DIR :"
    for item in "${EXISTING[@]}"; do info "  $item"; done
  elif [[ "${#EXISTING[@]}" -gt 0 ]]; then
    info "Would overwrite without backup (--no-backup): ${EXISTING[*]}"
  fi
  info "Would write to $CHROME :"
  (cd "$STAGE" && find . -type f | sed 's|^\./||' | grep -v '^icons/' | sort | sed 's/^/  /')
  if [[ -d "$STAGE/icons" ]]; then
    info "  icons/ ($(find "$STAGE/icons" -type f | wc -l | tr -d ' ') PNG files)"
  fi
  if [[ "$ENABLE_USERCHROME" -eq 1 ]]; then
    info "Would ensure $PREF_LINE is in $PROFILE/user.js"
  fi
  info ""
  info "Settings:"
  info "$SUMMARY"
  exit 0
fi

# ------------------------------------------------------------------ install ---
if [[ "$CREATE_CHROME" -eq 1 ]]; then
  mkdir -p -- "$CHROME"
  info "Created $CHROME"
fi

if [[ -n "$BACKUP_DIR" ]]; then
  mkdir -p -- "$BACKUP_DIR"
  for item in "${EXISTING[@]}"; do
    mv -- "$CHROME/$item" "$BACKUP_DIR/$item"
  done
  info "Backed up existing files (${EXISTING[*]}) to:"
  info "  $BACKUP_DIR"
elif [[ "${#EXISTING[@]}" -gt 0 ]]; then
  # --no-backup: drop only what an earlier zen-material install listed, then overwrite.
  if [[ -f "$CHROME/zen-material.json" ]]; then
    while IFS= read -r f; do
      if [[ -n "$f" && ! -e "$STAGE/$f" ]]; then rm -f -- "${CHROME:?}/${f:?}"; fi
    done < <(python3 - "$CHROME/zen-material.json" <<'PY'
import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    data = {}
for f in data.get("files", []):
    if f and not f.startswith("/") and ".." not in f.split("/"):
        print(f)
PY
)
  fi
  info "No backup made (--no-backup); existing zen-material files are overwritten."
fi

cp -R -- "$STAGE"/. "$CHROME"/
info "Installed $(find "$STAGE" -type f | wc -l | tr -d ' ') files into:"
info "  $CHROME"

if [[ "$ENABLE_USERCHROME" -eq 1 ]]; then
  USER_JS="$PROFILE/user.js"
  if [[ -f "$USER_JS" ]] && grep -Eq "user_pref\(\"toolkit\.legacyUserProfileCustomizations\.stylesheets\",[[:space:]]*true" "$USER_JS"; then
    info "user.js already enables $PREF_NAME."
  else
    if [[ -s "$USER_JS" && -n "$(tail -c1 "$USER_JS")" ]]; then printf '\n' >>"$USER_JS"; fi
    printf '%s\n' "$PREF_LINE" >>"$USER_JS"
    info "Added $PREF_LINE to $USER_JS"
  fi
  info "Note: Zen usually has this pref enabled already; it is only needed if nothing changes after a restart."
fi

info ""
info "Summary:"
info "$SUMMARY"
info ""
info "Restart Zen to apply."
