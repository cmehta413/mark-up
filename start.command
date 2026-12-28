#!/bin/sh
# Starts Mark Up with the first Python that is new enough. The one that comes with macOS often is not.
cd "$(dirname "$0")" || exit 1
for python in python3 python3.14 python3.13 python3.12 python3.11 python3.10 \
  /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
  if "$python" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    exec "$python" server.py "$@"
  fi
done
echo "Mark Up needs Python 3.10 or newer. Get it from https://www.python.org/downloads/ and run this again."
exit 1
