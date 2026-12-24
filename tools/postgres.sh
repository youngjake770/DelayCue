#!/usr/bin/env bash
# Native synthetic runtime. Only setup fetches packages, and no package
# maintainer scripts run. Tested on Debian 13 amd64 with libpq5 and libicu76.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd -P)
build=$root/build
bin=$build/pg/bin
fail() { echo "$*" >&2; exit 1; }
[[ $EUID != 0 ]] || fail 'Run as an unprivileged user.'

# SHA256s from Debian trixie and Postgres trixie-pgdg Packages indexes.
extract() {
    local hash=$1 url=$2 package="$build/pg-cache/$1.deb"
    if [[ ! -f $package ]]; then
        curl --proto '=https' --proto-redir '=https' -fsSL --retry 2 -o "$package.part" "$url"
        echo "$hash  $package.part" | sha256sum --check -
        mv "$package.part" "$package"
    fi
    echo "$hash  $package" | sha256sum --check -
    dpkg-deb -x "$package" "${3:-$prefix}"
}
if [[ ${1:-} == setup ]]; then
    [[ $(dpkg --print-architecture) == amd64 ]] || fail 'Native packages require Debian amd64.'
    mkdir -p "$build/pg-cache"
    prefix=$build/pg-cache/17.12-vector-0.8.7
    debian=https://deb.debian.org/debian/pool/main/p/postgresql-17
    pgdg=https://apt.postgresql.org/pub/repos/apt/pool/main/p/pgvector
    extract 72443dcedfa0bdfa79dafdf414c18498b89929eeee1555e987c87154f3082fea "$debian/postgresql-17_17.12-0+deb13u1_amd64.deb"
    extract 53466b127f3f6e95c7a30352db7fcdd7b83d2143a03efbdcd005032b5047aa83 "$debian/postgresql-client-17_17.12-0+deb13u1_amd64.deb"
    extract 7ef4410abe7a4d6665163dc2768f173f1e09a0ab354573d2982cd332f1a987c6 "$pgdg/postgresql-17-pgvector_0.8.7-2.pgdg13%2B1_amd64.deb"
    # Use the previous official catalog installer only for the isolated upgrade
    # test. Never replace the pinned server library or its extension control file.
    archive=https://apt-archive.postgresql.org/pub/repos/apt/pool/main/p/pgvector
    extract ab157deb5eeef3233f7f3ad4dc5c21e20ee8608c4741c58b859a26ffd2212aed "$archive/postgresql-17-pgvector_0.8.6-1.pgdg13%2B2_amd64.deb" "$build/pg-cache/legacy"
    extension=usr/share/postgresql/17/extension
    install -m 0644 "$build/pg-cache/legacy/$extension/vector--0.8.6.sql" "$prefix/$extension/"
    ln -sfnT "pg-cache/${prefix##*/}/usr/lib/postgresql/17" "$build/pg"
    "$bin/postgres" -V
    "$bin/pg_dump" -V
    exit
fi

[[ $# == 2 && ( $1 == start || $1 == stop ) ]] || fail "Usage: $0 setup | start /private/dir | stop /private/dir"
[[ -x $bin/pg_ctl ]] || fail 'Run tools/postgres.sh setup first.'
# pg_ctl accepts server options as a command string. Restrict the socket path.
dir=$2
[[ $dir =~ ^/[a-zA-Z0-9_./-]+$ && $dir == "$(realpath -m "$dir")" && ${#dir} -le 93 ]] ||
    fail 'Use a short absolute directory without symlinks or special characters.'
data=$dir/cluster
if [[ $1 == start ]]; then mkdir -p -- "$dir"; fi
[[ -O $dir && $(stat -c %a "$dir") == 700 ]] || fail "Use a private, owner-only directory (0700)."
if [[ $1 == start && ! -e $data ]]; then
    TZ=UTC "$bin/initdb" -D "$data" --locale=C --encoding=UTF8 --username=postgres \
        --auth-local=trust --auth-host=reject --data-checksums >/dev/null
    touch "$data/.delaycue-synthetic"
fi
[[ ! -L $data && -O $data && -f $data/.delaycue-synthetic ]] || fail 'Unrecognized synthetic cluster.'
if [[ $1 == stop ]]; then
    "$bin/pg_ctl" -D "$data" -m fast -w stop
elif ! "$bin/pg_ctl" -D "$data" status >/dev/null; then
    "$bin/pg_ctl" -D "$data" -l "$dir/server.log" -w start \
        -o "-p 5432 -k $dir -c listen_addresses= -c unix_socket_permissions=0700 -c timezone=UTC -c jit=off -c log_min_messages=panic -c log_min_error_statement=panic -c log_parameter_max_length_on_error=0"
fi
