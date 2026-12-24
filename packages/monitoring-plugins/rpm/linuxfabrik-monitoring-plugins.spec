# Version and release are injected by build/create-rpm.sh via --define. Provide
# defaults so the spec still parses (e.g. for `dnf builddep`) without them.
%{!?pkg_version: %global pkg_version 0}
%{!?pkg_release: %global pkg_release 0}

Name:           linuxfabrik-monitoring-plugins
Version:        %{pkg_version}
Release:        %{pkg_release}%{?dist}
Summary:        The Linuxfabrik Monitoring Plugins Collection
License:        Unlicense
URL:            https://github.com/Linuxfabrik/monitoring-plugins
Vendor:         Linuxfabrik GmbH, Zurich, Switzerland
Packager:       info@linuxfabrik.ch

# Do not emit /usr/lib/.build-id/XX/YY... ELF build-id symlinks into
# the main package. RPM installs one such symlink for every shared
# object in the bundled venv, and the build-id hash is computed from
# the .so content, so two independent RPMs that happen to ship the
# same upstream binary (e.g. one also carrying a copy of libpython or
# of a compiled Python extension like charset_normalizer) end up
# fighting over the same symlink path and `dnf install` aborts with
# a file conflict. Setting `_build_id_links` to `none` tells rpmbuild
# to skip the symlink creation while leaving the rest of the package
# build untouched. See monitoring-plugins#979 for the conflict against
# azure-cli and Microsoft VS Code microsoft/vscode#116105 for the same
# workaround (merged 2021) against the same class of problem between
# `code` and `code-insiders`.
%define _build_id_links none

# No -debuginfo and -debugsource packages (SLE 16 builds them by default): the only
# binaries are the shared objects of the wheels in the venv, built upstream.
%global debug_package %{nil}

Source0:        https://github.com/Linuxfabrik/monitoring-plugins/archive/v%{version}/monitoring-plugins-%{version}.tar.gz
Source1:        install-plugins.sh
Source2:        install-venv.sh

# The interpreter of the venv. RHEL 8 and SLE 15 default to Python 3.6, so the
# venv is built on their python39 and python311 packages. Fedora takes Python 3.14
# as long as monitoring-plugins has no lockfile for a newer one: Fedora 44 ships
# it as python3, Fedora 45 (Python 3.15) as the parallel python3.14 package.
%if 0%{?fedora}
%global lfmp_python python3.14
%define python_build_deps python3.14, python3.14-devel
%define python_deps python3.14
%else
%if 0%{?rhel} == 8
%global lfmp_python python3.9
%define python_build_deps python39, python39-devel, python39-pip
%define python_deps python39
%else
%if 0%{?suse_version} && 0%{?suse_version} < 1600
%global lfmp_python python3.11
%define python_build_deps python311, python311-devel, python311-pip
%define python_deps python311
%else
# venv links back to the interpreter used at build time. On EL, following
# /usr/bin/python3 on the installed host can select a different minor version
# and hide the bundled site-packages (monitoring-plugins#1815).
# On Rocky 9 and 10 platform-python points directly to python3.9 and python3.12.
%if 0%{?rhel} >= 9
%global lfmp_python /usr/libexec/platform-python
%else
%global lfmp_python python3
%endif
%define python_build_deps python3 >= 3.9, python3-devel, python3-pip
%define python_deps python3 >= 3.9
%endif
%endif
%endif

# gcc for the dependencies that come as an sdist with a C extension
BuildRequires: gcc
BuildRequires: %{python_build_deps}
Requires: %{python_deps}

%if 0%{?rhel} || 0%{?fedora}
Recommends:     %{name}-selinux = %{version}-%{release}
%endif


%description
This Enterprise Class Check Plugin Collection offers a bunch of
Nagios-compatible check plugins for Icinga, Naemon, Nagios, OP5, Shinken, Sensu
and other monitoring applications. Each plugin is a stand-alone command line
tool that provides a specific type of check. Typically, your monitoring
software will run these check plugins to determine the current status of hosts
and services on your network.

