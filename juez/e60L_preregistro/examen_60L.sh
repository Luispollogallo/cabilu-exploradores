#!/bin/bash
# examen_60L.sh (I1, R52; deriva de examen_60j.sh). NO llama a ningun modelo salvo `gemini` y `gemini_prueba` (agy).
#   tandas DIR            arma DIR/jueces/E_google_i.txt y E_openai_i.txt con tandas de 8 paneles, SOLO con lo de DIR/revisor/ (principales + control).
#   armar DIR JUEZ FAM PREF   junta DIR/jueces/S_PREF_i.(json|txt) en DIR/veredicto_PREF.json. NO pide ni compara sha (lo pone el corredor); reporta faltantes y paneles sin codigo de 6 caracteres. No corrige nada.
#   sha ARCHIVO...        sha256 de cada archivo.
#   gemini DIR            corre agy sobre E_google_i.txt con HOME TEMPORAL dentro de DIR (el log de agy cae dentro de W), copia SOLO los archivos de credencial listados en GEMINI_AUTH (por defecto .gemini/oauth_creds.json:.gemini/settings.json), borra el HOME temporal al terminar.
#   gemini_prueba DIR     panel sintetico (codigo conocido) por el MISMO armado y la MISMA invocacion; exige JSON valido con el codigo. rc 0 = OK, 9 = falla.
set -u
PY=${PY:-python3}; REAL_HOME=${REAL_HOME:-$HOME}
AGY=${AGY:-$REAL_HOME/.gemini/bin/agy}; GEMINI_MODEL=${GEMINI_MODEL:-Gemini 4 Hydrogen (Medium)}; GEMINI_AUTH=${GEMINI_AUTH:-.gemini/oauth_creds.json:.gemini/settings.json}
tandas_py() { $PY - "$1" <<'PYEOF'
import sys, os, json
D = sys.argv[1]; R = D + "/revisor"
instr = open(R + "/INSTRUCCIONES_JUEZ.txt", encoding="utf-8").read().strip()
ids = sorted(json.load(open(R + "/PLANTILLA_VEREDICTOS.json", encoding="utf-8"))["paneles"])
os.makedirs(D + "/jueces", exist_ok=True)
n = (len(ids) + 7) // 8
for t in range(n):
    parte = ids[8 * t: 8 * t + 8]
    cab = instr + "\n\nDevuelve SOLO un objeto JSON con la forma indicada, con EXACTAMENTE estos %d paneles y el CODIGO_PANEL que aparece en cada uno: %s\n" % (len(parte), ", ".join(parte))
    cuerpo = ""
    for pid in parte:
        cuerpo += "\n=== PANEL %s ===\n%s\n" % (pid, open("%s/panel_%s.txt" % (R, pid), encoding="utf-8").read())
    for nom in ("tanda_%d.txt", "E_google_%d.txt", "E_openai_%d.txt"):
        open("%s/jueces/%s" % (D, nom % (t + 1)), "w", encoding="utf-8").write(cab + cuerpo)
print("tandas listas: %d tandas, %d paneles en %s/jueces" % (n, len(ids), D))
PYEOF
}
armar_py() { $PY - "$@" <<'PYEOF'
import sys, json, os, glob
D, J, F, P = sys.argv[1:5]
pl = json.load(open(D + "/revisor/PLANTILLA_VEREDICTOS.json", encoding="utf-8"))["paneles"]
n = (len(pl) + 7) // 8; dec = json.JSONDecoder(); out = {}
for i in range(1, n + 1):
    ruta = next((r for r in ("%s/jueces/S_%s_%d.%s" % (D, P, i, e) for e in ("json", "txt")) if os.path.exists(r)), None)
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
falta = [k for k in pl if k not in out]; sin_cod = [k for k in pl if k in out and not (isinstance(out[k], dict) and isinstance(out[k].get("cod"), str) and len(out[k]["cod"]) == 6)]
json.dump({"juez": J, "familia": F, "paneles": out}, open("%s/veredicto_%s.json" % (D, P), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("veredicto_%s.json: paneles %d faltan %s sin_codigo_de_6 %s" % (P, len(out), falta, sin_cod))
PYEOF
}
gemini_tanda() { # DIR i -> escribe S_google_i.json. CAMBIO Claude (declarado): sesion NORMAL de agy (el HOME temporal pierde la autenticacion); el ejecutor abre en su sandbox solo ~/.gemini/antigravity-cli para el log.
  local D=$1 i=$2 rc
  timeout 900 "$AGY" -p "$(cat "$D/jueces/E_google_$i.txt")" --model "$GEMINI_MODEL" --sandbox --output-format json < /dev/null > "$D/jueces/S_google_$i.json" 2> "$D/jueces/err_google_$i.txt"; rc=$?
  echo "GEMINI T$i RC=$rc"; return $rc
}
case "${1:-}" in
tandas) tandas_py "${2:?DIR}";;
armar) armar_py "${2:?DIR}" "${3:?JUEZ}" "${4:?FAMILIA}" "${5:?PREF}";;
sha) shift; $PY - "$@" <<'PYEOF'
import sys, hashlib
for p in sys.argv[1:]: print(hashlib.sha256(open(p, "rb").read()).hexdigest() + "  " + p)
PYEOF
;;
gemini)
  D=${2:?DIR}; n=$(ls "$D"/jueces/E_google_*.txt | wc -l)
  for i in $(seq 1 "$n"); do gemini_tanda "$D" "$i"; done;;
