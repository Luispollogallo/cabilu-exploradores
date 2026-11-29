#!/usr/bin/env python3
"""ciclo_auto_v2.py (R21 P3, I3, correccion unica tras ataque de I1; original ciclo_auto.py intacto). Encadena: panel ciego por partes -> juez externo -> abrir sello -> tabla -> ORDEN.
Usa ciclo_partes.py, SUSTITUTO NO ORIGINAL de I3. Sin manos: NO modifica productos ni ejecuta mejora; solo escribe un ORDEN de texto.
Regla de perdida (propuesta de I1): la parte candidata B pierde frente a la actual A (ganaA). EMPATE no pierde.
Juez: proceso nuevo, recibe SOLO la ruta del panel en argv[1]; nunca el sello (que queda en otra carpeta). stdout = JSON {"parte1":"X|Y|EMPATE",...}.
Limite: el juez corre en el mismo disco, no hay sandbox; el sello separado es disciplina, no aislamiento."""
import argparse, hashlib, importlib.util, json, os, shlex, subprocess, sys, tempfile
import ciclo_partes_v2 as CP
SHA_PAQUETE_ESPERADO = "7cbeb5be8603949e5b38fcc9da24df2e6ce4b4f70b328d2b36916722cce507e8"
def cargar_log(ruta_paquete):
    b = open(ruta_paquete, "rb").read()
    if hashlib.sha256(b).hexdigest() != SHA_PAQUETE_ESPERADO: raise SystemExit("paquete_codex.py: hash distinto al declarado por I1; no se importa")
    spec = importlib.util.spec_from_file_location("paquete_codex_orig", ruta_paquete); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.LogEncadenado
def _abs_tokens(cmd):
    return [os.path.abspath(t) if os.path.exists(t) else t for t in shlex.split(cmd)]
def llamar_juez(cmd, ruta_panel, timeout=60):
    ruta_panel = os.path.abspath(ruta_panel)
    # cwd vacio y entorno minimo; solo argv[1] = ruta del panel
    with tempfile.TemporaryDirectory() as cwd:
        p = subprocess.run(_abs_tokens(cmd) + [ruta_panel], capture_output=True, text=True, timeout=timeout, cwd=cwd, env={"PATH": os.environ.get("PATH", "")})
    if p.returncode != 0: raise CP.ErrorApertura("juez rc=%d" % p.returncode)
    try: v = json.loads(p.stdout)
    except Exception: raise CP.ErrorApertura("stdout del juez no es JSON")
    if not isinstance(v, dict): raise CP.ErrorApertura("JSON del juez no es objeto")
    return v
def ordenes(nombre, tabla):
    out = []
    for i, r in sorted(tabla.items()):
        if r == "ganaA":
            out.append("ORDEN: mejorar SOLO la parte%d del producto %s (la candidata B perdio frente a la actual A). No se ejecuta mejora aqui. No tocar ninguna otra parte." % (i, nombre))
    return out
def ciclo(producto, semilla, juez_cmd, dir_trabajo, dir_sello, LogCls, log, idx=1, timeout=60):
    producto = os.path.abspath(producto); dir_trabajo = os.path.abspath(dir_trabajo); dir_sello = os.path.abspath(dir_sello)
    nombre = os.path.basename(producto); clave = "%02d_%s" % (idx, nombre)
    os.makedirs(dir_trabajo, exist_ok=True); os.makedirs(dir_sello, exist_ok=True)
    panel, sello = CP.preparar(producto, semilla)
    rp = os.path.join(dir_trabajo, "panel_ciego_%s.txt" % clave); open(rp, "wb").write(panel)
    rs = os.path.join(dir_sello, "SELLO_PRIVADO_%s.json" % clave); json.dump(sello, open(rs, "w"), indent=1)
    log.evento("PANEL", {"producto": nombre, "clave": clave, "sha_panel": sello["sha_panel"], "semilla_declarada_en_sello_no_en_log": True})
    ver = llamar_juez(juez_cmd, rp, timeout)
    log.evento("JUEZ", {"producto": nombre, "veredictos": ver})
    panel2 = open(rp, "rb").read()   # se reabre del disco: detecta alteracion tras entregarlo al juez
    tabla = CP.abrir(panel2, json.load(open(rs)), ver)
    ords = ordenes(nombre, tabla); log.evento("TABLA", {"producto": nombre, "tabla": tabla, "ordenes": ords})
    return tabla, ords
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--productos", nargs="+", required=True); ap.add_argument("--semillas", nargs="+", type=int, required=True)
    ap.add_argument("--juez-cmd", required=True); ap.add_argument("--trabajo", required=True); ap.add_argument("--sello-dir", required=True)
    ap.add_argument("--timeout-juez", type=float, default=60); ap.add_argument("--paquete-codex", required=True); ap.add_argument("--registro", required=True)
    a = ap.parse_args(argv)
    if len(a.productos) != len(a.semillas): raise SystemExit("una semilla por producto")
    a.productos = [os.path.abspath(p) for p in a.productos]; a.trabajo = os.path.abspath(a.trabajo); a.sello_dir = os.path.abspath(a.sello_dir)
    a.registro = os.path.abspath(a.registro); a.paquete_codex = os.path.abspath(a.paquete_codex)
    L = cargar_log(a.paquete_codex); log = L(a.registro, {"herramienta": "ciclo_auto_v2.py I3 R21", "ciclo_partes": "SUSTITUTO NO ORIGINAL v2", "sha_paquete_codex": SHA_PAQUETE_ESPERADO})
    rc = 0
    try:
        for idx, (p, s) in enumerate(zip(a.productos, a.semillas), 1):
            n = os.path.basename(p)
            try:
                t, o = ciclo(p, s, a.juez_cmd, a.trabajo, a.sello_dir, L, log, idx, a.timeout_juez)
                print("PRODUCTO %s TABLA %s" % (n, json.dumps(t, sort_keys=True)))
                for x in o: print(x)
                if not o: print("sin partes perdedoras en %s" % n)
            except (CP.ErrorApertura, subprocess.TimeoutExpired, OSError) as e:
                msg = "timeout del juez (%ss)" % a.timeout_juez if isinstance(e, subprocess.TimeoutExpired) else (str(e) if isinstance(e, CP.ErrorApertura) else "%s: %s" % (type(e).__name__, e))
                log.evento("ERROR", {"producto": n, "error": msg}); print("ERROR %s: %s (sin ORDEN)" % (n, msg)); rc = 2
    finally:
        log.evento("FIN", {"rc": rc}); print("CABEZA_REGISTRO=%s" % log.cola()); log.cerrar()
    return rc
if __name__ == "__main__": sys.exit(main())
