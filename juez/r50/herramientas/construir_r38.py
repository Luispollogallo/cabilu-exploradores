#!/usr/bin/env python3
"""R24 I1: construye paquetes a partir de juez/r38 (publico, repo cabilu-exploradores) para probar genesis_redactado.
AFIRMACIONES.md lo escribo YO (el repo no trae ninguno): declarado, no es el manifiesto de Claude.
Uso: construir_r38.py R38_DIR C380_DIR SALIDA"""
import hashlib, json, os, shutil, sys
sha = lambda b: hashlib.sha256(b).hexdigest()
r38, c380, out = sys.argv[1:4]
COMPROMISO = "COMPROMISO-ANTERIOR-SINTETICO-R24"   # el repo no trae uno: valor mio, declarado
def paquete(nombre, src, archivos, af_extra, mod=None, mod_files=None):
    d = os.path.join(out, nombre); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for f in archivos:
        shutil.copy(os.path.join(src, f), os.path.join(d, f))
    if mod_files: mod_files(d)
    af = {"archivos": [{"ruta": f, "sha256": sha(open(os.path.join(d, f), "rb").read())} for f in sorted(os.listdir(d))]}
    af.update(af_extra)
    if mod: mod(af, d)
    af["archivos"] = [x for x in af["archivos"] if x["ruta"] != "AFIRMACIONES.md"]
    open(os.path.join(d, "AFIRMACIONES.md"), "w").write("# AFIRMACIONES (paquete r38 reconstruido por I1, R24)\n\n```json\n" + json.dumps(af, indent=2, ensure_ascii=False) + "\n```\n")
    return d
tods = sorted(os.listdir(r38))
RED = "log_modelo_seq0_GENESIS_redactado.json"; LOG = "log_modelo_seq1_a_83.jsonl"
red = json.load(open(os.path.join(r38, RED)))
ancla = red["sha_entrada"]
lineas = [json.loads(l) for l in open(os.path.join(r38, LOG)) if l.strip()]
cola = lineas[-1]["sha_entrada"]
def extra(ancla_decl=ancla, motivo="trae rutas privadas de la Mac", ruta=RED, cab=None):
    gr = {"ruta": ruta, "sha_entrada": ancla_decl}
    if motivo is not None: gr["motivo"] = motivo
    return {"log_modelo": {"ruta": LOG, "cabeza": cab or ancla_decl, "cola": cola, "genesis_redactado": gr},
            "crudas_juez": [{"ruta": "juez_gemini_ENTRADA_exacta.txt", "rol": "entrada", "sha256": sha(open(os.path.join(r38, "juez_gemini_ENTRADA_exacta.txt"), "rb").read())},
                            {"ruta": "juez_gemini_SALIDA_cruda.json", "rol": "salida", "sha256": sha(open(os.path.join(r38, "juez_gemini_SALIDA_cruda.json"), "rb").read())}],
            "afirmaciones": [{"texto": "la cadena del log del modelo es integra desde seq 1 con el ancla publicada", "evidencia": [LOG, RED]}],
            "meta": {"vinculo_compromiso_anterior": COMPROMISO, "compromiso_fecha": "2026-11-29T05:00:00Z"},
            "compromiso_anterior_esperado": COMPROMISO, "material_privado": []}
# 1 caso real reconstruido
paquete("R1_r38_real_redactado", r38, tods, extra())
# 2 v2.2 sin campo (el caso que fallaba): mismo paquete, sin genesis_redactado
def sin_gr(af, d, a=None): af["log_modelo"].pop("genesis_redactado"); af["genesis_esperado"] = {"sha_script": "x"}
paquete("R2_r38_sin_campo_v2_2", r38, tods, extra(), mod=sin_gr)
# 3 primer envio 380cbe5 (9 archivos, sin log/crudas/meta)
paquete("R3_primer_envio_380cbe5", c380, sorted(os.listdir(c380)), {})
# ataques (I1 autor, para dejar la lista; I3 ataca)
paquete("A_ancla_falsa", r38, tods, extra(ancla_decl="ab" * 32))
paquete("A_sin_motivo", r38, tods, extra(motivo=None))
paquete("A_motivo_vacio", r38, tods, extra(motivo="  "))
def fuera(af, d): af["archivos"] = [x for x in af["archivos"] if x["ruta"] != RED]
paquete("A_redactado_fuera_de_archivos", r38, tods, extra(), mod=fuera)
def doble(af, d):
    p = os.path.join(d, LOG); l0 = {"seq": 0, "ts": "2026-11-29T05:28:47+00:00", "tipo": "GENESIS_COMPROMISO", "datos": {}, "sha_previo": "0" * 64}
    pl = json.dumps({"seq": 0, "ts": l0["ts"], "tipo": l0["tipo"], "datos": {}}, ensure_ascii=False, sort_keys=True)
    l0["sha_entrada"] = sha((("0" * 64) + sha(pl.encode())).encode())
    open(p, "w").write(json.dumps(l0) + "\n" + open(p).read()); af["archivos"] = [dict(x, sha256=sha(open(os.path.join(d, x["ruta"]), "rb").read())) if x["ruta"] == LOG else x for x in af["archivos"]]
paquete("A_doble_genesis", r38, tods, extra(), mod=doble)
print("ok", sorted(os.listdir(out)))
