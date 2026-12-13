#!/usr/bin/env bash
# Starts backend (8000) and frontend (5173). Ctrl+C stops both.
cd "$(dirname "$0")"
(cd backend && python -m app.seed && uvicorn app.main:app --reload --port 8000) & B=$!
trap "kill $B" EXIT
cd frontend && npm run dev
