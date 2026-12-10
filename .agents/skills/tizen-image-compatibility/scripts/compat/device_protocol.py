"""Fixed read-only SDB operations. Legacy privileged/staging admission is unchanged."""
from .sdb_protocol import SESSION,BIND

# Producer-only parsing. Never apply this to an incoming ENTRY digest.
DIGEST_FIELD=r'''
s256(){ set -f; set -- $1; d=${1-}; [ ${#d} = 64 ] || return 1; case $d in *[!0-9a-f]*)return 1;;esac; printf %s "$d"; }
'''

ADMIT=SESSION+DIGEST_FIELD+r'''
arch=$1; source=$2; build=$3; loader=$4
printf 'KERNEL=%s\n' "$(uname -m)"
seen=0
for f in /etc/os-release /etc/tizen-release; do
 [ -r "$f" ] || continue
 value=$(sed -n 's/^BUILD_ID=//p' "$f" | tr -d '\042\047')
 [ "$value" = "$build" ] || exit 1
 seen=1
done
[ "$seen" = 1 ]
case "$source" in
 CPUINFO_SERIAL) value=$(awk -F: '/^Serial[[:space:]]*:/ {gsub(/[[:space:]]/,"",$2);print $2;exit}' /proc/cpuinfo);;
 MACHINE_ID) [ -r /etc/machine-id ] || { printf 'ADMISSION_REASON=MACHINE_ID_UNAVAILABLE\n'; exit 1; }; value=$(cat /etc/machine-id);;
 SDB_SERIAL) value='';;
 *) exit 1;;
esac
if [ "$source" != SDB_SERIAL ]; then
 [ -n "$value" ]; x=$(printf %s "$value" | sha256sum); d=$(s256 "$x"); printf 'DEVICE=%s\n' "$d"
fi
printf 'LOADER_ELF=%s\n' "$(od -An -v -tu1 -N20 "$loader" | tr '\n' ' ')"
x=$(sha256sum "$loader"); d=$(s256 "$x")
printf 'ARCH=%s\nBUILD=%s\nLOADER=%s\n' "$arch" "$build" "$d"
printf 'CAPS=%s\n' "$(awk '/^CapEff:/ {print $2}' /proc/self/status)"
awk '/^CapPrm:/ {print "CAPS_PRM="$2} /^CapInh:/ {print "CAPS_INH="$2} /^CapAmb:/ {print "CAPS_AMB="$2} /^NoNewPrivs:/ {print "NO_NEW_PRIVS="$2}' /proc/self/status
for tool in find stat sha256sum base64 od timeout readlink env; do command -v "$tool" >/dev/null; done
'''

INVENTORY=BIND+r'''
root=$1; size=$2; duration=$3
root=$(readlink -f -- "$root")
[ -d "$root" ] || exit 0
exec timeout -k 2 "$duration" find "$root" -xdev -type f -size "${size}c" -exec /bin/sh -c '
'''+DIGEST_FIELD+r'''
 for p do
  [ -r "$p" ] && [ ! -L "$p" ] || { printf "UNREADABLE=1\n"; continue; }
  x=$(sha256sum "$p") || { printf "UNREADABLE=1\n"; continue; }
  d=$(s256 "$x") || { printf "UNREADABLE=1\n"; continue; }
  n=$(stat -c %s "$p") || { printf "UNREADABLE=1\n"; continue; }
  q=$(printf %s "$p" | base64 -w0) || { printf "UNREADABLE=1\n"; continue; }
  printf "ENTRY|%s|%s|%s\n" "$d" "$n" "$q"
 done
' sh {} +
'''

IDENTITY=BIND+DIGEST_FIELD+r'''
p=$1
[ -f "$p" ] && [ ! -L "$p" ] && [ "$(readlink -f -- "$p")" = "$p" ]
x=$(sha256sum "$p"); d=$(s256 "$x")
printf 'SHA=%s\nSIZE=%s\n' "$d" "$(stat -c %s "$p")"
'''

CPU=BIND+r'''
arch=$1
reader=$(command -v od)
printf 'AUXV_ELF_CLASS=%s\n' "$(od -An -v -tu1 -j4 -N1 "$reader" | tr -d '[:space:]')"
printf 'CPUINFO=%s\n' "$(head -c 262144 /proc/cpuinfo | base64 -w0)"
case "$arch" in armv7l) width=4;; aarch64) width=8;; *) exit 1;; esac
printf 'AUXV=%s\n' "$(od -An -v -tu$width /proc/self/auxv | base64 -w0)"
'''


# The loader is pinned at admission. No target-selected interpreter, preload,
# audit hook or writable working directory enters either operation.
LOADER_LIST=BIND+r'''
loader=$1; target=$2; duration=$3
unset LD_PRELOAD LD_AUDIT LD_LIBRARY_PATH LD_BIND_NOW LD_WARN LD_TRACE_LOADED_OBJECTS
cd /
[ ! -w . ]
exec timeout -k 2 "$duration" "$loader" --list "$target" 2>&1
'''

LOADER_RELOCATE=BIND+r'''
loader=$1; target=$2; duration=$3
unset LD_PRELOAD LD_AUDIT LD_LIBRARY_PATH LD_BIND_NOW LD_WARN LD_TRACE_LOADED_OBJECTS
cd /
[ ! -w . ]
exec timeout -k 2 "$duration" env LD_TRACE_LOADED_OBJECTS=1 LD_BIND_NOW=1 LD_WARN=1 "$loader" "$target" 2>&1
'''


ADMIT='\n'.join(line.lstrip() for line in ADMIT.splitlines() if line.strip())+'\n'

def name(value):
    for key in ('ADMIT','INVENTORY','IDENTITY','CPU','LOADER_LIST','LOADER_RELOCATE'):
        if globals()[key]==value:return key
    return 'UNRECOGNIZED'
