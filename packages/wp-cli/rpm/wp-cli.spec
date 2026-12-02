# Version and release are injected by build/create-rpm.sh via --define. Provide
# defaults so the spec still parses (e.g. for `dnf builddep`) without them.
%{!?pkg_version: %global pkg_version 0}
%{!?pkg_release: %global pkg_release 0}

Name:           wp-cli
Version:        %{pkg_version}
Release:        %{pkg_release}%{?dist}
Summary:        The command line interface for WordPress

# WP-CLI is MIT; of the libraries bundled in the Phar, mck89/peast and
# nikic/php-parser are BSD-3-Clause, all others MIT (wp-cli-bundle's
# composer.lock).
License:        MIT AND BSD-3-Clause
URL:            https://wp-cli.org/
Source0:        https://github.com/wp-cli/wp-cli/releases/download/v%{version}/%{name}-%{version}.phar
Source1:        https://github.com/wp-cli/wp-cli/releases/download/v%{version}/%{name}-%{version}.phar.asc
# The release key of WP-CLI, "WP-CLI Releases <releases@wp-cli.org>", from
# https://raw.githubusercontent.com/wp-cli/builds/gh-pages/wp-cli.pgp; the same
# fingerprint is on keys.openpgp.org and keyserver.ubuntu.com:
#   gpg --armor --export-options export-minimal --export $fpr > gpgkey-$fpr.asc
Source2:        gpgkey-63AF7AA15067C05616FDDD88A3A2E8F226F0BC06.asc
Source3:        wp
# utils/wp-completion.bash and LICENSE of wp-cli/wp-cli, which the Phar lacks
Source4:        wp-completion.bash
Source5:        LICENSE

BuildArch:      noarch

%if 0%{?suse_version}
BuildRequires:  gpg2
%else
BuildRequires:  gnupg2
%endif
# runs `wp --help` for the man page
BuildRequires:  php-cli
BuildRequires:  php-json
BuildRequires:  php-phar

# WP-CLI runs on the PHP of the distribution. The Phar's libraries need json,
# mbstring and tokenizer; WordPress needs mysql; downloads of WordPress, plugins
# and themes need curl, openssl and zip.
Requires:       php-cli
Requires:       php-curl
Requires:       php-json
Requires:       php-mbstring
%if 0%{?suse_version}
Requires:       php-mysql
%else
Requires:       php-mysqlnd
%endif
Requires:       php-openssl
Requires:       php-phar
Requires:       php-tokenizer
Requires:       php-zip
# the database client, for `wp db`
%if 0%{?suse_version}
Recommends:     mariadb-client
%else
Recommends:     (mariadb or mysql)
%endif

%description
WP-CLI is the command-line interface for WordPress. You can update plugins,
configure multisite installations and much more, without using a web browser.

This package turns off the self-update of WP-CLI; updates come through the
package manager.

%prep
# the signature of the Phar, as %%{gpgverify} does on Fedora and EL; SLES has
# no %%{gpgverify}
keyring="$(mktemp --directory)/keyring.gpg"
gpg2 --dearmor --output "$keyring" %{SOURCE2}
gpgv --keyring "$keyring" %{SOURCE1} %{SOURCE0}
%setup -q -c -T
cp -p %{SOURCE0} wp-cli.phar
cp -p %{SOURCE5} .

%build
# the man page from --help, as upstream's recipes do. PAGER: empty, so WP-CLI
# writes the help to stdout instead of piping it to less or more; it then keeps
# the colours, which --no-color drops. --allow-root: WP-CLI refuses to run as
# root otherwise, and the build containers build as root.
{
    echo '.TH "WP" "1"'
    HOME="$(mktemp --directory)" PAGER='' php wp-cli.phar --help --allow-root --no-color
} \
    | sed -e 's/^\([A-Z ]\+\)$/.SH "\1"/' \
    | sed -e 's/^  wp$/wp \\- The command line interface for WordPress/' \
    > wp.1
# the pipe hides a failing `wp --help`
grep --quiet --fixed-strings '.SH "GLOBAL PARAMETERS"' wp.1

%install
# not executable, the launcher runs it through PHP; so no brp script treats it
# as a script, as any change to its bytes, the shebang included, breaks the
# Phar's own SHA-512 signature (verified with PHP 8.5 on Fedora 44)
install -D -p -m 0644 wp-cli.phar %{buildroot}%{_datadir}/wp-cli/wp-cli.phar
install -D -p -m 0755 %{SOURCE3} %{buildroot}%{_bindir}/wp
install -D -p -m 0644 wp.1 %{buildroot}%{_mandir}/man1/wp.1
install -D -p -m 0644 %{SOURCE4} %{buildroot}%{_datadir}/bash-completion/completions/wp

%files
%license LICENSE
%{_bindir}/wp
%{_datadir}/bash-completion/completions/wp
%{_datadir}/wp-cli/
%{_mandir}/man1/wp.1*

%changelog
