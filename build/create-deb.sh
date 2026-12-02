#!/usr/bin/env bash
#
# Author:  Linuxfabrik GmbH, Zurich, Switzerland
# Contact: info (at) linuxfabrik (dot) ch
#          https://www.linuxfabrik.ch/
# License: The Unlicense, see LICENSE file.
#
# Build a binary .deb from a product's debian/ recipe. Product-agnostic: the
# debian/ directory is passed as $1, version and source tarball come from the
# environment set by create-package.sh.
#
# Required environment:
#   PKG_NAME, PKG_VERSION, PKG_PACKAGE_ITERATION, PKG_TARGET_DISTRO
#   PKG_DIR_PACKAGE   product directory (for product files such as the unit file)
#   PKG_DIR_SOURCES   directory holding the fetched source tarball
#   PKG_DIR_PACKAGED  directory to copy the resulting .deb(s) into

set -e -o pipefail -u -x

DEBIAN_DIR="$1"

echo "✅ Prepare debian source tree"
# debuild expects the upstream tarball as <source>_<version>.orig.tar.gz.
orig="$PKG_DIR_SOURCES/${PKG_NAME}_${PKG_VERSION}.orig.tar.gz"
src="$PKG_DIR_SOURCES/$PKG_NAME-$PKG_VERSION"
mkdir "$src"
case "$PKG_SOURCE_TARBALL" in
*.tar.gz | *.tgz)
    mv "$PKG_DIR_SOURCES/$PKG_SOURCE_TARBALL" "$orig"
    tar --extract --ungzip --file "$orig" --directory "$src" --strip 1
    ;;
*)
    # A source that is a single file, such as the Phar of wp-cli: it goes into
    # the source tree unchanged, so the recipe can check its signature, and is
    # packed into the orig tarball the way an upstream tarball looks.
    cp --archive "$PKG_DIR_SOURCES/$PKG_SOURCE_TARBALL" "$src/"
    tar --create --gzip --directory "$PKG_DIR_SOURCES" --file "$orig" \
        "$PKG_NAME-$PKG_VERSION"
    ;;
esac

cp --archive "$DEBIAN_DIR" "$src/debian"

# Single-source the systemd unit: the product keeps it under files/, dh_installsystemd
# picks it up once it sits in debian/<package>.service.
if [ -d "$PKG_DIR_PACKAGE/files" ]; then
    cp "$PKG_DIR_PACKAGE/files/"* "$src/debian/"
fi

# Append the target distro to the Debian revision (debian-v13 -> +debian13,
# ubuntu-v2404 -> +ubuntu24.04), as packages.sury.org does. Every suite gets its
# own build, and without the suffix all of them share one file name, which a
# repository with a single pool for all suites (pulp_deb, reprepro) cannot hold.
# A newer distro release also sorts higher, so a dist-upgrade picks up its build.
case "$PKG_TARGET_DISTRO" in
ubuntu-v*)
    distro_version="${PKG_TARGET_DISTRO#ubuntu-v}"
    distro_suffix="ubuntu${distro_version:0:2}.${distro_version:2}"
    ;;
*)
    distro_suffix="${PKG_TARGET_DISTRO/-v/}"
    ;;
esac

# Inject version and metadata debuild reads from the changelog.
cat <<EOF > "$src/debian/changelog"
$PKG_NAME ($PKG_VERSION-$PKG_PACKAGE_ITERATION+$distro_suffix) unstable; urgency=medium

  * v$PKG_VERSION release.

 -- Linuxfabrik GmbH <info@linuxfabrik.ch>  $(date --rfc-email)
EOF

echo "✅ Install build dependencies"
# the Build-Depends of debian/control, as create-rpm.sh does with the spec; the
# container images drop the apt lists, so they are fetched first
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get build-dep --no-install-recommends --yes "$src"

echo "✅ Create deb"
pushd "$src"
debuild --build=binary --no-sign
popd

cp --archive "$PKG_DIR_SOURCES"/*.deb "$PKG_DIR_PACKAGED"
