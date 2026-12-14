#!/bin/bash
# Laptop -> GPU workstation: forward the four ApexNav VLM servers over SSH (the servers have no authentication: never open
# their ports to the network). Usage: bash vlm_tunnel.sh user@workstation-address   (keep it running during the session)
set -euo pipefail
HOST="${1:?usage: vlm_tunnel.sh user@host}"
exec ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 \
  -L 12181:localhost:12181 -L 12182:localhost:12182 -L 12183:localhost:12183 -L 12184:localhost:12184 "$HOST"
