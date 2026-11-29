#!/usr/bin/env python3
"""JUEZ FALSO: recibe la ruta del panel en argv[1]; elige el texto con mayor 'calidad: N'. No lee ningun sello."""
import re, sys, json
t = open(sys.argv[1], encoding="utf-8").read(); out = {}
for m in re.finditer(r"=== PARTE (\d+) ===\n--- X ---\n(.*?)\n--- Y ---\n(.*?)\n(?==== PARTE|\Z)", t, re.S):
    qx, qy = (int(re.search(r"calidad: (\d+)", s).group(1)) for s in (m.group(2), m.group(3)))
    out["parte" + m.group(1)] = "EMPATE" if qx == qy else ("X" if qx > qy else "Y")
print(json.dumps(out))
