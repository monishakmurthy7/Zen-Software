#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python src/manage.py collectstatic --no-input
python src/manage.py migrate

# Load the demo data only on the first deploy (empty database)
if python src/manage.py shell -c "import sys; from django.contrib.auth import get_user_model; sys.exit(0 if get_user_model().objects.exists() else 1)"; then
  echo "Database already has data, skipping loaddata"
else
  python src/manage.py loaddata data.json
fi

# Re-attach the photos on every deploy
python src/manage.py attach_photos --force