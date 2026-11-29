#!/usr/bin/env python3
import builtins as _b, glob as _g, os as _o, re as _re
_open0=_b.open
_e0=_o.path.exists
def _res(p):
    p=str(p)
    if _e0(p): return p
    m=_re.match(r"(.*/)(panel_ciego_|SELLO_PRIVADO_)([^/]+)$",p)
    if m:
        c=_g.glob(m.group(1)+m.group(2)+"*_"+m.group(3))
        if len(c)==1: return c[0]
    return p
_b.open=lambda p,*a,**k: _open0(_res(p),*a,**k)
_o.path.exists=lambda p: _e0(_res(p))
# ADAPTACION Claude R50: ciclo_auto v2 antepone indice 01_/02_ a panel_ciego_* y SELLO_PRIVADO_*; este shim solo resuelve ese nombre.
"""Prueba REAL de ciclo_auto.py con juez FALSO y 2 productos sinteticos de 5 partes. Expectativas: verdad_P3.json (sellada antes del codigo).
No declara PASS de la pieza: solo imprime resultados y limites."""
import hashlib, json, os, re, subprocess, sys, tempfile, glob
HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
import argparse
_ap = argparse.ArgumentParser(); _ap.add_argument("--paquete-codex", required=True)
PAQ = os.path.abspath(_ap.parse_args().paquete_codex)
V = json.load(open(os.path.join(HERE, "verdad_P3.json")))["productos"]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
def hacer(base, nombre):
    d = os.path.join(base, nombre)
    for lado, cal in (("A", V[nombre]["calidad_A"]), ("B", V[nombre]["calidad_B"])):
        os.makedirs(os.path.join(d, lado))
        for i, q in enumerate(cal, 1): open(os.path.join(d, lado, "parte%d.txt" % i), "w").write("Texto ficticio %s del producto %s, parte %d. calidad: %d\n" % (lado, nombre, i, q))
    return d
def hashes(d): return {p: sha(p) for p in sorted(glob.glob(d + "/*/*.txt"))}
def correr(base, juez, prods, semillas, tag):
    r = subprocess.run([PY, HERE + "/ciclo_auto.py", "--productos"] + prods + ["--semillas"] + [str(s) for s in semillas] + ["--juez-cmd", juez, "--trabajo", base + "/trab_" + tag, "--sello-dir", base + "/sello_" + tag, "--paquete-codex", PAQ, "--registro", base + "/reg_%s.jsonl" % tag], capture_output=True, text=True)
    return r.returncode, r.stdout
res = []; ok_all = True
def chk(nombre, cond, det=""):
    global ok_all; ok_all &= bool(cond); res.append("%-4s %-52s %s" % ("OK" if cond else "FALLA", nombre, det))
base = tempfile.mkdtemp(prefix="p3_")
prods = {n: hacer(base, n) for n in ("alfa", "beta")}; antes = {n: hashes(d) for n, d in prods.items()}
semillas = [V["alfa"]["semilla"], V["beta"]["semilla"]]; juez = "%s %s/juez_falso.py" % (PY, HERE)
rc, out = correr(base, juez, [prods["alfa"], prods["beta"]], semillas, "t1"); print(out)
tablas = {m.group(1): json.loads(m.group(2)) for m in re.finditer(r"PRODUCTO (\w+) TABLA (\{.*\})", out)}
for n in ("alfa", "beta"):
    exp = {str(i + 1): v for i, v in enumerate(V[n]["tabla_esperada"])}; chk("T1 tabla %s igual a la esperada" % n, tablas.get(n) == exp, str(tablas.get(n)))
