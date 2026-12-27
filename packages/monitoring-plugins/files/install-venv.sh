#!/usr/bin/env bash
#
# Author:  Linuxfabrik GmbH, Zurich, Switzerland
# Contact: info (at) linuxfabrik (dot) ch
#          https://www.linuxfabrik.ch/
# License: The Unlicense, see LICENSE file.
#
# Create the dependency venv of the monitoring plugins at $2 with the
# interpreter $1, and install the hash-pinned dependencies from the lockfile of
# that interpreter (lockfiles/py3xx/requirements.txt in the monitoring-plugins
# source tree in the current directory). Used by the RPM spec and debian/rules.

set -e -o pipefail -u -x

venv="$2"

# A venv links back to its interpreter by the path it was created with. Created
# through an unversioned name such as python3, it follows wherever an
# administrator points that name later, for example with `alternatives`, and the
# other Python version no longer finds the site-packages of this one
# (monitoring-plugins#1815). So resolve the name to the versioned binary first.
# Verified with Python 3.9 on RHEL 9, 3.12 on RHEL 10, 3.11 on Debian 12, 3.13 on
# Debian 13 and 3.14 on Fedora 43 and Ubuntu 26.04: /usr/bin/python3 is a
# symbolic link to python3.x there, and the venv of python3.x still runs after
# /usr/bin/python3 is pointed elsewhere.
python="$(readlink --canonicalize-existing "$(command -v "$1")")"
if [[ ! "$(basename "$python")" =~ ^python3\.[0-9]+$ ]]; then
    echo "❌ $1 resolves to $python, which names no Python minor version" >&2
    exit 1
fi

py_tag="py$("$python" -c 'import sys; print(f"{sys.version_info.major}{sys.version_info.minor}")')"
requirements="lockfiles/$py_tag/requirements.txt"
if [ ! -f "$requirements" ]; then
    echo "❌ No requirements file for Python $py_tag at $requirements" >&2
    exit 1
fi

"$python" -m venv "$venv"

# Download first, then install from the download only, so that pip never
# reaches for an index while it installs. setuptools and wheel are needed to
# build an sdist and are removed again afterwards, and so is pip itself: the
# plugins never call it, and a pip in the venv would only add its own
# vulnerabilities to every monitored host.
wheels="$(mktemp --directory)"
"$venv/bin/pip" download --dest "$wheels" setuptools wheel
# --no-dependencies: every dependency is pinned with its hash in the lockfile
# anyway, and openstack's pbr declares an unpinned setuptools that would
# otherwise be fetched again.
"$venv/bin/pip" download \
    --dest "$wheels" \
    --no-dependencies \
    --require-hashes \
    --requirement "$requirements"

"$venv/bin/pip" install --no-index --find-links "$wheels" setuptools wheel
"$venv/bin/pip" install \
    --find-links "$wheels" \
    --no-dependencies \
    --no-index \
    --require-hashes \
    --requirement "$requirements"
"$venv/bin/pip" uninstall --yes setuptools wheel
"$venv/bin/python" -m pip uninstall --yes pip
# Python 3.13 and later put a .gitignore into every venv, which has no place in
# a package (rpmlint: version-control-internal-file).
rm --force "$venv/.gitignore"

rm --recursive --force "$wheels"
