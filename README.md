# Cursed Kitties

Cat-themed cursed possessions for Phasmophobia.

Cursed Kitties turns the cursed possessions of Phasmophobia into cats. Every tarot card gets a cat scene, the Ouija board gets a cat face planchette, the summoning circle becomes a paw and moon ritual, and the mirror, voodoo doll, monkey paw and music box are repainted in matching styles. When the mirror breaks, the cracks glow in the shape of a paw print.

![Cover](docs/cover.jpg)

## Features

- All 10 tarot cards redrawn with cats, plus new card backs.
- Three versions to choose from: Standard, Unique Costumes (cats dressed up as a magical girl, a forest sage, a DJ, a ninja, a superhero and more), and New Year Costumes (Santa and elf hats, antlers, garlands, snow, reindeer, penguins and a snowman).
- Four art styles: Kraft & Silhouettes, Pastel Stained Glass, Manga Halftone, Dark Art Nouveau.
- One style for everything or a separate style for each item.
- Ouija board, planchette, broken Ouija board and summoning circle.
- Mirror with a paw print crack effect, voodoo doll, monkey paw and music box.
- Automatic backup and one-click restore of the original files.
- Reinstalling to switch styles always starts from the original textures.

## Installation

1. Download `cat_mod_phasmophobia.zip` from the [Releases](../../releases) page.
2. Close Phasmophobia.
3. Extract the archive to any folder (not into the game folder).
4. Run `install.bat`, press `1` (Install) and choose the version (Standard, Unique Costumes, or New Year Costumes) and styles with number keys.
5. Launch the game.

The release archive contains a portable Python runtime, so nothing else needs to be installed. The game folder is detected automatically through Steam. If it is not found:

```
runtime\python.exe catmod.py apply --game "D:\SteamLibrary\steamapps\common\Phasmophobia\Phasmophobia_Data"
```

**Uninstall:** run `install.bat` and press `2`, or use "Verify integrity of game files" in Steam.

**After a game update:** the update restores the original files, so install the mod again.

## Requirements

- Windows 10 or 11.
- Steam version of Phasmophobia.
- About 600 MB of free disk space for backups of the original game files.

## Reporting bugs

Please open an issue on the [Issues](../../issues) page and include:

- the mod version and the date of the last game update;
- the selected options (Standard, Unique Costumes, or New Year Costumes; styles);
- the `catmod.log` file from the mod folder;
- in-game screenshots if the problem is visual.

## Notes

- The mod is client-side only: other players see the original items.
- Phasmophobia does not officially support mods, so playing in private lobbies is recommended.
- For 3D items only the surface colours change, the shapes stay the same.

## Command line

| Command | Purpose |
| --- | --- |
| `catmod.py apply` | Install. Options: `--edition classic\|costume\|newyear`, `--season regular\|newyear`, `--deck classic\|costume`, `--style A-D`, `--item-style ITEM=STYLE` (items: tarot, ouija, summon, mirror, voodoo, paw, music) |
| `catmod.py restore` | Restore the original game files from the backup |
| `catmod.py scan` | Export candidate game textures and a report to the `scan` folder |
| `catmod.py preview` | Build previews of the modded textures from the `scan` folder without touching the game |

## Project layout

| Path | Contents |
| --- | --- |
| `catmod.py` | Installer: reads Unity asset files, composes the textures and writes them back |
| `mapping.json` | Which image goes to which game texture, with positions and rotations |
| `textures/` | Mod artwork: cards, card backs, Ouija faces, planchettes, summoning circles, 3D item colour fields and overlays |
| `tools/` | Generators for the artwork (`game_assets.py`) and the mapping (`make_mapping.py`) |
| `install.bat` | Launcher: uses the bundled runtime, or a local Python with `requirements.txt` when run from a clone |

Running from a clone without the release archive requires Python 3.10 or newer; `install.bat` creates a virtual environment and installs `requirements.txt` automatically.

Russian version of the user guide: [README.ru.md](README.ru.md).
