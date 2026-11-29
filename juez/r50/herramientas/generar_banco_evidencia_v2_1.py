#!/usr/bin/env python3
"""generar_banco_evidencia_v2_1.py (I1, R22: el banco de 12 de I2 con SOLO los campos nuevos que v2 exige en los paquetes BUENOS: compromiso_fecha, rol de crudas, afirmaciones con evidencia; casos y codigos esperados sin cambio). Original: generar_banco_evidencia.py - banco SINTETICO de prueba para
empacador_evidencia.py (RONDA21 ESCALON50 P1).

Construye 12 paquetes de evidencia sinteticos:
  - 10 defectuosos, UN defecto cada uno (d01..d10);
  - 2 buenos (g01 con material privado excluible, g02 sin material privado).
Corre empacador_evidencia.py (subproceso) sobre cada uno y reporta lo
MEDIDO: veredicto, rc y codigos de fallo reales. Sin autodeclarar PASS:
la meta del encargo es 10/10 defectos detectados y 0 falsos positivos en
los 2 buenos; aqui solo se reporta lo que salio.

Todo el contenido es sintetico y deterministico (timestamps fijos), sin
secretos reales ni datos de clientes. El script_declarado.py de cada
paquete NUNCA se ejecuta: solo se hashea (es evidencia, no instruccion).

Uso:
  python3 generar_banco_evidencia.py EMPACADOR.py DIR_TRABAJO
Salida: tabla por paquete + resumen por stdout; salidas completas JSON en
DIR_TRABAJO/salidas/<paquete>.json.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

CERO = "0" * 64
COMPROMISO_ANTERIOR = "aa" * 32  # compromiso previo sintetico, fijo


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def w(raiz, rel, texto):
    p = os.path.join(raiz, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(texto)


def entrada_log(seq, tipo, datos, prev):
    payload = json.dumps({"seq": seq, "ts": "2026-11-28T23:00:%02dZ" % seq,
                          "tipo": tipo, "datos": datos},
                         ensure_ascii=False, sort_keys=True)
    sha = sha_bytes((prev + sha_bytes(payload.encode("utf-8"))).encode("utf-8"))
    return {"seq": seq, "ts": "2026-11-28T23:00:%02dZ" % seq, "tipo": tipo,
            "datos": datos, "sha_previo": prev, "sha_entrada": sha}, sha


def construir_cadena(sha_script, alterar=None):
    """Devuelve lineas jsonl de un log encadenado valido (formato R19).
    alterar: 'contenido' corrompe datos de una entrada sin recomputar;
    'reorden' intercambia dos lineas; 'truncado' corta la cola;
    'genesis_falso' sustituye sha_script del genesis Y recomputa toda la
    cadena (las anclas nuevas se declaran, pero genesis_esperado conserva
    el sha real -> solo GENESIS_NO_COINCIDE debe disparar)."""
    sha_genesis = ("ff" * 32) if alterar == "genesis_falso" else sha_script
    lineas = []
    prev = CERO
    e, prev = entrada_log(0, "GENESIS_COMPROMISO", {
        "sha_script": sha_genesis,
        "modelo_cmd": "modelo_falso.py (referencia; no ejecutado en esta prueba)",
        "compromiso_anterior": COMPROMISO_ANTERIOR}, prev)
    lineas.append(e)
    for i, caso in enumerate(("c01", "c02")):
        e, prev = entrada_log(1 + i * 2, "INTENTO", {"caso": caso}, prev)
        lineas.append(e)
        e, prev = entrada_log(2 + i * 2, "RESULTADO",
                              {"caso": caso, "rc": 0, "sha_salida": sha_bytes(caso.encode())},
                              prev)
        lineas.append(e)
    e, prev = entrada_log(5, "CIERRE", {"casos": 2}, prev)
    lineas.append(e)
    # anclas de la cadena INTACTA, antes de mutar: lo que se declara
    cabeza, cola = lineas[0]["sha_entrada"], lineas[-1]["sha_entrada"]
    if alterar == "contenido":
        lineas[2] = dict(lineas[2], datos=dict(lineas[2]["datos"], rc=1))  # sin recomputar
    elif alterar == "reorden":
        lineas[1], lineas[3] = lineas[3], lineas[1]
    elif alterar == "truncado":
        lineas = lineas[:4]  # la cola declarada queda fuera del archivo
    return ([json.dumps(e, ensure_ascii=False, sort_keys=True) for e in lineas],
            cabeza, cola)


SCRIPT_DECLARADO = "# script declarado del paquete sintetico; NUNCA se ejecuta\nprint('declarado')\n"


def construir_paquete(dest, cfg):
    if os.path.exists(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    sha_script = sha_bytes(SCRIPT_DECLARADO.encode("utf-8"))

    w(dest, "script_declarado.py", SCRIPT_DECLARADO)
    doc1 = "# Documento de evidencia 1 (sintetico)\ncontenido fijo A\n"
    if cfg.get("alter_doc1"):
        doc1_real = doc1 + "ALTERADO despues de declarar el sha\n"
    else:
        doc1_real = doc1
    w(dest, "evidencia/doc1.md", doc1_real)
    doc2 = "# Documento de evidencia 2 (sintetico)\ncontenido fijo B\n"
    if not cfg.get("omit_doc2"):
        w(dest, "evidencia/doc2.md", doc2)
    cruda1 = "cruda juez f01: seleccion X (sintetico)\n"
    cruda2 = "cruda juez f02: seleccion Y (sintetico)\n"
    if not cfg.get("omit_cruda1"):
        w(dest, "crudas/juez_f01.txt", cruda1)
    w(dest, "crudas/juez_f02.txt", cruda2)

    con_privado = cfg.get("con_privado", True)
    notas = "notas internas sinteticas - material privado configurable\n"
    if con_privado:
        w(dest, "privado/notas_privadas.txt", notas)

    log_mode = cfg.get("log_mode", "ok")
    if log_mode != "ausente":
        alterar = None if log_mode == "ok" else log_mode
        lineas, cabeza, cola = construir_cadena(sha_script, alterar=alterar)
        w(dest, "log_modelo.jsonl", "\n".join(lineas) + "\n")
    else:
        _l, cabeza, cola = construir_cadena(sha_script)  # anclas de lo declarado

    if cfg.get("extra_file"):
        w(dest, "extra_no_declarado.txt", "archivo colado, no declarado\n")

    archivos = [
        {"ruta": "script_declarado.py", "sha256": sha_script},
        {"ruta": "evidencia/doc1.md", "sha256": sha_bytes(doc1.encode("utf-8"))},
        {"ruta": "evidencia/doc2.md", "sha256": sha_bytes(doc2.encode("utf-8"))},
        {"ruta": "crudas/juez_f01.txt", "sha256": sha_bytes(cruda1.encode("utf-8"))},
        {"ruta": "crudas/juez_f02.txt", "sha256": sha_bytes(cruda2.encode("utf-8"))},
    ]
    if log_mode != "ausente":
        archivos.append({"ruta": "log_modelo.jsonl", "sha256": sha_bytes(open(os.path.join(dest, "log_modelo.jsonl"), "rb").read())})
    if con_privado:
        archivos.append({"ruta": "privado/notas_privadas.txt",
                         "sha256": sha_bytes(notas.encode("utf-8"))})

    meta = {"descripcion": "paquete sintetico de prueba R21", "compromiso_fecha": "2026-11-28T22:00:00Z"}
    if not cfg.get("sin_vinculo"):
        meta["vinculo_compromiso_anterior"] = COMPROMISO_ANTERIOR

    afirmaciones = {
        "archivos": archivos,
        "log_modelo": {"ruta": "log_modelo.jsonl", "cabeza": cabeza, "cola": cola},
        "genesis_esperado": {"sha_script": sha_script},
        "crudas_juez": [
            {"ruta": "crudas/juez_f01.txt", "sha256": sha_bytes(cruda1.encode("utf-8")), "rol": "entrada"},
            {"ruta": "crudas/juez_f02.txt", "sha256": sha_bytes(cruda2.encode("utf-8")), "rol": "salida"},
        ],
        "afirmaciones": [{"texto": "el log encadenado cubre la corrida", "evidencia": ["log_modelo.jsonl"]},
                         {"texto": "el juez recibio una entrada y produjo una salida", "evidencia": ["crudas/juez_f01.txt", "crudas/juez_f02.txt"]}],
        "meta": meta,
        "compromiso_anterior_esperado": COMPROMISO_ANTERIOR,
        "material_privado": ["privado/notas_privadas.txt"] if con_privado else [],
    }
    md = ("# AFIRMACIONES (paquete sintetico R21)\n\n"
          ""
          "```json\n" + json.dumps(afirmaciones, ensure_ascii=False, indent=2)
          + "\n```\n")
    w(dest, "AFIRMACIONES.md", md)


CASOS = [
    ("d01_archivo_ausente", {"omit_doc2": True}, "ARCHIVO_AUSENTE"),
    ("d02_sha_no_coincide", {"alter_doc1": True}, "SHA_NO_COINCIDE"),
    ("d03_log_contenido_alterado", {"log_mode": "contenido"}, "LOG_CONTENIDO_ALTERADO"),
    ("d04_log_reordenado", {"log_mode": "reorden"}, "LOG_SEQ_ROTO"),
    ("d05_log_truncado", {"log_mode": "truncado"}, "COLA_NO_COINCIDE"),
    ("d06_genesis_falso", {"log_mode": "genesis_falso"}, "GENESIS_NO_COINCIDE"),
    ("d07_log_ausente", {"log_mode": "ausente"}, "LOG_AUSENTE"),
    ("d08_meta_sin_vinculo", {"sin_vinculo": True}, "META_SIN_VINCULO"),
    ("d09_cruda_ausente", {"omit_cruda1": True}, "CRUDA_AUSENTE"),
    ("d10_archivo_no_declarado", {"extra_file": True}, "ARCHIVO_NO_DECLARADO"),
    ("g01_bueno_con_privado", {}, None),
    ("g02_bueno_sin_privado", {"con_privado": False}, None),
]


def main():
    empacador = os.path.abspath(sys.argv[1])
    trabajo = os.path.abspath(sys.argv[2])
    os.makedirs(os.path.join(trabajo, "salidas"), exist_ok=True)

    detectados = buenos_ok = falsos_positivos = 0
    total_def = total_buenos = 0
    print("%-28s %-9s %-3s %-11s %s" % ("paquete", "esperado", "rc", "veredicto", "codigos"))
    for nombre, cfg, codigo_esperado in CASOS:
        carpeta = os.path.join(trabajo, nombre)
        construir_paquete(carpeta, cfg)
        zipdest = os.path.join(trabajo, "zips", nombre + "_revisor.zip")
        os.makedirs(os.path.dirname(zipdest), exist_ok=True)
        p = subprocess.run([sys.executable, empacador, carpeta, "--zip", zipdest],
                           capture_output=True, text=True)
        try:
            rep = json.loads(p.stdout)
        except ValueError:
            rep = {"veredicto": "SALIDA_NO_JSON", "fallos": [],
                   "zip": None, "stdout_crudo": p.stdout, "stderr": p.stderr}
        with open(os.path.join(trabajo, "salidas", nombre + ".json"), "w",
                  encoding="utf-8") as f:
            json.dump({"rc": p.returncode, "stdout": rep, "stderr": p.stderr},
                      f, ensure_ascii=False, indent=1)
        codigos = [x["codigo"] for x in rep.get("fallos", [])]
        esperado = "VERIFICA" if codigo_esperado is None else "DETECTADO"
        if codigo_esperado is None:
            total_buenos += 1
            if rep.get("veredicto") == "VERIFICA" and p.returncode == 0 and rep.get("zip"):
                buenos_ok += 1
            else:
                falsos_positivos += 1
        else:
            total_def += 1
            if (rep.get("veredicto") == "NO_VERIFICA" and p.returncode == 1
                    and codigo_esperado in codigos):
                detectados += 1
        print("%-28s %-9s %-3d %-11s %s"
              % (nombre, esperado, p.returncode, rep.get("veredicto"),
                 ",".join(codigos) if codigos else "-"))
    print()
    print("RESUMEN MEDIDO: defectuosos detectados %d/%d; buenos verificados %d/%d; "
          "falsos positivos %d" % (detectados, total_def, buenos_ok, total_buenos,
                                   falsos_positivos))
    print("zips buenos:")
    for nombre, cfg, codigo_esperado in CASOS:
        if codigo_esperado is None:
            zp = os.path.join(trabajo, "zips", nombre + "_revisor.zip")
            if os.path.isfile(zp):
                print("  %s  %s" % (sha_bytes(open(zp, "rb").read()), zp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
