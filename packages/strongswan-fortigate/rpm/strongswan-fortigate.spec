# Based on the Fedora strongswan spec (rawhide, 6.1.0). strongSwan with patches
# for FortiGate dialup VPNs, installed next to the strongswan package of the
# distribution instead of replacing it. Linuxfabrik deltas to Fedora:
# - own name, installed below /opt/strongswan-fortigate with the
#   configuration below /etc/opt/strongswan-fortigate, the runtime
#   directory /run/strongswan-fortigate and strongswan-fortigate.service
#   without the strongswan-swanctl.service alias, so nothing collides with the
#   strongswan package
# - the patches in files/strongswan-fortigate-000*.patch, besides Fedora's
#   strongswan-5.9.7-error-no-format.patch
# - one package with the swanctl/vici daemon (charon-systemd) and the plugins
#   a FortiGate client needs: no ipsec starter (stroke), charon-nm, TNC, SQL,
#   libipsec, resolve plugin, language bindings or man page prefixing
# - swanctl-fortigate-saml, Linuxfabrik's helper for the SAML login, and for
#   it the Python vici module of the source (MIT), private below the prefix:
#   Fedora has no python3-vici. Verified 2026-12-30 on Fedora 44.
# - a strongswan.conf that keeps the daemon apart from the one of the
#   distribution (random IKE ports, reqids, routing table 221)
# - Python regenerates the configuration and man pages from the patched option
#   files
# - the private libraries below the prefix are neither provided nor required
# - no SELinux file contexts: the daemon runs as unconfined_service_t instead
#   of ipsec_t like Fedora's charon-systemd. Under ipsec_t, the eap-gtc
#   token_command runs as ipsec_mgmt_t, and the popup through systemd-run
#   --machine=USER@.host fails: the system bus (system_dbusd_t) may not use
#   the socket of ipsec_mgmt_t, which also lacks setpgid, sys_resource and
#   getattr on pidfs. Verified 2026-12-11 with selinux-policy 44.12 on Fedora
#   44.
# - version and release injected from package.conf, this header and the
#   generated changelog
# Everything else follows Fedora, so a later Fedora spec can be diffed against
# this one and merged.

# Version and release are injected by build/create-rpm.sh via --define. Provide
# defaults so the spec still parses (e.g. for `dnf builddep`) without them.
%{!?pkg_version: %global pkg_version 0}
%{!?pkg_release: %global pkg_release 0}

%global _hardened_build 1

%global sw_prefix /opt/strongswan-fortigate
%global sw_sysconfdir %{_sysconfdir}/opt/strongswan-fortigate
%global sw_rundir %{_rundir}/strongswan-fortigate

# The libraries and plugins below the prefix are private (runpath), not for
# other packages: Fedora's strongswan provides the same sonames.
%global __provides_exclude_from ^%{sw_prefix}/.*$
%global __requires_exclude ^(libcharon|libstrongswan|libstrongswan-[a-z0-9-]+|libtls|libvici)\\.so.*$

Name:           strongswan-fortigate
Version:        %{pkg_version}
Release:        %{pkg_release}%{?dist}
Summary:        IKEv2 client (strongSwan) for FortiGate dial-up VPNs
License:        GPL-2.0-or-later AND MIT
URL:            https://www.strongswan.org/
Source0:        https://download.strongswan.org/strongswan-%{version}.tar.bz2
Source1:        https://download.strongswan.org/strongswan-%{version}.tar.bz2.sig
# Releases are signed by Andreas Steffen <andreas.steffen@strongswan.org>, the
# key of https://download.strongswan.org/STRONGSWAN-RELEASE-PGP-KEY, which
# Fedora verifies with as well. Fingerprint checked against
# keyserver.ubuntu.com:
#   fpr=948F158A4E76A27BF3D07532DF42C170B34DBA77
#   gpg --armor --export-options export-minimal --export $fpr >gpgkey-$fpr.asc
Source2:        gpgkey-948F158A4E76A27BF3D07532DF42C170B34DBA77.asc
Source3:        strongswan-fortigate.conf
Source4:        strongswan-fortigate.service
Source5:        strongswan-fortigate-tmpfiles.conf
Source6:        swanctl-fortigate.conf.example
Source7:        swanctl-fortigate-saml
# https://github.com/strongswan/strongswan/issues/1198  (also pinged upstream via email)
Patch1:         strongswan-5.9.7-error-no-format.patch
Patch11:        strongswan-fortigate-0001-eap-gtc-token-command.patch
Patch12:        strongswan-fortigate-0002-fortigate-network-id.patch
Patch13:        strongswan-fortigate-0003-fortigate-multi-factor-eap.patch

