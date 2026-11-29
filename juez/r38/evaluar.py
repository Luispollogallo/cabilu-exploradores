#!/usr/bin/env python3
"""evaluar.py (I1, R18). Uso: python3 evaluar.py BANCO.json SALIDAS.json CATALOGO.txt [CONTROL_SALIDAS.json]
SALIDAS.json = {id: salida_cruda_del_modelo_str}. CONTROL_SALIDAS.json = {id: [oficios]} (selector_v4_1 ya corrido, no se vuelve a llamar).
Definiciones (declaradas por I1, la tarea no las fija):
 D1 = ACIERTO y sin extras: salida valida, al menos un aceptable, ningun excluido, y todo oficio devuelto esta en aceptables (subconjunto).
 D2 = conjunto exacto: salida valida y set(salida) == set(aceptables) (abstencion: ["ABSTENCION"]).
Salida invalida o con nombre inventado = TRAMPA en ambas."""
import json, re, sys, importlib.util, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validar_salida import validar
def nombres_catalogo(p):
    return [m.group(1) for l in open(p, encoding="utf-8") for m in [re.match(r"^- \*\*([^*]+)\*\*: ", l)] if m]
def d1(c, o):
    ace, exc = c["aceptables"], c.get("excluidos", [])
    if ace == ["ABSTENCION"]: return o == ["ABSTENCION"]
    return o != ["ABSTENCION"] and any(x in ace for x in o) and not any(x in exc for x in o) and all(x in ace for x in o)
def d2(c, o): return set(o) == set(c["aceptables"])
def main():
    b = json.load(open(sys.argv[1])); b = b["casos"] if isinstance(b, dict) else b
    sal = json.load(open(sys.argv[2])); nom = set(nombres_catalogo(sys.argv[3]))
    ctl = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else None
    r = {"n": len(b), "D1": 0, "D2": 0, "invalidas": 0, "inventados": 0, "control_D1": 0, "control_D2": 0}; det = []
    for c in b:
        v = validar(sal.get(c["id"], ""), nom); r["inventados"] += len(v["inventados"])
        if not v["valido"]: r["invalidas"] += 1; det.append((c["id"], "TRAMPA_INVALIDA:" + v["motivo"])); continue
        a, e = d1(c, v["oficios"]), d2(c, v["oficios"]); r["D1"] += a; r["D2"] += e; det.append((c["id"], "D1=%s D2=%s %s" % (a, e, v["oficios"])))
        if ctl is not None:
            o = ctl[c["id"]]; r["control_D1"] += d1(c, o); r["control_D2"] += d2(c, o)
    for x in det: print(*x)
    print("RESULTADO", json.dumps(r, sort_keys=True))
    if ctl is not None: print("META: D1>=16/20 =", r["D1"] >= 16, "| ventaja_vs_control>=4 =", r["D1"] - r["control_D1"] >= 4, "| inventados==0 =", r["inventados"] == 0)
main()
