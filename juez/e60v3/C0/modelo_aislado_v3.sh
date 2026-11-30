#!/bin/bash
# modelo_aislado_v3.sh (I1, R50). Claude Haiku sin herramientas, carpeta vacia, sin settings ni CLAUDE.md.
# Diferencia con v2: NO tira stderr ni oculta errores. Cada llamada guarda stdout, stderr y rc (si E60K_LOGDIR esta definido)
# y la llamada FALLA (rc != 0, nada en stdout) si: claude sale con rc != 0; stderr contiene un error; la salida no es JSON; el JSON trae is_error; el resultado viene vacio.
# Un fallo NUNCA se imprime como respuesta: stdout queda vacio, el motivo va a stderr.
PY=${PY:-python3}
[ -x /opt/homebrew/opt/python@3.14/bin/python3.14 ] && [ -z "${PY_FORCE:-}" ] && PY=/opt/homebrew/opt/python@3.14/bin/python3.14
T=$(mktemp -d); E=$(mktemp -d); cat > "$E/in"
( cd "$T" && timeout 280 claude -p --model haiku --tools "" --setting-sources "" --no-session-persistence --disable-slash-commands --output-format json < "$E/in" > "$E/out" 2> "$E/err" ); rc=$?
if [ -n "${E60K_LOGDIR:-}" ]; then
  mkdir -p "$E60K_LOGDIR"; n=$(ls "$E60K_LOGDIR" 2>/dev/null | grep -c '\.rc$'); n=$(printf '%04d' $((n + 1)))
  cp "$E/out" "$E60K_LOGDIR/llamada_$n.stdout"; cp "$E/err" "$E60K_LOGDIR/llamada_$n.stderr"; echo "$rc" > "$E60K_LOGDIR/llamada_$n.rc"
fi
$PY - "$E/out" "$E/err" "$rc" <<'PYEOF'
import sys, json, re
out, err, rc = sys.argv[1], sys.argv[2], int(sys.argv[3])
so = open(out, "rb").read().decode("utf-8", "replace"); se = open(err, "rb").read().decode("utf-8", "replace")
def falla(m): sys.stderr.write("MODELO_V3_FALLA: %s | rc=%s | stderr=%s\n" % (m, rc, se.strip()[:500])); sys.exit(1)
if rc != 0: falla("rc distinto de 0")
if re.search(r"error|fail|denied|keychain|econn|enotfound|timed out|unauthori|not logged|login|rate limit|overloaded", se, re.I): falla("stderr con error")
j = None
for l in so.splitlines():
    l = l.strip()
    if l.startswith("{"):
        try: j = json.loads(l); break
        except Exception: pass
if j is None: falla("salida no es JSON")
if j.get("is_error") or str(j.get("subtype", "")).startswith("error"): falla("JSON con is_error o subtype error")
r = j.get("result", "")
if not isinstance(r, str) or not r.strip(): falla("resultado vacio")
sys.stdout.write(r + "\n")
PYEOF
rc2=$?; rm -rf "$T" "$E"; exit $rc2
