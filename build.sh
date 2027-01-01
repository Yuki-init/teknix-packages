#!/bin/bash
# Builds a recipe (<dir>/PKGBUILD) with makepkg in the Arch Linux ARM build container (systemd-nspawn, needs sudo:
# makepkg's dependencies are installed into the container with pacman).
#   TEKNIX_TOOLCHAIN  the container tree (default: the RP4 project's build container)
#   -r  rootless: in a bubblewrap sandbox over the container tree, read-only and without sudo. For recipes that compile
#       nothing (libretro-buildbot, teknix-system, themes): what they need to build must already be in the container.
#       TEKNIX_TREE (default ../teknix) stands in for the teknix repo on GitHub, so its commits need not be pushed yet.
# Usage: ./build.sh [-r] <dir> [names of packages in out/ to install first, e.g. freeimage]
# Output: out/*.pkg.tar.*   Log: log/<dir>-build.log
set -euo pipefail
ROOTLESS=; [ "${1:-}" != -r ] || { ROOTLESS=1; shift; }
N=${1:?usage: $0 <dir> [packages from out/ to install first]}; shift; PRE="$*"
T=$(cd "$(dirname "$0")" && pwd)
C=${TEKNIX_TOOLCHAIN:-$HOME/Projects/RP4Linux/rp4build/buildroot}
[ -f "$T/$N/PKGBUILD" ] || { echo "build.sh: no recipe $N/PKGBUILD" >&2; exit 1; }
mkdir -p "$T/out" "$T/log"; L=$T/log/$N-build.log
if [ -n "$ROOTLESS" ]; then
  TREE=${TEKNIX_TREE:-$(cd "$T/.." && pwd)/teknix}
  bwrap --unshare-user --unshare-pid --die-with-parent --ro-bind "$C/usr" /usr --ro-bind "$C/etc" /etc \
    --symlink usr/bin /bin --symlink usr/lib /lib --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run --tmpfs /home --dir /var \
    --ro-bind-try "$(readlink -f /etc/resolv.conf)" /etc/resolv.conf --ro-bind "$T" /recipes --bind "$T/out" /out \
    --ro-bind "$TREE" /teknix --clearenv --setenv PATH /usr/bin --setenv HOME /home --setenv LANG C.UTF-8 \
    --setenv GIT_CONFIG_COUNT 2 --setenv GIT_CONFIG_KEY_0 url.file:///teknix.insteadOf \
    --setenv GIT_CONFIG_VALUE_0 https://github.com/Yuki-init/teknix.git --setenv GIT_CONFIG_KEY_1 safe.directory \
    --setenv GIT_CONFIG_VALUE_1 '*' \
    bash -c 'set -e; cp -r "/recipes/$1" /home/build; cd /home/build; PKGDEST=/out makepkg -df --nocheck --skippgpcheck' - "$N" \
    > "$L" 2>&1 || { tail -40 "$L"; exit 1; }
  grep -iE 'warning|Finished' "$L" || true; exit 0
fi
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