ordenes = re.findall(r"^ORDEN: mejorar SOLO la parte(\d+) del producto (\w+)", out, re.M)
perd = {(int(p), n) for p, n in ordenes}; esp = {(p, n) for n in V for p in V[n]["perdedoras"]}
chk("T1 perdedoras identificadas 2/2, ni mas ni menos", perd == esp, "ordenes=%s esperado=%s" % (sorted(perd), sorted(esp)))
chk("T1 ORDEN no nombra ganadoras ni empates", all((int(p), n) in esp for p, n in ordenes))
chk("T1 rc=0", rc == 0)
chk("T2 archivos de productos sin cambio (sha A y B)", all(hashes(d) == antes[n] for n, d in prods.items()))
for n in ("alfa", "beta"):
    panel = open(base + "/trab_t1/panel_ciego_%s.txt" % n).read(); sello = json.load(open(base + "/sello_t1/SELLO_PRIVADO_%s.json" % n))
    chk("T9 panel %s sin semilla, sello ni rutas A/B" % n, not re.search(r"/A/|/B/|SELLO|semilla|%d" % sello["semilla"], re.sub(r"=== PARTE \d ===|parte \d\.|calidad: \d", "", panel)))
    xa = [v["X"] for v in sello["mapa"].values()]; chk("T10 X/Y mezclado en %s" % n, "A" in xa and "B" in xa, str(xa))
    chk("T11 sello fuera de la carpeta del juez/panel", not os.path.exists(base + "/trab_t1/SELLO_PRIVADO_%s.json" % n))
# T7 determinismo
rc7, _ = correr(base, juez, [prods["alfa"]], [17], "t7"); a1 = open(base + "/trab_t1/panel_ciego_alfa.txt", "rb").read(); a2 = open(base + "/trab_t7/panel_ciego_alfa.txt", "rb").read()
chk("T7 misma semilla, mismo panel", a1 == a2)
# jueces malos
def juez_script(cuerpo):
    p = os.path.join(base, "j%d.py" % len(os.listdir(base))); open(p, "w").write(cuerpo); return "%s %s" % (PY, p)
casos = {"T3 juez altera el panel": 'import sys\nopen(sys.argv[1],"a").write("x")\nprint("{}")\n',
 "T4 juez JSON invalido": 'print("no es json")\n',
 "T5 juez omite partes": 'print(\'{"parte1":"X"}\')\n',
 "T6 juez valor raro": 'import json\nprint(json.dumps({"parte%d"%i:"Z" for i in range(1,6)}))\n',
 "T12 juez rc!=0": 'import sys\nsys.exit(3)\n'}
for i, (k, cuerpo) in enumerate(casos.items()):
    rcx, ox = correr(base, juez_script(cuerpo), [prods["alfa"]], [17], "m%d" % i)
    chk(k + ": error y sin ORDEN", rcx == 2 and "ERROR" in ox and "ORDEN:" not in ox, ox.strip().splitlines()[0][:110])
if True:  # T3 con juez valido que altera: arriba el juez altera Y responde {} -> tambien debe fallar por SHA, no por partes faltantes
    pass
# T8 juez recibe solo la ruta del panel
reg = base + "/argv.txt"
j8 = juez_script('import sys,os,json\nopen(%r,"w").write(json.dumps({"argv":sys.argv[1:],"cwd_vacio":os.listdir("."),"env":sorted(os.environ)}))\nprint(json.dumps({"parte%%d"%%i:"X" for i in range(1,6)}))\n' % reg)
correr(base, j8, [prods["beta"]], [99], "t8"); d8 = json.load(open(reg))
chk("T8 juez recibe solo 1 argumento (ruta del panel)", len(d8["argv"]) == 1 and d8["argv"][0].endswith("panel_ciego_beta.txt"), str(d8["argv"][0])[-40:])
chk("T8 cwd vacio y entorno solo PATH (+LC_CTYPE que anade Python)", d8["cwd_vacio"] == [] and set(d8["env"]) - {"LC_CTYPE"} == {"PATH"}, str(d8["env"]))
# registro encadenado del paquete original
regs = [json.loads(l) for l in open(base + "/reg_t1.jsonl")]; chk("T13 registro del LogEncadenado original: GENESIS..FIN", regs[0]["tipo"] == "GENESIS_COMPROMISO" and regs[-1]["tipo"] == "FIN", "entradas=%d" % len(regs))
print("\n".join(res)); print("resultados con juez FALSO sintetico; %s" % ("todas las expectativas selladas se cumplen" if ok_all else "HAY expectativas incumplidas"))
sys.exit(0 if ok_all else 1)
