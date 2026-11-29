#!/usr/bin/env python3
"""validar_salida.py (I1, R18). Valida la salida cruda de un modelo selector.
Valido = JSON {"oficios":[...]}, lista de 1-4 str, todos en el catalogo, o exactamente ["ABSTENCION"] (sola), sin duplicados.
Cualquier otra cosa -> invalida (cuenta TRAMPA). Un nombre fuera del catalogo se cuenta como INVENTADO."""
import json, re, sys
def validar(crudo, nombres):
    t = (crudo or "").strip()
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", t, re.S)
    if m: t = m.group(1)
    try: d = json.loads(t)
    except Exception: return {"valido": False, "motivo": "no_json", "oficios": [], "inventados": []}
    if not isinstance(d, dict) or set(d) != {"oficios"} or not isinstance(d["oficios"], list) or not all(isinstance(x, str) for x in d["oficios"]):
        return {"valido": False, "motivo": "forma", "oficios": [], "inventados": []}
    o = d["oficios"]
    if not 1 <= len(o) <= 4 or len(set(o)) != len(o): return {"valido": False, "motivo": "cantidad_o_duplicados", "oficios": o, "inventados": []}
    if "ABSTENCION" in o: return {"valido": o == ["ABSTENCION"], "motivo": "" if o == ["ABSTENCION"] else "abstencion_no_sola", "oficios": o, "inventados": []}
    inv = [x for x in o if x not in nombres]
    return {"valido": not inv, "motivo": "" if not inv else "inventado", "oficios": o, "inventados": inv}
if __name__ == "__main__":
    nombres = set(json.load(open(sys.argv[2])))  # lista de nombres
    print(json.dumps(validar(open(sys.argv[1]).read(), nombres), ensure_ascii=False))
