# zen-material: internal contract

This is the interface between `scripts/palette.py`, the CSS templates in `src/chrome/`, the icon packs in `src/icons/`, and `scripts/build.py` / `install.sh`. Keep it in sync when any of them changes.

Reference implementation: `../material/` (hand-made Marble-yellow theme with Plumpy icons). The default build must look the same as it.

## 1. Palette variables (`palette.css`)

`palette.py` writes ONE file, `palette.css`, holding a single `:root { ... }` block. Both `userChrome.css` and `userContent.css` load it as their first line: `@import url("palette.css");`.

The prefix is `--zm-`. userContent applies to every website, so the prefix must not collide with anything.

The table maps each variable to today's Marble literal. With the default seed `#d7a542`, palette.py must reproduce these values (ΔE OK < 3).

| Variable | Marble value today | Used for |
|---|---|---|
| `--zm-seed` | `rgb(215,165,66)` | the input colour |
| `--zm-text` | `rgb(251,245,234)` | text, icons |
| `--zm-text-muted` | `rgba(251,245,234,.67)` | descriptions, shortcuts |
| `--zm-text-disabled` | `rgba(251,245,234,.38)` | disabled items |
| `--zm-page` | `rgb(29,25,17)` | frame around browser, about: page bg, settings-window main bg |
| `--zm-frame` | = `--zm-page` | frame band & docked sidebar (alpha = `--frame-opacity`, default 100) |
| `--zm-sidebar-solid` | `rgb(24,21,14)` | settings-window sidebar |
| `--zm-card` | `rgb(38,33,23)` | about: cards, settings cards |
| `--zm-card-hover` | `rgb(46,40,29)` | card hover, table header |
| `--zm-surface-opaque` | `rgb(32,28,19)` | solid popups (3-dot menu, site panel, extensions) |
| `--zm-surface` | `rgba(32,28,19,.74)` | glass menus (alpha = `--menu-opacity`) |
| `--zm-surface-sidebar` | `rgba(32,28,19,.70)` | floating sidebar glass (alpha = `--sidebar-opacity`) |
| `--zm-surface-solid` | `rgba(29,25,17,.94)` | dialogs, tooltips |
| `--zm-fill` | `rgba(253,229,180,.08)` | tonal buttons/tiles |
| `--zm-fill-hover` | `rgba(232,222,201,.13)` | tonal hover |
| `--zm-fill-edge` | `rgba(255,255,255,.03)` | hairline inset on fills |
| `--zm-edge` | `rgba(255,255,255,.07)` (chrome) / `.08` (about) | thin outer edges, unify to one value |
| `--zm-edge-strong` | `rgba(255,255,255,.16)` | input borders |
| `--zm-edge-hover` | `rgba(255,255,255,.26)` | interactive border hover |
| `--zm-separator` | `rgba(255,255,255,.10)` | dividers |
| `--zm-accent` | `rgb(94,76,38)` | "on" fills: selected tab, primary buttons |
| `--zm-accent-hover` | `rgb(104,82,36)` | hover of the above |
| `--zm-accent-bright` | `rgb(215,165,66)` | focus rings, toggles, links, markers |
| `--zm-accent-bright-hover` | `rgb(230,182,88)` | |
| `--zm-accent-bright-active` | `rgb(195,148,55)` | |
| `--zm-accent-light` | `rgb(240,205,135)` | key-art gradient top |
| `--zm-link-hover` | `rgb(235,190,100)` | |
| `--zm-link-active` | `rgb(200,150,55)` | |
| `--zm-essential-selected` | `rgba(62,54,40,.92)` | selected Essential inner layer |
| `--zm-essential-selected-hover` | `rgba(72,63,46,.92)` | |
| `--zm-backdrop` | `rgba(0,0,0,.45)` | dialog backdrops |
| `--zm-icon` | = `--zm-text` | icon tint (build.py uses its hex to tint PNGs) |

Shape variables are also written by palette.py, from `--radius compact|default|round`. `default` is today's values:

| Variable | compact | default | round |
|---|---|---|---|
| `--zm-radius-menu` | 12px | 20px | 24px |
| `--zm-radius-item` | 8px | 12px | 16px |
| `--zm-radius-sidebar` | 16px | 24px | 28px |
| `--zm-radius-tab` | 10px | 14px | 18px |
| `--zm-radius-tile` | 10px | 14px | 18px |
| `--zm-radius-field` | 10px | 13px | 18px |
| `--zm-radius-frame` | 12px | 20px | 24px |
| `--zm-radius-pill` | 99px | 99px | 99px |

palette.py also writes `--zm-icon-size: 16px`. Any other `--m-*` variable used today becomes the matching `--zm-*` (e.g. `--m-fill-edge` → `--zm-fill-edge`).

**Allowed literals in templates:** `transparent`, `currentColor`, `none`, and black shadow/backdrop colours (`rgba(0,0,0,a)`). Every other colour must be a `--zm-*` variable, or `color-mix()` of `--zm-*` variables with `transparent`.

## 2. Template files (`src/chrome/`)

- `userChrome.css`: starts with `@import url("palette.css");` then `@import url("icons.css");`.
- `userContent.css`: starts with `@import url("palette.css");`. The newtab block's own duplicate palette is removed.
- `icons.css`: the pack-independent icon mapping (all packs use identical file names under `icons/`).
- `features/<name>.chrome.css` / `features/<name>.content.css`: optional parts, which build.py APPENDS to the end of the matching file when the feature is on. Features:

| Feature | Default | install.sh flag | Contents |
|---|---|---|---|
| `frame` | on | `--no-frame` | frame band around the page, `#zen-appcontent-wrapper` clip, pinned-sidebar frame bg |
| `transparent-newtab` | on | `--no-transparent-newtab` | newtab/home transparent backgrounds (off = newtab uses `--zm-page`) |
| `solid-menus` | off | `--solid-menus` | all menus/panels use `--zm-surface-opaque` instead of glass |
| `bold-menus` | off | `--bold-menus` | menu/panel text font-weight 600 |

## 3. Build markers and placeholders

- Icon-dependent CSS (any rule that references `icons/*.png`) in userChrome.css / userContent.css sits between the lines `/* @icons-begin */` and `/* @icons-end */`. With `-i zen` (keep Zen's icons), build.py deletes those regions and drops the `@import url("icons.css");` line.
- `{{PENCIL_DATA_URI}}` in userContent.css: build.py replaces it with `data:image/png;base64,...` of the tinted `icons/rename.png` resized to 40×40.

## 4. Icon packs (`src/icons/<pack>/`)

Packs: `plumpy`, `md3`, `solar`, `iconsax`. Each pack has:
- the same 104 file names;
- WHITE icons (`#FFFFFF`) with the original alpha kept, so build.py tints them to `--zm-icon` with `magick ... -fill <hex> -colorize 100` while keeping alpha;
- a `drawn/` folder (SVG sources of hand-drawn icons, black in the SVG) and a `README.md` (credits, file → source table).
