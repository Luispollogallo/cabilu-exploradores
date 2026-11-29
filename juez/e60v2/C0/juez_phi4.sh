#!/bin/bash
# juez_phi4.sh · Escalón 60 v2 (X6). Llama a la API local de ollama, un panel por llamada.
# num_ctx: 16384, temperature: 0, seed sellada: 42, format: json.
set -u
DIR=${1:?DIR}
PY=${PY:-python3}

$PY - "$DIR" << 'PYEOF'
import sys, os, json, re, urllib.request

DIR = sys.argv[1]
rev = os.path.join(DIR, "revisor")
jueces_dir = os.path.join(DIR, "jueces")
os.makedirs(jueces_dir, exist_ok=True)

plantilla_path = os.path.join(rev, "PLANTILLA_VEREDICTOS.json")
if not os.path.exists(plantilla_path):
    print("ERROR: falta %s" % plantilla_path, file=sys.stderr); sys.exit(3)

ids = sorted(json.load(open(plantilla_path, encoding="utf-8"))["paneles"])
print("Juez phi4-mini: evaluando %d paneles en %s vía API de ollama..." % (len(ids), DIR))

paneles_out = {}
for i, pid in enumerate(ids, 1):
    ptxt = open(os.path.join(rev, "panel_%s.txt" % pid), encoding="utf-8").read()
    m_cod = re.search(r"CODIGO_PANEL:\s*(\w+)", ptxt)
    cod_esperado = m_cod.group(1) if m_cod else ""
    
    prompt = (
        "Juzga el siguiente panel según la rúbrica. Para cada panel decide cuál respuesta (X o Y) hace mejor trabajo, o EMPATE.\n"
        "Devuelve ÚNICAMENTE un objeto JSON con la forma: {\"cod\": \"%s\", \"v\": \"X|Y|EMPATE\"}.\n\n"
        "%s" % (cod_esperado, ptxt)
    )
    
    req_body = json.dumps({
        "model": "phi4-mini:3.8b",
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "num_ctx": 16384,
            "temperature": 0,
            "seed": 42
        }
    }).encode("utf-8")
    
    req = urllib.request.Request("http://localhost:11434/api/generate", data=req_body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            res_data = json.loads(resp.read().decode("utf-8"))
            raw_ans = res_data.get("response", "")
            ans = json.loads(raw_ans)
            v = ans.get("v", "EMPATE")
            if v not in ("X", "Y", "EMPATE"): v = "EMPATE"
            paneles_out[pid] = {"cod": cod_esperado, "v": v}
    except Exception as e:
        print("Error en panel %s: %s" % (pid, e), file=sys.stderr)
        paneles_out[pid] = {"cod": cod_esperado, "v": "EMPATE"}

out_final = {
    "juez": "phi4-mini",
    "familia": "microsoft",
    "paneles": paneles_out
}

with open(os.path.join(DIR, "veredicto_phi4.json"), "w", encoding="utf-8") as f:
    json.dump(out_final, f, indent=2, ensure_ascii=False)

# Guardar también en jueces/S_phi4_1.json para compatibilidad con tandas
with open(os.path.join(jueces_dir, "S_phi4_1.json"), "w", encoding="utf-8") as f:
    json.dump(out_final, f, indent=2, ensure_ascii=False)

print("veredicto_phi4.json listo: %d paneles evaluados" % len(paneles_out))
PYEOF