%if 0%{?rhel} || 0%{?fedora}
%package        selinux
Summary:        SELinux support for Linuxfabrik's Monitoring Plugin Collection
# the CIL policy module only, the same on every architecture
BuildArch:      noarch
Requires:       %{name} = %{version}-%{release}
Requires(post): policycoreutils, %{name}
Requires(preun): policycoreutils, %{name}
Requires(postun): policycoreutils

%description selinux
This package adds SELinux enforcement to the Linuxfabrik Monitoring Plugin
Collection.
%endif

%prep
%setup -q -n monitoring-plugins-%{version}

%install
install --directory %{buildroot}%{_libdir}/nagios/plugins

bash %{SOURCE2} %{lfmp_python} %{buildroot}%{_libdir}/%{name}/venv

# Fix absolute paths in venv, in text files only. Every .pyc stores its source path as a
# length-prefixed string, so rewriting it in place leaves a length that no longer fits and
# the import fails with "EOFError: marshal data too short" (monitoring-plugins#1543). Python
# usually ignores such a .pyc because the rewrite also bumps the mtime of its .py, but not
# when both land in the same second, which makes the breakage depend on the timing of each
# build.
grep --recursive --files-with-matches --binary-files=without-match --fixed-strings \
    '%{buildroot}' %{buildroot}%{_libdir}/%{name}/venv \
    | xargs --no-run-if-empty sed --in-place 's|%{buildroot}|/|g'

# Rebuild the bytecode pip wrote, with the paths the files have on the target host. Ship it
# instead of leaving it out: the monitoring user cannot write below %{_libdir}, so without it
# every check run would compile the imported modules again. `-s` strips the buildroot
# including its leading slash, `-p /` puts the slash back. Verified with Python 3.9 on
# Rocky 9: every .pyc loads, matches its .py and names the path on the host.
find %{buildroot}%{_libdir}/%{name}/venv -name '*.pyc' -delete
%{lfmp_python} -m compileall -q -s %{buildroot} -p / %{buildroot}%{_libdir}/%{name}/venv/lib

bash %{SOURCE1} %{buildroot}%{_libdir}/nagios/plugins

# Fix plugin shebangs
find %{buildroot}%{_libdir}/nagios/plugins \
    -maxdepth 1 \
    -type f \
    -exec sed --in-place '1s|^#!.*|#!%{_libdir}/%{name}/venv/bin/python|' {} \;

# Install monitoring plugin sudoers. SLE gets the RedHat drop-in, as Suse.sudoers is a
# symbolic link to it.
install --directory --mode 0750 %{buildroot}%{_sysconfdir}/sudoers.d
install --mode 0440 --no-target-directory assets/sudoers/RedHat.sudoers %{buildroot}%{_sysconfdir}/sudoers.d/%{name}

# The Defaults that keep the plugin calls out of the authentication log ship next to the rules
# rather than in /etc/sudoers.d, because whether they belong on a host depends on the sudo
# implementation it runs: sudo-rs knows none of them and warns about each on every sudo call by
# any user. %post puts the file in place where the classic sudo from sudo.ws runs.
install --directory %{buildroot}%{_datadir}/%{name}/sudoers
install --mode 0440 --no-target-directory assets/sudoers/RedHat-logging.sudoers %{buildroot}%{_datadir}/%{name}/sudoers/RedHat-logging.sudoers

# Install bash completion. It goes to the legacy directory on purpose: bash-completion
# sources that one at shell startup, while its own completions directory is loaded lazily
# by command name, which would need one file per plugin and would collide with the files
# bash-completion ships for the plugins named after a real command (ping, uptime, ...).
install --directory %{buildroot}%{_sysconfdir}/bash_completion.d
install --mode 0644 --no-target-directory assets/bash-completion/linuxfabrik-monitoring-plugins.bash %{buildroot}%{_sysconfdir}/bash_completion.d/%{name}

%if 0%{?rhel} || 0%{?fedora}
# The SELinux policy module is CIL, which semodule loads as it is: nothing to compile here,
# and no module policy version for the build toolchain to raise beyond what an older host of
# the same major release can read.
install --directory %{buildroot}%{_datadir}/selinux/packages
install --mode 0644 assets/selinux/%{name}.cil %{buildroot}%{_datadir}/selinux/packages/%{name}.cil
%endif