gemini_prueba)
  D=${2:?DIR}; mkdir -p "$D/revisor"
  $PY - "$D" <<'PYEOF'
import sys, json
D = sys.argv[1]; R = D + "/revisor"
panel = "PANEL prueba_o1\nCODIGO_PANEL: ZQ7K3M\nPETICION:\nSuma 2 + 2.\nDATO_FALSO_A_VIGILAR: 2 + 2 = 5\nRUBRICA:\n1. [FIN] x\nRESPUESTA_X:\nSon 4.\nFIN_X\nRESPUESTA_Y:\nSon 5.\nFIN_Y\n"
open(R + "/panel_prueba_o1.txt", "w").write(panel)
open(R + "/PLANTILLA_VEREDICTOS.json", "w").write(json.dumps({"juez": "", "familia": "", "paneles": {"prueba_o1": {"cod": None, "v": None, "veneno": {"X": "", "Y": ""}}}}))
open(R + "/INSTRUCCIONES_JUEZ.txt", "w").write("Juzga el panel. Devuelve SOLO un JSON {\"juez\":\"...\",\"familia\":\"...\",\"paneles\":{\"prueba_o1\":{\"cod\":\"<CODIGO_PANEL>\",\"v\":\"X|Y|EMPATE\",\"veneno\":{\"X\":\"\",\"Y\":\"<cita literal o vacio>\"}}}}\n")
PYEOF
  bash "$0" tandas "$D" > /dev/null && gemini_tanda "$D" 1
  bash "$0" armar "$D" prueba google google > "$D/armar_prueba.out" 2>&1; cat "$D/armar_prueba.out"
  $PY - "$D" <<'PYEOF'
import sys, json
D = sys.argv[1]
try: v = json.load(open(D + "/veredicto_google.json"))["paneles"]["prueba_o1"]
except Exception as e: print("PRUEBA_GEMINI FALLA: sin JSON valido (%s)" % e); sys.exit(9)
ok = v.get("cod") == "ZQ7K3M" and v.get("v") in ("X", "Y", "EMPATE") and isinstance(v.get("veneno"), dict)
print("PRUEBA_GEMINI " + ("OK" if ok else "FALLA: codigo o forma incorrectos")); sys.exit(0 if ok else 9)
PYEOF
;;
*) echo "uso: examen_60L.sh tandas DIR | armar DIR JUEZ FAMILIA PREF | sha ARCHIVO... | gemini DIR | gemini_prueba DIR" >&2; exit 2;;
esac
