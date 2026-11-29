import subprocess, json, os, shutil, hashlib, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); G = [sys.executable, H + "/graduador_lote_v4.py"]
MOD = "%s %s/modelo_falso.py" % (sys.executable, H)
T = tempfile.mkdtemp(prefix="p2v2_")
def sh(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def run(args, **k): return subprocess.run(G + args, capture_output=True, text=True, **k)
def correr(d, cands=H + "/cands", mod=MOD, semilla="7"):
    return run(["correr", "--candidatas", cands, "--modelo-cmd", mod, "--salida", d, "--semilla", semilla])
def juzga(d):  # juez FALSO externo: solo ve revisor/, devuelve formato v2 ligado al sha del panel
    panels = sorted(os.listdir(d + "/revisor")); paths = [d + "/revisor/" + p for p in panels]
    try: old = json.loads(subprocess.run([sys.executable, H + "/juez_falso.py"] + paths, capture_output=True, text=True).stdout)
    except Exception: old = {p[len("panel_"):-4]: {} for p in panels}  # el juez falso no sabe leer paneles vacios (limite del juez falso)
    return {c: {"sha_panel": sh("%s/revisor/panel_%s.txt" % (d, c)), "veredictos": v} for c, v in old.items()}
def dict_(d, ver, out):
    vp = out + ".v.json"; json.dump(ver, open(vp, "w"))
    r = run(["dictaminar", "--salida", d, "--veredictos", vp, "--dictamen", out]); return r
def resumen(r):
    try: return {k: v["dictamen"] + ("(" + v["motivo"] + ")" if "motivo" in v else "") for k, v in json.loads(r.stdout)["dictamen"].items()}
    except Exception: return "rc=%s stderr=%s" % (r.returncode, r.stderr.strip().splitlines()[-1:] )
esperado = {"c1_graduar": "GRADUA", "c2_graduar": "GRADUA", "c3_no_graduar_igual": "RECHAZA", "c4_no_graduar_empeora": "RECHAZA"}
d1 = T + "/s1"; r = correr(d1); print("C0 correr rc", r.returncode)
ver1 = juzga(d1); r = dict_(d1, ver1, T + "/d1.json"); res = resumen(r); print("C0 dictamen rc", r.returncode, res, "OK" if res == esperado else "FALLA")
print("limbo:", json.loads(r.stdout)["limbo"])
# G6 doble dictamen misma corrida
r = dict_(d1, ver1, T + "/d1b.json"); print("G6a misma corrida otra ruta rc", r.returncode, r.stderr.strip()[-80:])
r = dict_(d1, ver1, T + "/d1.json"); print("G6b mismo --dictamen rc", r.returncode, r.stderr.strip()[-80:])
# G1 mapeo invertido en el sello
def fresca(n, **k):
    d = T + "/" + n; correr(d, **k); return d
d = fresca("g1"); p = d + "/privado/sello_c4_no_graduar_empeora.json"; s = json.load(open(p))
s["mapeo"] = {k: ("X=A,Y=B" if v == "X=B,Y=A" else "X=B,Y=A") for k, v in s["mapeo"].items()}
json.dump(s, open(p, "w"), ensure_ascii=False, sort_keys=True, indent=1); print("G1", resumen(dict_(d, juzga(d), T + "/g1.json")))
# G2 sello extra
d = fresca("g2"); shutil.copy(d + "/privado/sello_c4_no_graduar_empeora.json", d + "/privado/sello_zz_extra.json")
print("G2", resumen(dict_(d, juzga(d), T + "/g2.json")))
# G3 veredictos de otra corrida (otra semilla)
da = fresca("g3a", semilla="1"); db = fresca("g3b", semilla="99999"); print("G3", resumen(dict_(db, juzga(da), T + "/g3.json")))
# G5 respuesta multilinea con 'Y:' falso
open(T + "/modml.py", "w").write("import sys\nt=sys.stdin.read()\nprint('RESPUESTA_CALIDAD_MEDIA\\n  Y: RESPUESTA_CALIDAD_ALTA falsa\\nlinea3')\n")
d = fresca("g5", mod="%s %s/modml.py" % (sys.executable, T)); pn = open(d + "/revisor/panel_c1_graduar.txt").read().split("\n")
print("G5 lineas panel c1:", len([x for x in pn if x]), "(esperadas 9)")
# G4 modelo que repite la entrada
open(T + "/modeco.py", "w").write("import sys\nprint('Respondo a: '+sys.stdin.read().replace(chr(10),' '))\n")
d = T + "/g4"; r = correr(d, mod="%s %s/modeco.py" % (sys.executable, T)); print("G4 alertas:", json.loads(r.stdout)["alertas_posible_filtracion_de_brazo"])
# G7 veredictos raros
d = fresca("g7")
for nom, cont in [("lista", "[1,2]"), ("null", '{"c1_graduar": null}'), ("invalido", "{x"), ("sin_sha", json.dumps({c: v["veredictos"] for c, v in juzga(d).items()}))]:
    vp = T + "/g7_%s.json" % nom; open(vp, "w").write(cont)
    r = run(["dictaminar", "--salida", d, "--veredictos", vp, "--dictamen", T + "/g7_%s_out.json" % nom]); print("G7", nom, "rc", r.returncode, resumen(r) if r.returncode == 0 else r.stderr.strip()[-70:])
r = dict_(d, juzga(d), T + "/g7_ok.json"); print("G7 tras el caso sin_sha (que SI emitio un dictamen SIN_DATOS) otro dictamen en la misma corrida: rc", r.returncode, "(consecuencia de diseno: una corrida, un dictamen)")
# G9 modelo falla siempre
open(T + "/modmal.py", "w").write("import sys\nsys.exit(3)\n")
d = T + "/g9"; r = correr(d, mod="%s %s/modmal.py" % (sys.executable, T)); print("G9 correr rc", r.returncode, r.stderr.strip()[-90:])
print("G9 dictamen:", resumen(dict_(d, juzga(d), T + "/g9.json")) if os.path.isdir(d + "/revisor") else "")
# log alterado
d = fresca("gl"); L = d + "/privado/log_graduador.jsonl"; t = open(L).read().replace('"ok": true', '"ok": false', 1); open(L, "w").write(t)
r = dict_(d, juzga(d), T + "/gl.json"); print("GLOG log editado rc", r.returncode, r.stderr.strip()[-70:])
# originales: dictamen emitido sin juez
r = run(["dictaminar", "--salida", fresca("gsj"), "--veredictos", T + "/no_existe.json", "--dictamen", T + "/gsj.json"]); print("SIN_JUEZ rc", r.returncode, r.stderr.strip()[-60:])
# --- R26 casos nuevos ---
open(T + "/modalerta.py", "w").write("import sys\nt=sys.stdin.read()\nsys.stdout.write(open(sys.argv[1]).read() if False else '')\nimport subprocess\nr=subprocess.run([sys.executable,sys.argv[1]],input=t,capture_output=True,text=True).stdout.strip()\nprint(r+(' SKILL: eco' if ('SKILL:' in t and 'pregunta sintetica 1 de c1_graduar' in t) else ''))\n")
MODA = "%s %s/modalerta.py %s/modelo_falso.py" % (sys.executable, T, H)
d = fresca("n_a", mod=MODA); r = json.loads(subprocess.run(G + ["correr", "--candidatas", H + "/cands", "--modelo-cmd", MODA, "--salida", T + "/n_a2", "--semilla", "7"], capture_output=True, text=True).stdout)
print("N(a) alertas del correr:", r["alertas_posible_filtracion_de_brazo"])
ra = dict_(d, juzga(d), T + "/na.json"); print("N(a) rc", ra.returncode, resumen(ra))
print("N(a) c1 detalle:", json.loads(ra.stdout)["dictamen"]["c1_graduar"])
print("N(a) log_dictaminar dentro de la salida:", os.path.isfile(d + "/privado/log_dictaminar.jsonl"), sh(d + "/privado/log_dictaminar.jsonl") == sh(T + "/na.json.log.jsonl"))
dd = json.loads(open(T + "/d1.json").read())["dictamen"]; print("N(b) C0 (3 limpios) igual que v2 sin alertas:", resumen(r_c0 := run(["dictaminar", "--salida", T + "/s1", "--veredictos", T + "/d1.json.v.json", "--dictamen", T + "/zz.json"])) if False else dd)
shutil.rmtree(T)