%if 0%{?rhel}
%check
# Check the immediate link, since resolving it on the build host would hide
# a dependency on the target host's unversioned python3.
target=$(readlink %{buildroot}%{_libdir}/%{name}/venv/bin/python3)
test "$target" != /usr/bin/python3
%endif

%define sudoers_logging_src %{_datadir}/%{name}/sudoers/RedHat-logging.sudoers
%define sudoers_logging_dest %{_sysconfdir}/sudoers.d/%{name}-logging

# Without the Defaults in the companion drop-in, a single check costs five entries in the
# authentication log, the sudo command line plus the PAM session being opened and closed, and a
# monitored host runs dozens of checks a minute. It is placed here rather than packaged into
# /etc/sudoers.d so that a host running sudo-rs, which knows none of those settings and warns
# about each of them on every sudo call by any user, does not get it - and loses it again if it
# changed implementation since the last transaction. The name carries no dot on purpose: sudo
# skips a file in /etc/sudoers.d whose name holds one.
%post
if command -v sudo >/dev/null 2>&1 && sudo --version 2>/dev/null | head -1 | grep -qi 'sudo-rs'; then
    rm -f %{sudoers_logging_dest}
# A host carrying no sudo at all has no authentication log to quiet down, and no visudo
# either, which the check below would otherwise report as a failure of a file that is fine.
elif command -v visudo >/dev/null 2>&1 && [ -f %{sudoers_logging_src} ]; then
    # A broken drop-in in /etc/sudoers.d locks every user out of sudo, so it is checked first.
    if visudo -cf %{sudoers_logging_src} >/dev/null 2>&1; then
        install -m 0440 -o root -g root %{sudoers_logging_src} %{sudoers_logging_dest}
        restorecon %{sudoers_logging_dest} 2>/dev/null || :
    else
        echo "%{name}: %{sudoers_logging_src} failed the visudo check, leaving %{sudoers_logging_dest} alone" >&2
    fi
fi

%postun
if [ "$1" -eq "0" ]; then
    # Uninstall. The file sits outside the package's own file list, so rpm does not take it.
    rm -f %{sudoers_logging_dest}
fi

%if 0%{?rhel} || 0%{?fedora}
# The scriptlets never fail the transaction, but they say why they did not do their
# job: a module that cannot be loaded silently would leave behind a package that
# looks installed and does nothing at all. `nagios_run_sudo` and the file
# contexts below `%{_libdir}/nagios/plugins` come from the distribution's nagios
# policy, which EL10 does not carry, so both calls are allowed to do nothing.
# Fedora carries it, as EL8 and EL9 do.
%post selinux
# Load the module on every install and upgrade, not only the first one: on an upgrade rpm runs
# the postun scriptlet of the package being replaced, which cannot know this file.
semodule --install %{_datadir}/selinux/packages/%{name}.cil || \
    echo "%{name}-selinux: could not load the SELinux policy module, see above" >&2
if [ "$1" -eq "1" ]; then
    # First install
    setsebool -P nagios_run_sudo on || :
    restorecon -r %{_libdir}/nagios/plugins || :
fi

%preun selinux
if [ "$1" -eq "0" ]; then
    # Uninstall. `nagios_run_sudo` stays as it is: it belongs to the distribution's nagios
    # policy, and a source install of the plugins or other sudo-based checks may rely on it.
    semodule --remove linuxfabrik-monitoring-plugins 2>/dev/null || :
fi
%endif

%files
%dir %{_libdir}/%{name}
%{_libdir}/%{name}/venv/
%{_libdir}/nagios/plugins/
%{_sysconfdir}/bash_completion.d/%{name}
%{_sysconfdir}/sudoers.d/%{name}
%dir %{_datadir}/%{name}
%{_datadir}/%{name}/sudoers/
%license LICENSE

%if 0%{?rhel} || 0%{?fedora}
%files selinux
%{_datadir}/selinux/packages/%{name}.cil
%endif

%changelog
