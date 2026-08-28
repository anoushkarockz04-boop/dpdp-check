#!/bin/sh
# Create the database on first boot. Loads the worked example only when
# DPDP_SEED=1, so a real deployment starts empty and a demo starts populated.
set -e
if [ ! -f "${DPDP_DB:-/srv/data/dpdp.db}" ]; then
  if [ "${DPDP_SEED}" = "1" ]; then
    echo "Loading the worked example..."
    python -m app.seed
  else
    python -c "from app import db; db.init(); print('Database created.')"
  fi
fi
exec "$@"
