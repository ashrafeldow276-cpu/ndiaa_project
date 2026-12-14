#!/usr/bin/env bash
# تشغيل نظام نداء محلياً (Linux / macOS)
cd "$(dirname "$0")"
if [ ! -x ".venv/bin/python" ]; then
  python3 -m venv .venv
  .venv/bin/python -m pip install -r requirements.txt
fi
[ -f .env ] || cp .env.example .env
( sleep 3; (xdg-open http://127.0.0.1:5000/presentation || open http://127.0.0.1:5000/presentation) >/dev/null 2>&1 ) &
.venv/bin/python app.py
