# Icon packs

Four interchangeable icon packs. Each lives in its own folder, has the same 104 PNG
file names, and is stored WHITE (`#FFFFFF`) with the original alpha, so every PNG is
an alpha mask. `install.sh` tints the chosen pack to the theme's icon colour
(`--zm-icon`) at install time.

| Folder | Pack | Author credits | Upstream |
|---|---|---|---|
| `plumpy/` | Rosiecord Plumpy | Rosie, samara and Rairof; based on Icons8 Plumpy | <https://github.com/Rairof/discord-iconpacks>, <https://icons8.com/icons/plumpy> |
| `md3/` | MD3 (Rounded) | panniku; based on Google Material Symbols | <https://codeberg.org/panbread/iconpackrepo>, <https://fonts.google.com/icons/> |
| `solar/` | Solar | mudrhiod; based on the Solar icon set | <https://github.com/mudrhiod/discord-iconpacks>, <https://www.figma.com/community/file/1166831539721848736/> |
| `iconsax/` | Rosiecord Iconsax | Rosie and Flower :3; based on Iconsax | <https://github.com/mudrhiod/discord-iconpacks>, <https://iconsax.io/> |

Each pack folder has a `README.md` (credits and a file -> source table) and, where
icons were drawn for this theme, a `drawn/` folder with the SVG sources (black).

## File-name scheme

All packs share the same 104 names, for example `new-tab.png`, `back.png`,
`reload.png`, `settings.png`, `chevron-right.png`. The names describe the meaning,
not the source icon. Which menu item or button uses which file is defined in
`tools/gen_icons_css.py` (MENU and BUTTONS tables). Compare name lists with
`diff <(ls plumpy/*.png | xargs -n1 basename) <(ls md3/*.png | xargs -n1 basename)`.

## Adding a new pack

1. Create `src/icons/<pack>/` and add a PNG for every one of the 104 names (square,
   48 px or bigger).
2. Icons must be WHITE with the shape in the alpha channel. Convert a coloured or
   black icon with:
   `magick in.png -alpha on \( +clone -alpha extract \) \( +clone -fill '#FFFFFF' -colorize 100 \) -delete 0 +swap -compose CopyOpacity -composite PNG32:out.png`
3. Put SVG sources of any hand-drawn icons in `<pack>/drawn/` (black in the SVG).
4. Write `<pack>/README.md` with credits and a file -> source table.

## icons.css

`tools/gen_icons_css.py` generates `src/chrome/icons.css`, which points menu items and
buttons at `icons/<name>.png`. Run `python3 tools/gen_icons_css.py [--out PATH]`
after changing the mapping.
