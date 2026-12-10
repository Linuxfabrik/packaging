#!/usr/bin/env bash
#
# Author:  Linuxfabrik GmbH, Zurich, Switzerland
# Contact: info (at) linuxfabrik (dot) ch
#          https://www.linuxfabrik.ch/
# License: The Unlicense, see LICENSE file.
#
# Lint the packages just built for the target distro given as $1: rpmlint for
# RPMs, lintian for DEBs. Both run in one container per format
# (build/containerfiles/lint-rpm, lint-deb) instead of the build container, so
# every target is checked by the same, current version of the tool.
#
# An error fails the build, a warning goes to the build log only. A package
# filters findings it keeps on purpose, each with a comment saying why: RPM in
# an rpmlintrc next to its spec (`addFilter("regex")`), DEB in a
# debian/<package>.lintian-overrides, which dh_lintian installs.
#
# Required environment:
#   PKG_NAME
#   PKG_OCI_ARCH       architecture in podman's naming (amd64, arm64), set by
#                      matrix-package.sh
#   PKG_DIR_REPO       absolute path to this repository checkout (host)
#   PKG_DIR_PACKAGED   absolute path holding the built packages per distro (host)

set -e -o pipefail -u -x

distro="$1"

# shellcheck source=/dev/null
source "$PKG_DIR_REPO/packages/$PKG_NAME/package.conf"

case "$distro" in
debian-* | ubuntu-*)
    format='deb'
    # Exit code 2 for an error, 1 for a check that failed to run.
    lint=(lintian --fail-on error --info)
    # Ubuntu's dpkg-deb compresses the members with zstd, which Debian's
    # lintian reports as malformed. Verified with lintian 2.122.0 from
    # Debian 13 on wp-cli 3.0.1 built for ubuntu-v2604; --profile ubuntu
    # reports it as well.
    case "$distro" in
    ubuntu-*) lint+=(--suppress-tags malformed-deb-archive) ;;
    esac
    # The debhelper of these suites installs systemd units below /lib, as
    # their /usr-merge policy wants it, which lintian 2.122.0 reports as
    # aliased. Verified on fail2ban 1.1.1, flagged for debian-v12 and
    # ubuntu-v2204, not for debian-v13 and ubuntu-v2404.
    case "$distro" in
    debian-v11 | debian-v12 | ubuntu-v2204) lint+=(--suppress-tags aliased-location) ;;
    esac
    ;;
rocky-* | rhel-* | almalinux-* | centos-* | fedora-* | sles-*)
    format='rpm'
    # Exit code 64 for an error. A filter often applies to some targets only,
    # so an unused one is no error.
    lint=(rpmlint --ignore-unused-rpmlintrc)
    rpmlintrc="${PKG_RPM_SPEC%.spec}.rpmlintrc"
    if [ -f "$PKG_DIR_REPO/packages/$PKG_NAME/$rpmlintrc" ]; then
        lint+=(--rpmlintrc "/package/$rpmlintrc")
    fi
    ;;
*)
    echo "Unsupported target distro: $distro" >&2
    exit 1
    ;;
esac

echo "✅ Build lint container image for $format"
podman build \
    --arch "$PKG_OCI_ARCH" \
    --file "$PKG_DIR_REPO/build/containerfiles/lint-$format" \
    --tag "packaging-lint-$format"

echo "✅ Lint the $distro packages of $PKG_NAME"
podman run \
    --arch "$PKG_OCI_ARCH" \
    --mount "type=bind,source=$PKG_DIR_PACKAGED/$distro,destination=/packaged,relabel=private,ro=true" \
    --mount "type=bind,source=$PKG_DIR_REPO/packages/$PKG_NAME,destination=/package,relabel=shared,ro=true" \
    --rm \
    --user 65534:65534 \
    "packaging-lint-$format" \
    /bin/bash -c "${lint[*]} /packaged/*.$format"
