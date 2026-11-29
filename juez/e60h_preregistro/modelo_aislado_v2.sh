#!/bin/bash
# Modelo aislado v2 (R60): Claude Haiku sin herramientas, carpeta vacia, SIN settings ni CLAUDE.md (--setting-sources ""). Imprime solo la respuesta.
d=$(mktemp -d); cd "$d" && timeout 280 claude -p --model haiku --tools "" --setting-sources "" --no-session-persistence --disable-slash-commands --output-format json 2>/dev/null | /opt/homebrew/opt/python@3.14/bin/python3.14 -c 'import sys,json
for l in sys.stdin:
    l=l.strip()
    if l.startswith("{"):
        j=json.loads(l); print(j.get("result","")); break'
