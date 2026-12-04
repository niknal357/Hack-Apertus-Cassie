#!/usr/bin/env bash
# Restart the demo-one backend on 127.0.0.1:8787 (Git Bash on Windows).
cd "$(dirname "$0")"
PID=$(netstat -ano | grep '127.0.0.1:8787 ' | grep LISTEN | awk '{print $5}' | head -1)
[ -n "$PID" ] && taskkill //PID "$PID" //F >/dev/null
sleep 1
PYTHONIOENCODING=utf-8 PYTHONUNBUFFERED=1 nohup ./.venv/Scripts/python -m uvicorn main:app --host 127.0.0.1 --port 8787 > server.log 2>&1 &
sleep 4
curl -s -m 5 http://127.0.0.1:8787/api/health
