#!/bin/bash
# File what jlcpcb-harvest.js or pcbway-harvest.js saved: wait until <count>
# files for <order> are in ~/Downloads (details included), then move each
#   <prefix>__<order>__<item>__<name>  to  <data>/orders/<fab>/<order>/<item>/<name>
#   <prefix>__<order>__details.txt     to  <data>/orders/<fab>/<order>/details.txt
# where <prefix> is jlc for jlcpcb and the fab's name otherwise. Empty files
# (the fab no longer has them) are dropped.
#
# usage: fab-file.sh <fab> <order> <count>     fab: jlcpcb or pcbway
# <data> is the private data repository, beside hardware/ by default.
set -u
fab=$1 batch=$2 count=$3
pre=$fab; [ "$fab" = jlcpcb ] && pre=jlc
here=$(cd "$(dirname "$0")" && pwd)
dest=${TAG_DATA:-$here/../../../../data}/orders/$fab
dl=${DOWNLOADS:-$HOME/Downloads}

for _ in $(seq 60); do
  n=$(ls "$dl" | grep "^${pre}__${batch}__" | grep -vc crdownload)
  [ "$n" -ge "$count" ] && break
  sleep 0.5
done
echo "$batch: $n of $count arrived"

for f in "$dl"/"${pre}__${batch}"__*; do
  [ -e "$f" ] || continue
  case "$f" in *.crdownload) continue ;; esac
  rest=${f##*/${pre}__${batch}__}
  if [[ "$rest" == *__* ]]; then d="$dest/$batch/${rest%%__*}"; name=${rest#*__}
  else d="$dest/$batch"; name=$rest; fi
  # Chrome renames a repeated download "name (1).ext"
  name=$(echo "$name" | sed -E 's/ \([0-9]+\)(\.[^.]*)$/\1/')
  if [ ! -s "$f" ]; then echo "empty, dropped: $batch/${rest}"; rm "$f"; continue; fi
  mkdir -p "$d"
  if [ -e "$d/$name" ] && ! cmp -s "$f" "$d/$name" && [ "$name" != details.txt ]; then
    echo "DIFFERS, left in $dl: $d/$name"; continue
  fi
  mv "$f" "$d/$name"
done
find "$dest/$batch" -type f | sed "s|$dest/||" | sort
