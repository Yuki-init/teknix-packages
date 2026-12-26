# TekNix packages

Recipes (PKGBUILDs) for the packages TekNix builds itself: patched or device-tuned builds of software that is missing
from the Arch Linux ARM repos or doesn't work there as packaged, plus TekNix's own packages. The TekNix image builder
(the `teknix` repo) installs the newest build of each with `pacman -U`, as each layer's `local-packages.txt` lists.

| Recipe | Package | What it is |
|---|---|---|
| `es-de-rp4` | emulationstation-de | ES-DE frontend, GL ES renderer |
| `freeimage` | freeimage | Image library for ES-DE |
| `gamescope-rp4` | gamescope | Gamescope, patched for the RP4 Pro |
| `mangohud-rp4` | mangohud | Performance overlay |
| `fex-emu-rp4` | fex-emu-rp4 | FEX, x86 emulation for PC games |
| `proton-ge-rp4` | proton-ge-rp4 | Proton GE for FEX |
| `pegasus-frontend` | pegasus-frontend | Pegasus frontend (Qt 5) |
| `pegasus-themes` | pegasus-themes | Pegasus themes: gameOS, Sleipnir, shinretro, Library, Flixnet |
| `skyscraper` | skyscraper | Skyscraper game scraper (artwork for ES-DE and Pegasus, teknix-scrape) |
| `wvkbd` | wvkbd | On-screen keyboard |
| `teknix-branding` | teknix-branding | TekNix names, logos and wallpapers |
| `simplemenu` | simplemenu | SimpleMenu, a minimal SDL launcher (pc target: 640x480, aspect fit, theme scale, stays open while a game runs) |
| `teknix-frontend-common`, `-simplemenu`, `-retroarch`, `-yukilaunch` | teknix-frontends | TekNix's frontend wrappers: game lists from the ES-DE setup (ES-DE's system files included), SimpleMenu (gamepad, themes), RetroArch's menu and YukiLaunch as frontends |
| `yukilaunch` | yukilaunch | [YukiLaunch](https://github.com/Yuki-init/YukiLaunch), a Qt 6 Quick launcher for handhelds that reads ES-DE's data |
| `teknix-portmaster` | teknix-portmaster | PortMaster's TekNix glue: installs PortMaster on first start, runs it and its ports without root (squashfuse), /roms link, the ports' runtime libraries as dependencies |

## Building

```
./build.sh <recipe> [packages from out/ to install first]     e.g.  ./build.sh es-de-rp4 freeimage
```

Builds run with makepkg in the Arch Linux ARM build container (`TEKNIX_TOOLCHAIN`, default: the RP4 project's
container) through systemd-nspawn, so they need sudo. Packages go to `out/`, logs to `log/`. Both are left out of git.
The TekNix image builder finds the packages through `TEKNIX_PACKAGES`, default `../teknix-packages/out`.

## Licence

The recipes (PKGBUILDs, build.sh, and TekNix's own files such as the teknix-frontends scripts) are GPL-2.0-or-later:
see [COPYING](COPYING). Patches to other projects take that project's licence (e.g. SimpleMenu's are GPL-3.0, as
SimpleMenu is), and each package's `license=` names what it builds. `freeimage` is Arch's recipe, under its own
REUSE notice.
