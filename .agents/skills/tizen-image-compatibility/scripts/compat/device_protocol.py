"""Fixed read-only SDB operations. Legacy privileged/staging admission is unchanged."""
from .sdb_protocol import SESSION,BIND

ADMIT=SESSION+r'''
arch=$1; source=$2; build=$3; loader=$4
[ "$(uname -m)" = "$arch" ]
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
 MACHINE_ID) value=$(cat /etc/machine-id);;
 SDB_SERIAL) value='';;
 *) exit 1;;
esac
if [ "$source" != SDB_SERIAL ]; then
 [ -n "$value" ]; x=$(printf %s "$value" | sha256sum); printf 'DEVICE=%s\n' "${x%% *}"
fi
x=$(sha256sum "$loader")
printf 'ARCH=%s\nBUILD=%s\nLOADER=%s\n' "$arch" "$build" "${x%% *}"
printf 'CAPS=%s\n' "$(awk '/^CapEff:/ {print $2}' /proc/self/status)"
for tool in find stat sha256sum base64 od timeout readlink; do command -v "$tool" >/dev/null; done
'''

INVENTORY=BIND+r'''
root=$1; size=$2; duration=$3
root=$(readlink -f -- "$root")
[ -d "$root" ] || exit 0
exec timeout -k 2 "$duration" find "$root" -xdev -type f -size "${size}c" -exec sh -c '
 for p do
  [ -r "$p" ] && [ ! -L "$p" ] || exit 1
  x=$(sha256sum "$p") || exit 1
  n=$(stat -c %s "$p") || exit 1
  q=$(printf %s "$p" | base64 -w0) || exit 1
  printf "ENTRY|%s|%s|%s\n" "${x%% *}" "$n" "$q"
 done
' sh {} +
'''

IDENTITY=BIND+r'''
p=$1
[ -f "$p" ] && [ ! -L "$p" ] && [ "$(readlink -f -- "$p")" = "$p" ]
x=$(sha256sum "$p")
printf 'SHA=%s\nSIZE=%s\n' "${x%% *}" "$(stat -c %s "$p")"
'''

CPU=BIND+r'''
arch=$1
printf 'CPUINFO=%s\n' "$(head -c 262144 /proc/cpuinfo | base64 -w0)"
case "$arch" in armv7l) width=4;; aarch64) width=8;; *) exit 1;; esac
printf 'AUXV=%s\n' "$(od -An -v -tu$width /proc/self/auxv | base64 -w0)"
'''


def name(value):
    for key in ('ADMIT','INVENTORY','IDENTITY','CPU'):
        if globals()[key]==value:return key
    return 'UNRECOGNIZED'
