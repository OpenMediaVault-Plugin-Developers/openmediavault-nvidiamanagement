#!/bin/sh
#
# This file is part of openmediavault-nvidiamanagement.
#
# openmediavault-nvidiamanagement is free software: you can redistribute it
# and/or modify it under the terms of the GNU General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or any later version.
#
# nas-deploy.sh <user@host>: run on the development machine. Copies the
# newest dist/*.deb into a private temporary directory on the NAS, checks
# its checksum and installs it. Needs SSH key access as root.
set -eu
NAS=${1:?usage: nas-deploy.sh user@host}
DEB=$(ls -t dist/openmediavault-nvidiamanagement_*_all.deb | head -1)
NAME=$(basename "$DEB")
case "$NAME" in
    *[!A-Za-z0-9._+-]*) echo "unexpected file name: $NAME" >&2; exit 1 ;;
esac
SUM=$(sha256sum "$DEB" 2>/dev/null || shasum -a 256 "$DEB")
SUM=${SUM%% *}
# A directory only root can enter, so nobody can swap the file in between.
DIR=$(ssh "$NAS" 'mktemp -d /var/tmp/nvidiamgmt-deploy.XXXXXXXX')
case "$DIR" in
    /var/tmp/nvidiamgmt-deploy.*) ;;
    *) echo "unexpected directory: $DIR" >&2; exit 1 ;;
esac
scp -q "$DEB" "$NAS:$DIR/$NAME"
ssh "$NAS" "cd '$DIR' && echo '$SUM  $NAME' | sha256sum -c - && \
  DEBIAN_FRONTEND=noninteractive apt-get install -y --reinstall './$NAME'; \
  status=\$?; rm -rf '$DIR'; systemctl is-active nvidiamgmtd || true; exit \$status"
