#!/bin/bash
# Gets the newest nightly of the cores from the libretro buildbot, writes cores.sha256 and sets the PKGBUILD's version.
#   ./update.sh               every core of cores.sha256
#   ./update.sh <core>...     only these (e.g. melondsds); the others stay as they are
#   ./update.sh --from DIR    takes the .so files of cores.sha256 from DIR instead, and checks them (a fresh clone)
set -euo pipefail
[ "${1:-}" != --from ] || { D=$(cd "${2:?--from DIR}" && pwd); set -- --from "$D"; }
cd "$(dirname "$0")"
URL=https://buildbot.libretro.com/nightly/linux/aarch64/latest
mapfile -t ALL < <(awk '{sub(/_libretro\.so$/, "", $2); print $2}' cores.sha256)
if [ "${1:-}" = --from ]; then
  for c in "${ALL[@]}"; do cp -p "$2/${c}_libretro.so" .; done
  exec sha256sum -c cores.sha256
fi
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
for c in "${@:-${ALL[@]}}"; do
  printf '%s\n' "${ALL[@]}" | grep -qx "$c" || { echo "$c is not in cores.sha256"; exit 2; }
  curl -fsSL --retry 3 -o "$t/$c.zip" "$URL/${c}_libretro.so.zip"
  bsdtar -xf "$t/$c.zip" -C "$t"
  [ "$(head -c4 "$t/${c}_libretro.so" | tail -c3)" = ELF ] || { echo "$c: not a library"; exit 1; }
done
mv "$t"/*.so .
for c in "${ALL[@]}"; do [ -f "${c}_libretro.so" ] || { echo "no ${c}_libretro.so: run without names, or --from"; exit 1; }; done
sha256sum $(printf '%s_libretro.so ' "${ALL[@]}") > "$t/sums"
cmp -s "$t/sums" cores.sha256 && { echo "nothing new"; exit 0; }
mv "$t/sums" cores.sha256
v=$(date -u +%Y%m%d); old=$(sed -n 's/^pkgver=\([0-9]*\).*/\1/p' PKGBUILD); rel=1
[ "$v" != "$old" ] || rel=$(( $(sed -n 's/^pkgrel=//p' PKGBUILD) + 1 ))
sed -i "s/^pkgver=[0-9]*/pkgver=$v/; s/^pkgrel=.*/pkgrel=$rel/" PKGBUILD
echo "now $v-$rel: ./build.sh -r libretro-buildbot, and test them on a device before ./repo.sh publish"
