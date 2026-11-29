#!/bin/bash
# examen_60i.sh (I1, R47). Un solo archivo, cuatro subcomandos. NO llama a ningun modelo salvo `modelo` (Codex aislado).
#   modelo                       stdin = prompt, stdout = respuesta. Es el --modelo-cmd del corredor (sujeto: Codex aislado, familia openai).
#   tandas DIR_SALIDA            arma jueces/tanda_1..3.txt (8 paneles cada una) SOLO con lo de DIR_SALIDA/revisor/.
#   armar DIR JUEZ FAMILIA PREF  junta DIR/jueces/S_PREF_1..3.txt en DIR/veredicto_PREF.json (no corrige nada; solo reporta faltantes y sha malos).
#   sha ARCHIVO...               imprime sha256 de cada archivo (python3, igual en macOS y Linux).
set -u
PY=${PY:-python3}
case "${1:-}" in
modelo)
  command -v timeout >/dev/null 2>&1 || { echo "ERROR: falta el comando timeout" >&2; exit 12; }
  SRC=${CODEX_AUTH_SRC:-$HOME/.codex/auth.json}
  prompt=$(cat)
  CH=$(mktemp -d); W=$(mktemp -d); O=$(mktemp -d)
  limpia() { [ -f "$CH/auth.json" ] && : > "$CH/auth.json"; }  # sin rm -r (regla de Gallo): solo se vacia la credencial; los temporales los limpia macOS
  cp "$SRC" "$CH/auth.json" 2>/dev/null || { echo "ERROR: no se pudo copiar auth.json de $SRC" >&2; limpia; exit 11; }
  chmod 600 "$CH/auth.json"
  printf 'model = "gpt-6-luna"\nmodel_reasoning_effort = "medium"\n' > "$CH/config.toml"
  (cd "$W" && CODEX_HOME="$CH" timeout 280 codex exec --skip-git-repo-check --ephemeral -s read-only -o "$O/salida.txt" "$prompt" < /dev/null > /dev/null 2> "$O/err.txt")
  rc=$?
  if [ $rc -ne 0 ]; then echo "ERROR: codex rc=$rc" >&2; limpia; exit $rc; fi
  cat "$O/salida.txt"; limpia
  ;;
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
    open("%s/jueces/tanda_%d.txt" % (D, t + 1), "w", encoding="utf-8").write(cab + cuerpo)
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
    try: t = open("%s/jueces/S_%s_%d.txt" % (D, P, i), encoding="utf-8").read()
    except Exception as e: print("FALTA tanda", i, e); continue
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
*) echo "uso: examen_60i.sh modelo | tandas DIR | armar DIR JUEZ FAMILIA PREF | sha ARCHIVO..." >&2; exit 2;;
esac