BuildRequires:  autoconf
BuildRequires:  automake
BuildRequires:  gcc
BuildRequires:  gettext-devel
BuildRequires:  gmp-devel
BuildRequires:  gnupg2
BuildRequires:  libcap-devel
BuildRequires:  libtool
BuildRequires:  make
BuildRequires:  openssl-devel
BuildRequires:  python3
BuildRequires:  systemd
BuildRequires:  systemd-devel
BuildRequires:  systemd-rpm-macros
# timeout(1) for the token command of the eap-gtc plugin
Requires:       coreutils
# swanctl-fortigate-saml, which calls sudo for the part that needs root
Requires:       python3
Requires:       sudo
# xdg-open, with which swanctl-fortigate-saml opens the browser for the login
Recommends:     xdg-utils
Requires(post): systemd
Requires(preun): systemd
Requires(postun): systemd

%description
strongSwan IKE daemon (swanctl) with patches for FortiGate dial-up VPNs:
the second factor after EAP-MSCHAPv2 (e.g. a code sent by email, entered
through a command such as a desktop popup) and the network ID of a phase1
with network-overlay. A helper connects tunnels with SAML login (single
sign-on in the browser). Installed below /opt/strongswan-fortigate
next to the strongswan package of the distribution, controlled with
swanctl-fortigate and strongswan-fortigate.service.


%prep
%{gpgverify} --keyring='%{SOURCE2}' --signature='%{SOURCE1}' --data='%{SOURCE0}'
%autosetup -n strongswan-%{version} -p1
cp %{SOURCE6} .
cp src/libcharon/plugins/vici/python/LICENSE LICENSE.python-vici


%build
# only for snapshots
export ACLOCAL_PATH=/usr/share/gettext/m4:$ACLOCAL_PATH
autoreconf -fiv

# %%configure sets the FHS directories, the later options move everything
# below the prefix
%configure --disable-static \
    --prefix=%{sw_prefix} \
    --exec-prefix=%{sw_prefix} \
    --bindir=%{sw_prefix}/bin \
    --sbindir=%{sw_prefix}/sbin \
    --libdir=%{sw_prefix}/lib \
    --libexecdir=%{sw_prefix}/libexec \
    --datadir=%{sw_prefix}/share \
    --mandir=%{sw_prefix}/share/man \
    --includedir=%{sw_prefix}/include \
    --sysconfdir=%{sw_sysconfdir} \
    --with-piddir=%{sw_rundir} \
    --with-systemdsystemunitdir=%{_unitdir} \
    --enable-systemd \
    --enable-swanctl \
    --enable-vici \
    --enable-openssl \
    --enable-ctr \
    --enable-ccm \
    --enable-gcm \
    --enable-chapoly \
    --enable-md4 \
    --enable-ml \
    --enable-eap-identity \
    --enable-eap-mschapv2 \
    --enable-eap-gtc \
    --disable-charon \
    --disable-stroke \
    --disable-resolve \
%ifarch x86_64 %{ix86}
    --enable-aesni \
%endif
    --with-capabilities=libcap

%make_build


%install
# strongSwan links its binaries with the runpath of its private library
# directory, below /opt here. check-rpaths calls any absolute runpath outside
# /lib, /usr/lib*, /usr/libexec and /usr/local/lib* "invalid" (0x0002); the
# path is absolute and owned by this package. Verified against rpm-build of
# Fedora 44 (check-rpaths-worker).
export QA_RPATHS=$(( 0x0002 ))
%make_install
find %{buildroot} -type f -name '*.la' -delete
# delete unwanted library files - no consumers, so no -devel package
rm %{buildroot}%{sw_prefix}/lib/ipsec/*.so
# upstream's unit collides with the strongswan package (name and alias)
rm %{buildroot}%{_unitdir}/strongswan.service
install -D -m 0644 %{SOURCE4} %{buildroot}%{_unitdir}/strongswan-fortigate.service
install -D -m 0644 %{SOURCE3} %{buildroot}%{sw_sysconfdir}/strongswan.conf
install -D -m 0644 %{SOURCE5} %{buildroot}%{_tmpfilesdir}/strongswan-fortigate.conf
install -d -m 0755 %{buildroot}%{sw_rundir}
install -d -m 0755 %{buildroot}%{_sbindir}
ln -s %{sw_prefix}/sbin/swanctl %{buildroot}%{_sbindir}/swanctl-fortigate
install -m 0755 %{SOURCE7} %{buildroot}%{_sbindir}/swanctl-fortigate-saml
install -d -m 0755 %{buildroot}%{sw_prefix}/lib/python/vici
install -m 0644 src/libcharon/plugins/vici/python/vici/*.py %{buildroot}%{sw_prefix}/lib/python/vici/


%post
%systemd_post strongswan-fortigate.service
%tmpfiles_create strongswan-fortigate.conf

%preun
%systemd_preun strongswan-fortigate.service

%postun
%systemd_postun_with_restart strongswan-fortigate.service


%files
%doc README NEWS swanctl-fortigate.conf.example
%license COPYING LICENSE.python-vici
%{sw_prefix}
%dir %attr(0755,root,root) %{sw_sysconfdir}
%config(noreplace) %{sw_sysconfdir}/*
%{_unitdir}/strongswan-fortigate.service
%{_tmpfilesdir}/strongswan-fortigate.conf
%{_sbindir}/swanctl-fortigate
%{_sbindir}/swanctl-fortigate-saml
%dir %{sw_rundir}


%changelog
