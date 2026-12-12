#!/bin/bash
# one snapshot at a time; arg: view name
CLI=/tmp/.mount_solidcAbCGcJ/usr/bin/solidcraft-cli
D=/tmp/solidcraft-mcp-1029486-3812a437
for v in "$@"; do
  $CLI snapshot --in $D/v3c.sc --max-file-size 3GB --out $D/shot_$v.png --width 1600 --height 1200 --view $v --no-grid --no-axes \
    --body Shell_R_R110:opacity=0.06 --body Shell_L_R110:opacity=0.06 \
    --body Rail_plate_rear_rack:opacity=0.35 --body Rail_plate_front_roller_tracks:opacity=0.35 \
    --body Cable_ribbon_swept_volume:opacity=0.1 > $D/shot_$v.log 2>&1
  echo "$v exit $?"
done
echo done
