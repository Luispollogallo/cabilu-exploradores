#!/bin/bash
# Modelo SIN herramientas ni acceso a disco: Claude Haiku con --tools "" desde una carpeta vacia; solo imprime la respuesta.
d=$(mktemp -d); cd "$d" && timeout 280 claude -p --model haiku --tools "" --no-session-persistence --disable-slash-commands --output-format json 2>/dev/null | /opt/homebrew/opt/python@3.14/bin/python3.14 -c 'import sys,json
for l in sys.stdin:
    l=l.strip()
    if l.startswith("{"):
        j=json.loads(l); print(j.get("result","")); break'
