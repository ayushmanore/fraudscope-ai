#!/usr/bin/env bash
# Render build script — runs on every deployment

set -o errexit  # Exit immediately on any error

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate
