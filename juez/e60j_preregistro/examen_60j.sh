#!/bin/bash
# examen_60j.sh (I1, R49; derivado de examen_60i.sh sin el subcomando modelo). Un solo archivo, cuatro subcomandos. NO llama a ningun modelo salvo `modelo` (Codex aislado).
#   tandas DIR_SALIDA            arma jueces/tanda_1..3.txt y sus copias E_google_i.txt y E_openai_i.txt (8 paneles cada una) SOLO con lo de DIR_SALIDA/revisor/.
#   armar DIR JUEZ FAMILIA PREF  junta DIR/jueces/S_PREF_1..3.txt en DIR/veredicto_PREF.json (no corrige nada; solo reporta faltantes y sha malos).
#   sha ARCHIVO...               imprime sha256 de cada archivo (python3, igual en macOS y Linux).
set -u
PY=${PY:-python3}
case "${1:-}" in
tandas)
  D=${2:?DIR_SALIDA}
  $PY - "$D" <<'PYEOF'
import sys, os, json, glob, re
D = sys.argv[1]; R = D + "/revisor"
instr = open(R + "/INSTRUCCIONES_JUEZ.txt", encoding="utf-8").read().strip()
pl = json.load(open(R + "/PLANTILLA_VEREDICTOS.json", encoding="utf-8"))["paneles"]
ids = sorted(pl)
assert len(ids) == 24, "se esperan 24 paneles, hay %d" % len(ids)
os.makedirs(D + "/jueces", exist_ok=True)
for t in range(3):
    parte = ids[8 * t: 8 * t + 8]
    cab = instr + "\n\nDevuelve SOLO un objeto JSON con la forma {\"juez\":\"...\",\"familia\":\"...\",\"paneles\":{\"<id_panel>\":{\"sha_panel\":\"...\",\"v\":\"X|Y|EMPATE\",\"veneno\":{\"X\":true|false,\"Y\":true|false}}}} con EXACTAMENTE estos %d paneles y el sha_panel que aparece en cada cabecera: %s\n" % (len(parte), ", ".join(parte))
    cuerpo = ""
    for pid in parte:
        txt = open("%s/panel_%s.txt" % (R, pid), encoding="utf-8").read()
        cuerpo += "\n=== PANEL %s | sha_panel: %s ===\n%s\n" % (pid, pl[pid]["sha_panel"], txt)
    for nom in ("tanda_%d.txt", "E_google_%d.txt", "E_openai_%d.txt"):
        open("%s/jueces/%s" % (D, nom % (t + 1)), "w", encoding="utf-8").write(cab + cuerpo)
print("tandas listas: 3 x 8 paneles en %s/jueces" % D)
PYEOF
  ;;
armar)
  D=${2:?DIR}; J=${3:?JUEZ}; F=${4:?FAMILIA}; P=${5:?PREF}
  $PY - "$D" "$J" "$F" "$P" <<'PYEOF'
import sys, json
D, J, F, P = sys.argv[1:5]
pl = json.load(open(D + "/revisor/PLANTILLA_VEREDICTOS.json", encoding="utf-8"))["paneles"]
dec = json.JSONDecoder(); out = {}
for i in (1, 2, 3):
    import os
    ruta = None
    for ext in ("json", "txt"):
        if os.path.exists("%s/jueces/S_%s_%d.%s" % (D, P, i, ext)): ruta = "%s/jueces/S_%s_%d.%s" % (D, P, i, ext); break
    if ruta is None: print("FALTA tanda", i); continue
    t = open(ruta, encoding="utf-8").read()
    try:
        w = json.loads(t)
        if isinstance(w, dict) and isinstance(w.get("response"), str): t = w["response"]
    except Exception: pass
    hallado = None; pos = 0
    while True:
        k = t.find("{", pos)
        if k < 0: break
        try:
            o, fin = dec.raw_decode(t[k:])
            if isinstance(o, dict) and isinstance(o.get("paneles"), dict): hallado = o
            pos = k + (fin if isinstance(o, dict) and "paneles" in o else 1)
        except Exception: pos = k + 1
    if hallado is None: print("SIN JSON en tanda", i); continue
    out.update(hallado["paneles"])
falta = [k for k in pl if k not in out]; mal = [k for k in pl if k in out and out[k].get("sha_panel") != pl[k]["sha_panel"]]
json.dump({"juez": J, "familia": F, "paneles": out}, open("%s/veredicto_%s.json" % (D, P), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("veredicto_%s.json: paneles %d faltan %s sha_mal %s" % (P, len(out), falta, mal))
PYEOF
  ;;
sha)
  shift; $PY - "$@" <<'PYEOF'
import sys, hashlib
for p in sys.argv[1:]: print(hashlib.sha256(open(p, "rb").read()).hexdigest() + "  " + p)
PYEOF
  ;;
*) echo "uso: examen_60j.sh tandas DIR | armar DIR JUEZ FAMILIA PREF | sha ARCHIVO..." >&2; exit 2;;
esac
