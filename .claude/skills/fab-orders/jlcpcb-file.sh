#!/bin/bash
# File what jlcpcb-harvest.js saved: wait until <count> files for <batch> are
# in ~/Downloads (details included), then move each
#   jlc__<batch>__<item>__<name>  to  <data>/orders/jlcpcb/<batch>/<item>/<name>
#   jlc__<batch>__details.txt     to  <data>/orders/jlcpcb/<batch>/details.txt
# Empty files (JLCPCB no longer has them) are dropped.
#
# usage: jlcpcb-file.sh <batch> <count>
# <data> is the private data repository, beside hardware/ by default.
set -u
batch=$1 count=$2
here=$(cd "$(dirname "$0")" && pwd)
dest=${TAG_DATA:-$here/../../../../data}/orders/jlcpcb
dl=${DOWNLOADS:-$HOME/Downloads}

for _ in $(seq 60); do
  n=$(ls "$dl" | grep "^jlc__${batch}__" | grep -vc crdownload)
  [ "$n" -ge "$count" ] && break
  sleep 0.5
done
echo "$batch: $n of $count arrived"

for f in "$dl"/jlc__"${batch}"__*; do
  [ -e "$f" ] || continue
  case "$f" in *.crdownload) continue ;; esac
  rest=${f##*/jlc__${batch}__}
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
