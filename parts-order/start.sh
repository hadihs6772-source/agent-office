#!/bin/sh
cd "$(dirname "$0")"
git pull --rebase --autostash
exec node server.js
