# Zen Material

A Material-You / GNOME-Marble-inspired theme for the [Zen browser](https://zen-browser.app/). The whole look comes from one colour: pick a seed and the installer generates a dark tonal palette, tints the icons to match and writes plain `userChrome.css` / `userContent.css` files into your profile.

![Zen Material: default Marble yellow with Plumpy icons](docs/previews/hero.png)

## Previews

### Around the browser
Default look: `--preset marble-yellow -i plumpy`.

| Right-click menu | Settings (`about:preferences`) |
|:---:|:---:|
| <img src="docs/previews/context-menu.png" width="300"> | <img src="docs/previews/settings.png" width="520"> |
| **Zen settings window** | **Library panel** |
| <img src="docs/previews/settings-window.png" width="420"> | <img src="docs/previews/library.png" width="520"> |

### Colours and icon packs
Each shot is one install command. `-c` takes any hex, written without the `#`.

| | |
|:---:|:---:|
| <img src="docs/previews/blue-md3.png" width="420"><br>`--preset marble-blue -i md3` | <img src="docs/previews/green-solar.png" width="420"><br>`--preset marble-green -i solar` |
| <img src="docs/previews/pink-iconsax.png" width="420"><br>`--preset marble-pink -i iconsax` | <img src="docs/previews/purple-plumpy.png" width="420"><br>`--preset marble-purple -i plumpy` |
| <img src="docs/previews/mono-md3.png" width="420"><br>`--preset mono -i md3` | <img src="docs/previews/custom-74358c.png" width="420"><br>`-c 74358C -i solar` (custom colour) |

### Icon packs side by side
The same tab menu with `--preset marble-yellow` and each `-i` value.

| `plumpy` | `md3` | `solar` | `iconsax` | `zen` |
|:---:|:---:|:---:|:---:|:---:|
| <img src="docs/previews/icons-plumpy.png" width="170"> | <img src="docs/previews/icons-md3.png" width="170"> | <img src="docs/previews/icons-solar.png" width="170"> | <img src="docs/previews/icons-iconsax.png" width="170"> | <img src="docs/previews/icons-zen.png" width="170"> |

### Options
| `--radius compact` | `--radius round` | `--solid-menus` |
|:---:|:---:|:---:|
| <img src="docs/previews/radius-compact.png" width="240"> | <img src="docs/previews/radius-round.png" width="240"> | <img src="docs/previews/menus-solid.png" width="300"> |

| Frame on (default) | `--no-frame` |
|:---:|:---:|
| <img src="docs/previews/frame-on.png" width="420"> | <img src="docs/previews/frame-off.png" width="420"> |

## Features

- Glass menus: translucent, softly rounded popups and context menus with a thin edge (or opaque, with `--solid-menus`).
- Floating sidebar styling: glass sidebar, rounded tabs and tiles, tonal fills and a solid accent for the selected state.
- Themed `about:` pages and the settings window: Settings, Add-ons, `about:config`, `about:support` and the new tab / home page share the same palette, cards and icons.
- Four icon packs (Plumpy, MD3, Solar, Iconsax), each tinted to the palette, or keep Zen's own icons.
- Palette from one colour: `--color 4a90d9` or a preset such as `marble-green`. Opacity and corner radius are adjustable.
- Optional parts: frame band around the page, transparent new tab, solid menus, bold menu text.

## Requirements

- Linux desktop (the installer is a bash script).
- Zen browser.
- Python 3 (standard library only).
- ImageMagick (`magick` command), used to tint icons. Not needed with `--icons zen`.
- `toolkit.legacyUserProfileCustomizations.stylesheets` must be `true` in Zen (needed for any userChrome.css). Zen normally has it on already. If it is not, run the installer with `--enable-userchrome` or set it in `about:config`.

## Install

1. Find your profile's `chrome` folder. In Zen open `about:support`, find the **Profile Directory** row and click **Open Directory** (or copy the path shown). Append `/chrome` to it. The folder does not have to exist yet.
   Places to look if you prefer the file manager: `~/.config/zen/`, `~/.zen/`, and for the Flatpak build `~/.var/app/app.zen_browser.zen/.zen/`. The profile folder is the one with `prefs.js` in it.
2. Run the installer, quoting the path (profile paths often contain spaces and parentheses):

```sh
git clone <this repo> zen-material && cd zen-material
./install.sh -p "$HOME/.config/zen/xxxx.Default (twilight)/chrome"
```

3. Restart Zen.

You can also pass the profile folder itself (the one with `prefs.js`); `chrome/` inside it is used and created if missing. Existing files that would be overwritten are moved to `<profile>/chrome.zen-material-backup-<date>-<time>/` first (see `--no-backup`). Other files in your chrome folder are never touched.

## Options

`-p/--path` is required except with `--list-presets` and `--help`. Options also accept the `--flag=value` form.

| Flag | Values | Default | What it does |
|---|---|---|---|
| `-p`, `--path DIR` | chrome folder or profile folder | (required) | Where to install. |
| `-i`, `--icons PACK` | `plumpy`, `md3`, `solar`, `iconsax`, `zen` | `plumpy` | Icon pack. `zen` keeps Zen's own icons (no `icons/` folder, no icon rules). |
| `-c`, `--color HEX` | `rrggbb` or `rgb`, written **without** the `#` (e.g. `74358C`) | from preset | Seed colour; overrides the preset's seed. |
| `--preset NAME` | see the presets table | `marble-yellow` | Start from a preset. |
| `--icon-color HEX` | `rrggbb` or `rgb`, without the `#` | palette text colour | Tint colour for the icons. |
| `--menu-opacity N` | 0-100 | 74 | Opacity of glass menus. |
| `--sidebar-opacity N` | 0-100 | 70 | Opacity of the floating sidebar glass. |
| `--frame-opacity N` | 0-100 | 100 | Opacity of the outer frame band and docked (non-compact) sidebar. |
| `--radius NAME` | `compact`, `default`, `round` | `default` | Corner radius set. |
| `--no-frame` | flag | frame on | Do not draw the frame band around the page. |
| `--no-transparent-newtab` | flag | transparent on | New tab / home page uses the solid page colour instead of see-through. |
| `--solid-menus` | flag | off | Opaque menus and panels instead of glass. |
| `--bold-menus` | flag | off | Bold (600) text in menus and panels. |
| `--list-presets` | flag | | Print the presets and exit. |
| `--enable-userchrome` | flag | off | Add the stylesheets pref to `<profile>/user.js` if it is missing. |
| `--dry-run` | flag | off | Build in a temp folder and show what would be written and backed up; changes nothing. |
| `--uninstall` | flag | off | Remove the installed files and restore the newest backup of your own files. |
| `--no-backup` | flag | backup on | Overwrite without keeping a backup. |
| `-h`, `--help` | flag | | Full usage. |

> **Write colours without the `#`.** In a shell, an unquoted `#` breaks the command: bash treats `#74358C` as a comment (so `-c` gets no value) and zsh may answer `bad pattern`. `-c 74358C` always works; if you really want the `#`, quote it: `-c '#74358C'`.

## Presets

A preset is a JSON file in `src/presets/`. Explicit flags win over the preset.

| Name | Seed | Description |
|---|---|---|
| `marble-blue` | `#548dd4` | Soft sky-blue accent with blue-tinted dark surfaces. |
| `marble-gray` | `#9196a1` | Cool slate-gray accent; surfaces almost neutral. |
| `marble-green` | `#46b96c` | Muted leaf-green accent with green-tinted dark surfaces. |
| `marble-pink` | `#d3699e` | Dusty rose-pink accent with pink-tinted dark surfaces. |
| `marble-purple` | `#966ecf` | Lavender-purple accent with violet-tinted dark surfaces. |
| `marble-red` | `#d65651` | Warm coral-red accent with red-tinted dark surfaces. |
| `marble-yellow` | `#d7a542` | Default. Warm amber accent, the hand-made Marble-yellow look. |
| `mono` | `#a8a8a8` | Neutral gray UI: zero-chroma surfaces, light gray accent, no hue anywhere. |

## Examples

```sh
CHROME="$HOME/.config/zen/xxxx.Default (twilight)/chrome"

./install.sh -p "$CHROME" -c 4a90d9                     # custom colour
./install.sh -p "$CHROME" --preset marble-green            # a preset
./install.sh -p "$CHROME" -i md3                           # another icon pack
./install.sh -p "$CHROME" -i zen                           # keep Zen's own icons
./install.sh -p "$CHROME" --radius compact                 # tighter corners
./install.sh -p "$CHROME" --solid-menus --bold-menus       # opaque menus, bold text
./install.sh -p "$CHROME" --icon-color ffffff --menu-opacity 85
./install.sh -p "$CHROME" --solid-menus --dry-run          # preview, writes nothing
./install.sh -p "$CHROME" --uninstall                      # remove it again
```

## Updating / re-running

Run `install.sh` again with the options you want; it rebuilds everything. The previous versions of userChrome.css, userContent.css, palette.css, icons.css, `icons/` and `zen-material.json` are moved to a new `chrome.zen-material-backup-*` folder next to your `chrome/` folder. Delete old backup folders whenever you like. Options are not remembered: pass them every time (the chosen ones are listed at the top of the generated `palette.css` and in `zen-material.json`). Restart Zen afterwards.

## Uninstall

```sh
./install.sh -p "$CHROME" --uninstall
```

This removes the files listed in `<chrome>/zen-material.json` and restores the newest backup that contains your own files (backups of an older zen-material install are skipped). The restored backup folder is renamed to `chrome.zen-material-restored-*`, never deleted. `--uninstall --dry-run` shows what would happen. Restart Zen afterwards.

## Troubleshooting

- **Nothing changes**: restart Zen completely. Check that `toolkit.legacyUserProfileCustomizations.stylesheets` is `true` in `about:config` (or run the installer with `--enable-userchrome`). Make sure the files are in the `chrome` folder of the profile shown in `about:support`, not another profile.
- **Icons missing**: ImageMagick (`magick`) must be installed so the installer can tint them; without it the build stops with an error. Install it (`sudo pacman -S imagemagick`, `sudo apt install imagemagick`, ...) or use `-i zen`.
- **"path not found" or errors with the path**: paths with spaces or parentheses need quotes, for example `-p "$HOME/.config/zen/xxxx.Default (twilight)/chrome"`.
- **"does not look like a Zen profile"**: the installer only creates `chrome/` when the parent folder contains `prefs.js`. Use the path from `about:support`.
- **Zen is running during install**: the installer warns; the changes appear after a restart.

## Project layout

```
zen-material/
├── install.sh              installer: validates options, builds into a temp dir, backs up, copies, uninstalls
├── README.md
├── docs/
│   ├── CONTRACT.md         interface between palette, templates, icon packs and the build
│   └── previews/           screenshots used in this README
├── scripts/
│   ├── build.py            builds palette.css, userChrome.css, userContent.css, tinted icons, manifest
│   └── palette.py          one seed colour -> --zm-* palette (OKLab); also --preview and --check
├── src/
│   ├── chrome/
│   │   ├── userChrome.css  browser UI template
│   │   ├── userContent.css about: pages, settings, new tab template
│   │   ├── icons.css       menu/button -> icons/<name>.png mapping (shared by all packs)
│   │   └── features/       optional parts appended by build.py (frame, transparent-newtab, solid-menus, bold-menus)
│   ├── icons/              plumpy/, md3/, solar/, iconsax/ (104 white PNGs each) + README.md with credits
│   └── presets/            preset JSON files (name, description, seed, optional overrides)
└── tools/
    └── gen_icons_css.py    regenerates src/chrome/icons.css from its menu/button tables
```

## Customising further

- **Presets**: copy a file in `src/presets/` and edit it. Keys: `name`, `description`, `seed`, and optionally `menu_opacity`, `sidebar_opacity`, `frame_opacity`, `radius`, `icon_color` and `overrides` (a map of `"--zm-variable": "css value"` that replaces generated palette values). Then `./install.sh -p "$CHROME" --preset my-preset`.
- **Palette**: `python3 scripts/palette.py --seed 4a90d9 --preview` shows the colours and text contrast; `python3 scripts/palette.py --check` verifies the Marble calibration and contrast for all presets; `--json` prints the values.
- **Build by hand**: `python3 scripts/build.py --out /tmp/stage -i md3 --seed 4a90d9` builds the same files `install.sh` copies into your profile.
- **Icons**: after changing which icon a menu item or button uses, run `python3 tools/gen_icons_css.py` to regenerate `src/chrome/icons.css`. To add a pack, see `src/icons/README.md`.
- **CSS**: edit the templates in `src/chrome/` and re-run the installer. Do not edit the installed files; they are overwritten on the next run.

## Credits

Icon packs (see `src/icons/README.md` and each pack's own README for the file-by-file sources):

| Pack | Authors | Upstream |
|---|---|---|
| Plumpy (Rosiecord Plumpy) | Rosie, samara and Rairof; based on Icons8 Plumpy | <https://github.com/Rairof/discord-iconpacks>, <https://icons8.com/icons/plumpy> |
| MD3 (Rounded) | panniku; based on Google Material Symbols | <https://codeberg.org/panbread/iconpackrepo>, <https://fonts.google.com/icons/> |
| Solar | mudrhiod; based on the Solar icon set | <https://github.com/mudrhiod/discord-iconpacks>, <https://www.figma.com/community/file/1166831539721848736/> |
| Iconsax (Rosiecord Iconsax) | Rosie and Flower :3; based on Iconsax | <https://github.com/mudrhiod/discord-iconpacks>, <https://iconsax.io/> |

Look and feel inspired by the GNOME Shell theme Marble (the Marble-yellow-dark variant) and by Material You tonal palettes. Built for the [Zen browser](https://zen-browser.app/), which is based on Firefox.

## License

The theme code (CSS templates, scripts, installer) is licensed under the [GNU GPL v3](LICENSE).

The icons in `src/icons/` are not covered by that licence. They come from the icon packs credited above (Rosiecord Plumpy, based on Icons8 Plumpy; MD3, based on Google Material Symbols; Solar; Rosiecord Iconsax, based on Iconsax) and remain under their authors' terms. See [`src/icons/README.md`](src/icons/README.md) for sources.
