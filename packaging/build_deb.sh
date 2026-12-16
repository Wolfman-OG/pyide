#!/bin/sh
# Usage: packaging/build_deb.sh [version]   -> dist/pyide_<version>_all.deb
# Needs only dpkg-deb. No internet needed to build.
set -e
cd "$(dirname "$0")/.."
VERSION="${1:-0.1.0}"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

install -d "$STAGE/DEBIAN" "$STAGE/opt/pyide/app" "$STAGE/usr/bin" "$STAGE/usr/share/applications"
cp -r pyide "$STAGE/opt/pyide/app/"
find "$STAGE" -name __pycache__ -prune -exec rm -rf {} +
cp requirements.txt "$STAGE/opt/pyide/requirements.txt"
install -m 755 packaging/pyide.sh "$STAGE/usr/bin/pyide"
install -m 644 packaging/pyide.desktop "$STAGE/usr/share/applications/pyide.desktop"
sed "s/@VERSION@/$VERSION/" packaging/control > "$STAGE/DEBIAN/control"
install -m 755 packaging/postinst packaging/postrm "$STAGE/DEBIAN/"
find "$STAGE/opt" -type d -exec chmod 755 {} +
find "$STAGE/opt" -type f -exec chmod 644 {} +

mkdir -p dist
dpkg-deb --root-owner-group --build "$STAGE" "dist/pyide_${VERSION}_all.deb"
echo "Built dist/pyide_${VERSION}_all.deb"
