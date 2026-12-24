#!/bin/bash
# Builds a recipe (<dir>/PKGBUILD) with makepkg in the Arch Linux ARM build container (systemd-nspawn, needs sudo:
# makepkg's dependencies are installed into the container with pacman).
#   TEKNIX_TOOLCHAIN  the container tree (default: the RP4 project's build container)
# Usage: ./build.sh <dir> [names of packages in out/ to install first, e.g. freeimage]
# Output: out/*.pkg.tar.*   Log: log/<dir>-build.log
set -euo pipefail
N=${1:?usage: $0 <dir> [packages from out/ to install first]}; shift; PRE="$*"
T=$(cd "$(dirname "$0")" && pwd)
C=${TEKNIX_TOOLCHAIN:-$HOME/Projects/RP4Linux/rp4build/buildroot}
[ -f "$T/$N/PKGBUILD" ] || { echo "build.sh: no recipe $N/PKGBUILD" >&2; exit 1; }
mkdir -p "$T/out" "$T/log"; L=$T/log/$N-build.log
sudo systemd-nspawn -q --resolv-conf=replace-host -D "$C" \
  --bind-ro="$T:/recipes" --bind="$T/out:/out" \
  bash -c 'set -e; N='"$N"'; PRE="'"$PRE"'"
  id builder >/dev/null 2>&1 || useradd -m builder
  for p in $PRE; do pacman -U --noconfirm --needed $(ls -t /out/$p-[0-9]*.pkg.tar.* | head -1); done
  rm -rf /home/builder/$N && cp -r /recipes/$N /home/builder/ && chown -R builder: /home/builder/$N
  cd /home/builder/$N
  deps=$(su builder -c "source PKGBUILD; printf \"%s\n\" \"\${depends[@]}\" \"\${makedepends[@]}\"" | sed "s/[<>=].*//")
  pacman -S --noconfirm --needed base-devel $(pacman -T $deps || true)
  su builder -c "makepkg -f --nocheck --skippgpcheck"
  cp -v *.pkg.tar.* /out/' > "$L" 2>&1 || { tail -40 "$L"; exit 1; }
tail -3 "$L"
