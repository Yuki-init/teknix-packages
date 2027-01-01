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
| `proton-ge-rp4` | proton-ge-rp4 | GE-Proton, arm64 build (Windows games) |
| `heroic` | heroic-games-launcher-bin | Heroic Games Launcher (GOG, Epic, Amazon), upstream's arm64 build repackaged |
| `pegasus-frontend` | pegasus-frontend | Pegasus frontend (Qt 5) |
| `pegasus-themes` | pegasus-themes | Pegasus themes: gameOS, Sleipnir, shinretro, Library, Flixnet |
| `skyscraper` | skyscraper | Skyscraper game scraper (artwork for ES-DE and Pegasus, teknix-scrape) |
| `wvkbd` | wvkbd | On-screen keyboard |
| `teknix-branding` | teknix-branding | TekNix names, logos and wallpapers |
| `simplemenu` | simplemenu | SimpleMenu, a minimal SDL launcher (pc target: 640x480, aspect fit, theme scale, stays open while a game runs) |
| `teknix-frontend-common`, `-simplemenu`, `-retroarch`, `-yukilaunch` | teknix-frontends | TekNix's frontend wrappers: game lists from the ES-DE setup (ES-DE's system files included), SimpleMenu (gamepad, themes), RetroArch's menu and YukiLaunch as frontends |
| `yukilaunch` | yukilaunch | [YukiLaunch](https://github.com/Yuki-init/YukiLaunch), a Qt 6 Quick launcher for handhelds that reads ES-DE's data |
| `yukilaunch-themes` | yukilaunch-themes | YukiLaunch's colour themes: no compiling, so a theme change builds in seconds |
| `teknix-system` | teknix-system-rp4pro, -rgds, -anbernic-h700 | TekNix's own scripts, services and settings, one package per board, from the teknix repo |
| `libretro-buildbot` | libretro-*-buildbot | RetroArch cores as libretro's buildbot builds them, where the repos have none or theirs fails |
| `teknix-portmaster` | teknix-portmaster | PortMaster's TekNix glue: installs PortMaster on first start, runs it and its ports without root (squashfuse), /roms link, the ports' runtime libraries as dependencies |

## Building

```
./build.sh <recipe> [packages from out/ to install first]     e.g.  ./build.sh es-de-rp4 freeimage
```

Builds run with makepkg in the Arch Linux ARM build container (`TEKNIX_TOOLCHAIN`, default: the RP4 project's
container) through systemd-nspawn, so they need sudo; `./build.sh -r <recipe>` builds the ones that compile nothing without it. Packages go to `out/`, logs to `log/`. Both are left out of git.
The TekNix image builder finds the packages through `TEKNIX_PACKAGES`, default `../teknix-packages/out`.

## The [teknix] repo

`repo.sh` makes TekNix's pacman repo from the newest builds of the packages `repo.txt` names, signs them and puts
them up as the files of this repo's GitHub release `repo-aarch64`, which TekNix devices use as
`Server = https://github.com/Yuki-init/teknix-packages/releases/download/repo-aarch64`. It holds everything TekNix adds to a device
(PortMaster itself excepted), and `repo.sh` stops if a package the images install is missing from `repo.txt`.

```
./repo.sh key       once: makes the signing key and writes its public half to ../teknix/keys/ (commit it there)
./repo.sh build     signs and makes the database in out/repo/
./repo.sh publish   build, then upload (gh)
```

The signing key lives in `TEKNIX_GNUPG` (default `../teknix-signing`, outside every git repo): back it up, and never
commit it.

## Licence

The recipes (PKGBUILDs, build.sh, and TekNix's own files such as the teknix-frontends scripts) are GPL-2.0-or-later:
see [COPYING](COPYING). Patches to other projects take that project's licence (e.g. SimpleMenu's are GPL-3.0, as
SimpleMenu is), and each package's `license=` names what it builds. `freeimage` is Arch's recipe, under its own
REUSE notice.
