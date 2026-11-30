#!/bin/sh
cd "$(dirname "$0")"
exec python3 web/server.py "$@"
