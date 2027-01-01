#!/bin/bash
# The [teknix] pacman repo: the newest build in out/ of every package repo.txt names, signed, put up as the files of
# the GitHub release "repo-aarch64" of this repo (a pacman Server needs only plain files at one URL):
#   Server = https://github.com/Yuki-init/teknix-packages/releases/download/repo-aarch64
# TekNix devices get everything TekNix adds from it: updates (teknix-update) and optional components (teknix-component).
#   ./repo.sh key       makes the signing key once (in $TEKNIX_GNUPG) and writes its public half to the teknix repo
#                       (keys/teknix-packages.asc), from where the image builder trusts it. The secret half never
#                       leaves $TEKNIX_GNUPG: keep a backup of that folder, and never put it in git.
#   ./repo.sh build     signs the packages and makes the database in out/repo/ (nothing is uploaded)
#   ./repo.sh publish   build, then upload to the release (gh); files of older versions there are deleted
# TEKNIX_GNUPG: the signing keyring, default ~/Projects/RP4Linux/teknix-signing (outside every git repo).
set -euo pipefail
T=$(cd "$(dirname "$0")" && pwd)
export GNUPGHOME=${TEKNIX_GNUPG:-$(cd "$T/.." && pwd)/teknix-signing}
GH_REPO=${TEKNIX_REPO_GH:-Yuki-init/teknix-packages}; TAG=repo-aarch64; R=$T/out/repo
TEKNIX=${TEKNIX_TREE:-$(cd "$T/.." && pwd)/teknix}
UID_NAME="TekNix package signing"
case ${1:-} in key|build|publish) ;; *) sed -n '2,12s/^# \{0,1\}//p' "$0"; exit 2 ;; esac

keyid() { gpg --batch --list-secret-keys --with-colons "$UID_NAME" 2>/dev/null | awk -F: '/^fpr/{print $10; exit}'; }

if [ "$1" = key ]; then
  mkdir -p -m700 "$GNUPGHOME"
  if [ -z "$(keyid)" ]; then
    # no passphrase: the keyring folder itself is the secret (repo.sh signs without asking)
    gpg --batch --passphrase '' --quick-gen-key "$UID_NAME" ed25519 sign never
  fi
  K=$(keyid); mkdir -p "$TEKNIX/keys"
  gpg --batch --armor --export "$K" > "$TEKNIX/keys/teknix-packages.asc"
  echo "$K" > "$TEKNIX/keys/teknix-packages.fpr"
  echo "signing key $K; public key in ${TEKNIX}/keys/ (commit it there). Back up $GNUPGHOME."
  exit 0
fi

K=$(keyid); [ -n "$K" ] || { echo "no signing key in $GNUPGHOME: ./repo.sh key"; exit 1; }
[ -f "$TEKNIX/keys/teknix-packages.fpr" ] && [ "$(cat "$TEKNIX/keys/teknix-packages.fpr")" = "$K" ] \
  || { echo "keys/teknix-packages.fpr in $TEKNIX is not this key ($K): ./repo.sh key"; exit 1; }
mapfile -t NAMES < <(sed 's/#.*//' "$T/repo.txt" | awk 'NF{print $1}')
for l in "$TEKNIX"/{base,profiles/*,boards/*}/local-packages.txt; do
  [ -f "$l" ] || continue
  for n in $(sed 's/#.*//' "$l" | awk 'NF{print $1}'); do
    printf '%s\n' "${NAMES[@]}" | grep -qx "$n" || { echo "$n (${l#"$TEKNIX"/}) is not in repo.txt: devices would never get its updates"; exit 1; }
  done
done
rm -rf "$R"; mkdir -p "$R"
for n in "${NAMES[@]}"; do
  f=$(ls -t "$T/out/$n"-[0-9]*-*.pkg.tar.* 2>/dev/null | grep -v '\.sig$' | head -1 || true)
  [ -n "$f" ] || { echo "no build of $n in out/ (./build.sh <recipe>)"; exit 1; }
  # GitHub renames files with ':' (an epoch) in their names, so pacman could not find them
  case $(basename "$f") in *:*) echo "$(basename "$f"): a ':' in the name cannot go on GitHub"; exit 1 ;; esac
  cp "$f" "$R/"; gpg --batch --yes -u "$K" --detach-sign --no-armor "$R/$(basename "$f")"
done
(cd "$R" && repo-add -q -s -k "$K" teknix.db.tar.gz $(ls *.pkg.tar.* | grep -v '\.sig$'))
# the db and files names are symlinks: GitHub keeps only real files
for x in teknix.db teknix.files; do
  for s in "" .sig; do rm -f "$R/$x$s"; cp "$R/$x.tar.gz$s" "$R/$x$s"; done
done
echo "repo in out/repo/ (signed by $K):"; ls "$R" | grep -v '\.sig$' | sed 's/^/  /'
[ "$1" = publish ] || exit 0

gh release view "$TAG" -R "$GH_REPO" >/dev/null 2>&1 || gh release create "$TAG" -R "$GH_REPO" --latest=false \
  --title "[teknix] pacman repo (aarch64)" --notes "TekNix's pacman repo: its files are the repo, signed with the key in \
https://github.com/Yuki-init/teknix/tree/main/keys. Not meant for downloading by hand; TekNix devices use it with
\`Server = https://github.com/$GH_REPO/releases/download/$TAG\`."
gh release upload "$TAG" -R "$GH_REPO" --clobber "$R"/*
# what the repo no longer holds (older versions)
for a in $(gh release view "$TAG" -R "$GH_REPO" --json assets --jq '.assets[].name'); do
  [ -e "$R/$a" ] || { echo "deleting old $a"; gh release delete-asset "$TAG" "$a" -R "$GH_REPO" -y; }
done
echo "published: https://github.com/$GH_REPO/releases/tag/$TAG"
