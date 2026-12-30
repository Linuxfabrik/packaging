# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).


## [Unreleased]

### Breaking Changes

* fail2ban on Debian 12 and Ubuntu 22.04: after the update from the distribution package, fail2ban bans through nftables instead of iptables, as upstream does since 1.1.0 and Debian 13 and Ubuntu 24.04 already do, and the package pulls in nftables. To keep iptables, set `banaction = iptables-multiport` and `banaction_allports = iptables-allports` in the `[DEFAULT]` section of `/etc/fail2ban/jail.local`.

### Added

* acme.sh packages for RHEL 8 to 10, Fedora, SLES and openSUSE Leap 15 and 16, Debian 12 and 13 and Ubuntu 22.04 to 26.04, with all DNS API, deploy and notify hooks; acme.sh no longer upgrades itself, updates come through the package manager.
* curaLINE Client packages (`swisscom-schweiz-ag-cdr-client`) for RHEL 8 to 10, Fedora, SLES and openSUSE Leap 15 and 16, Debian 12 and 13 and Ubuntu 22.04 to 26.04 (x86_64), repacked from Swisscom's release, with a static service account and the UI split off into `swisscom-schweiz-ag-cdr-client-gui` (not on RHEL 8 and SLES 15); they update hosts that installed Swisscom's .deb and keep its configuration.
* Build pipeline that turns Linuxfabrik's own and third-party software into RPM and DEB packages for EL, Fedora, SLES, Debian and Ubuntu.
* DEB packages carry the target distro in their version (e.g. `4.5.8-1+debian13`), so each suite gets its own build.
* exoscale-cli (`exo`) packages for RHEL 8 to 10, Fedora, SLES and openSUSE Leap 15 and 16, Debian 12 and 13 and Ubuntu 22.04 to 26.04, built from source; they replace the upstream RPM mirrored under repo.linuxfabrik.ch/exoscale/cli and update hosts that installed it.
* fail2ban packages for RHEL 8 to 10, Fedora 44 and 45, SLES and openSUSE Leap 15 and 16, Debian 12 and 13 and Ubuntu 22.04 to 26.04, built from the latest upstream release instead of the older one the distributions ship; they update the distribution package in place, and every release has to pass the upstream test cases of all filters before it is published.
* Fedora 45 packages of everything built for Fedora 44 (acme.sh, curaLINE Client, exoscale-cli, FirewallFabrik, glances, Grafana gcx, `linuxfabrik-release`).
* FirewallFabrik packages for RHEL 10, Fedora 44, Debian 13 and Ubuntu 26.04, split into the compilers (`linuxfabrik-firewallfabrik`) and the GUI (`linuxfabrik-firewallfabrik-gui`), with man pages; they replace the `firewallfabrik` packages from mirror.plustech.de.
* glances packages for RHEL 10, Fedora 44 and 45, SLES and openSUSE Leap 16, Debian 12 and 13 and Ubuntu 24.04 and 26.04, with the web server; they update the older glances of the distribution.
* Grafana gcx packages (`grafana-gcx`) for RHEL 8 to 10, Fedora, SLES and openSUSE Leap 15 and 16, Debian 12 and 13 and Ubuntu 22.04 to 26.04, built from source, with shell completions; usage telemetry and the check for new releases on GitHub are off.
* Linuxfabrik Monitoring Plugins packages for RHEL 8 to 10, Fedora 44 and 45, SLES and openSUSE Leap 15 and 16, Debian 11 to 13 and Ubuntu 22.04 to 26.04; they replace the packages from repo.linuxfabrik.ch/monitoring-plugins/. Until 2026-12-31 they are published there as well (except Fedora, which it never served), so hosts that still use it get the updates; switch them to `linuxfabrik-release` before that date.
* `linuxfabrik-release` sets up the Linuxfabrik repository with one install command, for RHEL 8 to 10, Fedora, SLES and openSUSE Leap 15 and 16, Debian 11 to 13 and Ubuntu 22.04 to 26.04.
* New upstream releases are packaged and published automatically, first to the `testing` channel and after seven days to `release`.
* One signed repository per distribution for all Linuxfabrik packages on repo.linuxfabrik.ch, with signed metadata for `repo_gpgcheck=1`.
* Packages are built and smoke-tested for aarch64 (arm64) as well, natively on arm64 build machines.
* pngquant packages for RHEL 10, which neither the distribution nor EPEL 10 ships, built from Fedora's recipe.
* strongSwan packages for FortiGate VPNs (`strongswan-fortigate`) for Fedora 44 and 45, for dial-up tunnels with a second factor by email or a network ID; they install next to the distribution's strongSwan.
* `strongswan-fortigate`: `swanctl-fortigate-saml` connects to FortiGate dial-up tunnels with SAML login (single sign-on in the browser).
* Syft packages (`syft`) for RHEL 8 to 10, Fedora, SLES and openSUSE Leap 15 and 16, Debian 12 and 13 and Ubuntu 22.04 to 26.04, built from source, with shell completions; the check for new releases at anchore.io is off, and they update hosts that installed upstream's RPM or DEB.
* The published packages are scanned daily for known vulnerabilities in the dependencies they bundle, such as Go modules and the Python venv of the Monitoring Plugins.
* Packages are built for a distribution release until six months after its vendor stops shipping free updates, giving one more maintenance window.
* wkhtmltopdf packages (`wkhtmltox`) for RHEL 10, repacked from upstream's final RHEL 9 build with patched Qt; they update hosts that installed upstream's RPM. Upstream is archived, so render trusted HTML only.
* WP-CLI packages (`wp-cli`) for RHEL 8 to 10, Fedora, SLES and openSUSE Leap 15 and 16, Debian 12 and 13 and Ubuntu 22.04 to 26.04, with man page and shell completion; WP-CLI no longer updates itself, and the packages update hosts that installed the EPEL, Fedora or openSUSE package.

### Changed

* glances: Debian 12 and Ubuntu 24.04 stay on glances 4.5.9, the web server of glances 5 needs a newer pydantic than they ship.
* `linuxfabrik-release`: if repo.linuxfabrik.ch cannot be reached, dnf skips the Linuxfabrik repositories with a warning instead of failing.
* `linuxfabrik-release`: new packages show up within six hours with dnf and within ten minutes with zypper. Before, dnf took up to two days, and zypper needed a manual `zypper refresh`.
* `linuxfabrik-release`: unattended dnf runs such as `dnf-makecache.service` work right after the installation. The check of the repository metadata signature (`repo_gpgcheck`) is off, packages are still signature-checked.
* Linuxfabrik Monitoring Plugins: the venv of the plugins comes without pip, which the plugins do not use.

### Deprecated

* The separate Monitoring Plugins repository below repo.linuxfabrik.ch/monitoring-plugins/ is switched off on 2026-12-31; set up hosts with `linuxfabrik-release`, which serves the Monitoring Plugins as well.

### Fixed

* Linuxfabrik Monitoring Plugins: the plugins keep working when `python3` on the host is switched to another Python version, for example with `alternatives` ([#1815](https://github.com/Linuxfabrik/monitoring-plugins/issues/1815)).
* RPM packages carry a changelog entry for their own version instead of a fixed one.
* The start page of repo.linuxfabrik.ch lists Debian releases in version order (11, 12, 13) instead of by codename.
* The start page of repo.linuxfabrik.ch no longer shows an older testing version next to a newer release.

[Unreleased]: https://github.com/Linuxfabrik/packaging/commits/main
