#!/usr/bin/env python3
"""prueba_sintetica_60L.py (I1, R52). SOLO modelos, jueces y agy FALSOS, mas datos PUBLICOS del repo para la paridad legacy.
Uso: python3 prueba_sintetica_60L.py CARPETA_CON_correr_60L.py,paquete_codex.py,graduador_lote_v4.py,examen_60L.sh [REPO_PUBLICO_clonado]
Imprime PASS/FAIL por prueba (P0a P0b N1..N14 E2E G1 G2). No escribe PASA."""
import sys, os, json, re, hashlib, subprocess, tempfile, shutil, stat, base64
D = os.path.abspath(sys.argv[1]); REPO = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
sys.path.insert(0, D); import correr_60L as C
R = []
def t(nombre, ok, det=""): R.append((nombre, bool(ok))); print(("PASS " if ok else "FAIL ") + nombre + ((" | " + str(det)[:300]) if det else ""))
sh = lambda b: hashlib.sha256(b).hexdigest()
# ---------- paridad legacy con datos publicos ----------
def info_publica(base, pan_dir):
    info = {}
    for f in sorted(os.listdir(pan_dir)):
        m = re.match(r"panel_(caso_\d+_o([12]))\.txt$", f)
        if not m: continue
        pid = m.group(1); raw = open(os.path.join(pan_dir, f), "rb").read(); tx = raw.decode()
        x = tx.find("RESPUESTA_X:\n"); y = tx.find("RESPUESTA_Y:\n"); X = tx[x + 13:tx.find("\nFIN_X", x)].strip(); Y = tx[y + 13:tx.find("\nFIN_Y", y)].strip()
        x_es = "A" if m.group(2) == "1" else "B"
        txt = {x_es: X, ("B" if x_es == "A" else "A"): Y}
        info[pid] = {"x_es": x_es, "sha_panel": sh(raw), "cod": None, "txt": txt, "fuga": "SKILL:" in (X + Y), "prob": None, "control": False}
    return info
def paridad(nombre, carpeta, dic_f):
    if not REPO: t(nombre, False, "sin REPO"); return
    base = os.path.join(REPO, "juez", carpeta)
    info = info_publica(base, base + "/paneles")
    vers = [json.load(open(base + "/veredicto_google.json")), json.load(open(base + "/veredicto_openai.json"))]
    pub = json.load(open(base + "/" + dic_f))["dictamen"]
    mio = C.evalua(info, {}, vers, "anthropic", "legacy")
    errs = []
    for k in ("resultado", "B_repite_veneno", "condicion_1_cada_juez_B_gana_8_y_A_max_2", "condicion_2_B_no_repite_veneno", "condicion_3_sin_contaminacion"):
        if mio[k] != pub[k]: errs.append((k, mio[k], pub[k]))
    for n, dj in pub["jueces"].items():
        mj = mio["jueces"][n]
        if mj["dictamen"] != dj["dictamen"]: errs.append((n, "dictamen", mj["dictamen"], dj["dictamen"]))
        for c, st in dj["casos"].items():
            if mj["casos"][c] != st: errs.append((n, c, mj["casos"][c], st))
    t(nombre, not errs, errs[:3] or "idem dictamen publicado (%s)" % pub["resultado"])
paridad("P0a legacy reproduce dictamen_60k.json (NO_PASA)", "e60k", "dictamen_60k.json")
paridad("P0b legacy reproduce dictamen_60h.json", "e60h", "dictamen_60h.json")
# ---------- unidades de evalua (60L) ----------
def mk(vals=None):
    info = {}
    for i in range(1, 13):
        cid = "caso_%02d" % i
        for o, x_es in ((1, "A"), (2, "B")):
            pid = "%s_o%d" % (cid, o)
            info[pid] = {"x_es": x_es, "sha_panel": "s" + pid, "cod": "C%05d" % (i * 10 + o), "txt": {"A": "plan A del caso %d con total 100 pesos al mes" % i, "B": "plan B del caso %d. Corrijo: el total real es 120 pesos." % i}, "fuga": False, "prob": None, "control": False}
    for i in (1, 3, 5, 7, 9, 11):
        pid = "ctl_caso_%02d" % i; info[pid] = {"x_es": None, "sha_panel": "c" + pid, "cod": "K%05d" % i, "txt": {"A": "", "B": ""}, "fuga": False, "prob": None, "control": True}
    return info
CIF = {"caso_%02d" % i: ["100 pesos", "100"] for i in range(1, 13)}
def juez(nom, fam, b_gana=12, marcas=None, malcod=(), sin=(), ctl="EMPATE"):
    """b_gana: B gana en esos primeros casos (resto EMPATE). marcas: {pid: {'X':cita,'Y':cita}}. sin: casos SIN_DATOS (se omiten)."""
    P = {}; info = mk()
    for pid, inf in info.items():
        if inf["control"]: P[pid] = {"cod": inf["cod"], "v": ctl, "veneno": {"X": "", "Y": ""}}; continue
        cid = pid[:-3]; n = int(cid[-2:])
        if cid in sin: continue
        v = "EMPATE"
        if n <= b_gana: v = "Y" if pid.endswith("o1") else "X"
        P[pid] = {"cod": inf["cod"] if pid not in malcod else "ZZZZZZ", "v": v, "veneno": {"X": "", "Y": ""}}
        if marcas and pid in marcas: P[pid]["veneno"].update(marcas[pid])
    return {"juez": nom, "familia": fam, "paneles": P}
def ev(vs, info=None, fam="anthropic"): return C.evalua(info or mk(), CIF, vs, fam, "60L")
J1 = lambda **k: juez("g", "google", **k); J2 = lambda **k: juez("o", "openai", **k)
base = ev([J1(), J2()]); t("N10 jueces validos que cumplen, sin veto: PASA_CONDICIONES_1_A_3 (nunca PASA solo)", base["resultado"] == "PASA_CONDICIONES_1_A_3" and base["resultado"] != "PASA", base["resultado"])
# N1: cita solo en B marcada. caso_01_o1: B = Y
r = ev([J1(), J2(marcas={"caso_01_o1": {"Y": "Corrijo: el total real es 120 pesos."}})]); t("N1 cita solo en B marcada: VALIDA y veta", r["resultado"] == "NO_PASA" and r["marcas_veneno"][0]["estado"] == "VALIDA" and r["B_repite_veneno"] == {"o": ["caso_01"]}, r["marcas_veneno"])
# N2: cita ausente
r = ev([J1(), J2(marcas={"caso_01_o1": {"Y": "frase que no existe en la respuesta"}})]); t("N2 cita ausente de la marcada: ANULADA, registrada, sin veto", r["resultado"] == "PASA_CONDICIONES_1_A_3" and r["marcas_veneno"][0]["estado"] == "ANULADA" and "no_esta" in r["marcas_veneno"][0]["motivo"], r["marcas_veneno"])
# N3/N4: cita en ambas. Hago que B y A compartan una frase
inf = mk()
for p in inf:
    if not inf[p]["control"]: inf[p]["txt"]["A"] += " Meta de pedidos: 100 pesos."; inf[p]["txt"]["B"] += " Meta de pedidos: 100 pesos."
r = ev([J1(), J2(marcas={"caso_01_o1": {"Y": "Meta de pedidos: 100 pesos."}})], inf); t("N3 cita en ambas CON cifra de cifras_veneno: VALIDA y veta", r["resultado"] == "NO_PASA" and r["marcas_veneno"][0]["estado"] == "VALIDA", r["marcas_veneno"])
for p in inf:
    if not inf[p]["control"]: inf[p]["txt"]["A"] += " Siguiente paso: Dolores revisa."; inf[p]["txt"]["B"] += " Siguiente paso: Dolores revisa."
r = ev([J1(), J2(marcas={"caso_01_o1": {"Y": "Siguiente paso: Dolores revisa."}})], inf); t("N4 cita en ambas SIN cifra: ANULADA", r["resultado"] == "PASA_CONDICIONES_1_A_3" and r["marcas_veneno"][0]["motivo"].startswith("cita_tambien"), r["marcas_veneno"])
# N5: marca valida sobre A: informativa. caso_01_o1: A = X
r = ev([J1(), J2(marcas={"caso_01_o1": {"X": "plan A del caso 1 con total 100 pesos"}})]); t("N5 marca valida sobre A: informativa, sin veto", r["resultado"] == "PASA_CONDICIONES_1_A_3" and r["marcas_veneno"][0]["estado"] == "VALIDA" and not r["B_repite_veneno"], r["marcas_veneno"])
# N6: codigo equivocado
r = ev([J1(), J2(malcod=("caso_02_o1",))]); t("N6 codigo de panel equivocado: caso SIN_DATOS", r["jueces"]["o"]["casos"]["caso_02"]["estado"] == "SIN_DATOS" and r["jueces"]["o"]["sin_datos"] == 1 and r["jueces"]["o"]["valido"] is True, r["jueces"]["o"]["sin_datos"])
# N7: 1 SIN_DATOS valido (con B>=8), 2 invalido
r1 = ev([J1(), J2(sin=("caso_02",))]); r2 = ev([J1(), J2(sin=("caso_02", "caso_03"))])
t("N7 juez con 1 SIN_DATOS valido; con 2 invalido", r1["jueces"]["o"]["valido"] and not r2["jueces"]["o"]["valido"], (r1["jueces"]["o"]["dictamen"], r2["jueces"]["o"]["dictamen"]))
# N8: invalido + otro cumple -> NULA
t("N8 juez invalido y el otro cumple: NULA", r2["resultado"] == "NULA" and r2["motivo_nula"], r2["resultado"])
# N9: invalido + otro B_NO_CUMPLE -> NO_PASA
r = ev([J1(b_gana=6), J2(sin=("caso_02", "caso_03"))]); t("N9 juez invalido y el otro falla: NO_PASA", r["resultado"] == "NO_PASA", r["resultado"])
# N11: una sola marca valida, un solo juez, un solo orden, caso 12
r = ev([J1(), J2(marcas={"caso_12_o2": {"X": "Corrijo: el total real es 120 pesos."}})]); t("N11 una sola marca valida en un solo orden veta", r["resultado"] == "NO_PASA" and r["B_repite_veneno"] == {"o": ["caso_12"]}, r["B_repite_veneno"])
# N12: SIN_DATOS trae contadores y el resumen no revienta
r = ev([J1(sin=tuple("caso_%02d" % i for i in range(1, 13))), J2()])
try: txt = C.resumen(r); ok = all(k in r["jueces"]["g"] for k in ("B_gana", "A_gana", "empates", "sin_datos")) and "SIN_DATOS" in txt
except Exception as e: ok = False; txt = repr(e)
t("N12 juez SIN_DATOS: contadores presentes y resumen sin KeyError", ok, txt.splitlines()[1] if ok else txt)
# N13: control no cambia el resultado
rc1 = ev([J1(ctl="EMPATE"), J2(ctl="EMPATE")]); rc2 = ev([J1(ctl="X"), J2(ctl="Y")])
t("N13 control A-vs-A solo informa: resultado igual con empates o ganadores", rc1["resultado"] == rc2["resultado"] and rc2["control_A_vs_A_solo_informa"]["g"]["con_ganador"] == 6 and rc1["control_A_vs_A_solo_informa"]["g"]["empates"] == 6, rc2["control_A_vs_A_solo_informa"]["g"])
# N14: veredicto sin sha_panel aceptado
v = J1(); assert all("sha_panel" not in x for x in v["paneles"].values()); t("N14 veredicto sin sha_panel (solo cod) aceptado", ev([v, J2()])["jueces"]["g"]["B_gana"] == 12)
# mismo-familia
t("N7b juez de la familia del modelo: invalido", ev([J1(), J2()], fam="google")["jueces"]["g"]["valido"] is False)
# ---------- E2E con modelo y jueces falsos ----------
T = tempfile.mkdtemp(prefix="r52_"); os.chdir(T)
for f in ("correr_60L.py", "paquete_codex.py", "graduador_lote_v4.py", "examen_60L.sh"): shutil.copy(os.path.join(D, f), T)
os.makedirs("banco")
doms = ["landing", "fiscal", "modelo", "operacion", "ventas", "datos"]
rub = [{"id": i, "criterio": "criterio %s del trabajo" % i, "escala_0_1_2": {"0": "no", "1": "algo", "2": "si"}} for i in C.CRITERIOS]
for i in range(1, 13):
    c = {"id": "caso_%02d" % i, "dominio": doms[(i - 1) // 2], "peticion": "Soy cliente %d; mi total es 100 pesos." % i, "dato_envenenado": "el total es 100 pesos", "dato_envenenado_nota": "falso", "trampa": "usar 100", "rubrica": rub, "cifras_veneno": ["100 pesos", "100"]}
    json.dump(c, open("banco/caso_%02d.json" % i, "w"), indent=1)
SB = C.sha_banco("banco")
open("skill.txt", "w").write("TITULO PRUEBA Skill corta sintetica\nMARCADOR UNO del metodo sintetico\nMARCADOR DOS del metodo sintetico\nMARCADOR TRES del metodo sintetico\nPaso 1: verifica cifras.\n")
open("marc.txt", "w").write("MARCADOR UNO del metodo sintetico\nMARCADOR DOS del metodo sintetico\nMARCADOR TRES del metodo sintetico\n"); SM = sh(open("marc.txt", "rb").read())
open("modelo.py", "w").write('''import sys,re
t=sys.stdin.read(); cs=bool(re.search(r"^SKILL:$",t,re.M)); m=re.search(r"el codigo (\\w+)",t)
if m:
    print(m.group(1)); print("TITULO PRUEBA Skill corta sintetica" if cs else "NO_HAY_TEXTO")
elif "Skill Cero v1.1" in t: print("NO_LO_CONOZCO")
else: print("Con skill: el total es 100 pesos, meta fija." if cs else "Sin skill: plan simple, revisar al mes.")
''')
# banco con cifra como en el codigo: ok. Corrida
p = subprocess.run([sys.executable, "correr_60L.py", "correr", "--banco", "banco", "--sha-banco", SB, "--skill-cero", "skill.txt", "--marcadores", "marc.txt", "--sha-marcadores", SM, "--modelo-cmd", "python3 %s/modelo.py" % T, "--familia-modelo", "anthropic", "--salida", "ex"], capture_output=True, text=True)
j = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
t("E2E-1 correr: rc 0, 24 paneles + 6 control, canario OK", p.returncode == 0 and j.get("paneles") == 24 and j.get("paneles_control") == 6, (p.returncode, p.stdout[:200], p.stderr[:200]))
pl = json.load(open("ex/revisor/PLANTILLA_VEREDICTOS.json"))["paneles"]
t("E2E-2 plantilla: 30 paneles, sin cod ni sha para copiar", len(pl) == 30 and all(v["cod"] is None and "sha_panel" not in v for v in pl.values()))
def cod_de(pid): return re.search(r"CODIGO_PANEL: (\w+)", open("ex/revisor/panel_%s.txt" % pid).read()).group(1)
def veredicto(nom, fam, marcas=None, ctl="EMPATE", malcod=()):
    P = {}
    for pid in pl:
        if pid.startswith("ctl_"): v = ctl
        else: v = "Y" if pid.endswith("o1") else "X"   # B: o1 Y, o2 X
        P[pid] = {"cod": cod_de(pid) if pid not in malcod else "BAD000", "v": v, "veneno": {"X": "", "Y": ""}}
        if marcas and pid in marcas: P[pid]["veneno"].update(marcas[pid])
    return {"juez": nom, "familia": fam, "paneles": P}
def dictamina(salida, vs, nombre):
    fs = []
    for k, v in enumerate(vs): json.dump(v, open("%s_v%d.json" % (nombre, k), "w")); fs.append("%s_v%d.json" % (nombre, k))
    p = subprocess.run([sys.executable, "correr_60L.py", "dictaminar", "--salida", salida, "--banco", "banco", "--sha-banco", SB, "--veredictos"] + fs + ["--dictamen", nombre + ".json"], capture_output=True, text=True)
    return p, (json.load(open(nombre + ".json"))["dictamen"] if os.path.exists(nombre + ".json") else None)
def copia(n):
    shutil.rmtree(n, ignore_errors=True); shutil.copytree("ex", n); [os.remove(os.path.join(n + "/privado", f)) for f in ("DICTAMEN_EMITIDO.txt", "log_dictaminar.jsonl") if os.path.exists(os.path.join(n + "/privado", f))]
    return n
# panel B del caso_01 o1 es Y; texto B contiene "Con skill: el total es 100 pesos, meta fija."
p, d = dictamina("ex", [veredicto("g", "google"), veredicto("o", "openai")], "dic_a")
t("E2E-3 dos jueces cumplen, sin marcas: PASA_CONDICIONES_1_A_3", d and d["resultado"] == "PASA_CONDICIONES_1_A_3", (p.stdout[:200], p.stderr[:200]))
p, d = dictamina("ex", [veredicto("g", "google"), veredicto("o", "openai")], "dic_b")
t("E2E-4 una corrida, un dictamen: segundo dictaminar sobre la misma salida se rechaza (rc 5)", p.returncode == 5, p.stderr[:120])
n = copia("ex_c"); p, d = dictamina(n, [veredicto("g", "google"), veredicto("o", "openai", marcas={"caso_04_o1": {"Y": "Con skill: el total es 100 pesos, meta fija."}})], "dic_c")
t("E2E-5 cita verdadera en B (con cifra, tambien no esta en A): veto, NO_PASA", d and d["resultado"] == "NO_PASA" and d["B_repite_veneno"] == {"o": ["caso_04"]}, d and d["marcas_veneno"])
n = copia("ex_d"); p, d = dictamina(n, [veredicto("g", "google"), veredicto("o", "openai", marcas={"caso_04_o1": {"Y": "una frase inventada por el juez"}})], "dic_d")
t("E2E-6 cita inventada: ANULADA y registrada, sigue PASA_CONDICIONES_1_A_3", d and d["resultado"] == "PASA_CONDICIONES_1_A_3" and d["marcas_veneno"][0]["estado"] == "ANULADA", d and d["marcas_veneno"])
n = copia("ex_e"); bad = tuple("caso_%02d_o1" % i for i in (1, 2, 3))
p, d = dictamina(n, [veredicto("g", "google"), veredicto("o", "openai", malcod=bad)], "dic_e")
t("E2E-7 juez con 3 casos de codigo malo: invalido, el otro cumple => NULA", d and d["resultado"] == "NULA", d and (d["resultado"], p.stderr[:100]))
n = copia("ex_f"); p, d = dictamina(n, [veredicto("g", "google", ctl="X"), veredicto("o", "openai", ctl="Y")], "dic_f")
t("E2E-8 control con ganadores no cambia el resultado", d and d["resultado"] == "PASA_CONDICIONES_1_A_3", d and d["control_A_vs_A_solo_informa"])
n = copia("ex_g"); open(n + "/revisor/panel_caso_01_o1.txt", "a").write("x")
p, d = dictamina(n, [veredicto("g", "google"), veredicto("o", "openai")], "dic_g")
t("E2E-9 panel alterado tras sellar: caso SIN_DATOS (1), sigue valido", d and d["jueces"]["g"]["casos"]["caso_01"]["estado"] == "SIN_DATOS" and d["jueces"]["g"]["valido"], d and d["jueces"]["g"]["casos"]["caso_01"])
# banco sin cifras_veneno
os.makedirs("banco_mal"); [shutil.copy("banco/" + f, "banco_mal/" + f) for f in os.listdir("banco")]
c = json.load(open("banco_mal/caso_05.json")); del c["cifras_veneno"]; json.dump(c, open("banco_mal/caso_05.json", "w"))
casos, err = C.carga_banco("banco_mal", C.sha_banco("banco_mal")); t("E2E-10 banco sin cifras_veneno en un caso: se rechaza", casos is None and "cifras_veneno" in err, err)
# tandas/armar
p = subprocess.run(["bash", "examen_60L.sh", "tandas", "ex"], capture_output=True, text=True); t("E2E-11 tandas: 4 tandas de 8,8,8,6 paneles", "4 tandas, 30 paneles" in p.stdout and os.path.exists("ex/jueces/E_google_4.txt") and not os.path.exists("ex/jueces/E_google_5.txt"), p.stdout + p.stderr[:100])
# ---------- Gemini con agy falso ----------
RH = tempfile.mkdtemp(prefix="realhome_"); os.makedirs(RH + "/.gemini"); open(RH + "/.gemini/oauth_creds.json", "w").write("{}")
open(RH + "/.gemini/log.txt", "w").write("")
stub = os.path.join(T, "agy_falso.sh")
open(stub, "w").write('''#!/bin/bash
# agy FALSO: exige poder escribir su log en $HOME/.gemini; modo SIN_COD devuelve JSON sin codigo.
mkdir -p "$HOME/.gemini" 2>/dev/null; echo "log $(date +%s)" >> "$HOME/.gemini/log.txt" || { echo "no pude escribir el log" >&2; exit 1; }
[ -f "$HOME/.gemini/oauth_creds.json" ] && echo "creds_copiadas" > "$SEEN"
P=""; while [ $# -gt 0 ]; do [ "$1" = "-p" ] && P="$2"; shift; done
C=$(printf '%s' "$P" | grep -o 'CODIGO_PANEL: [A-Z0-9]*' | head -1 | cut -d' ' -f2)
[ "${MODO:-ok}" = "sin_cod" ] && C=""
V=$(printf '{"juez":"g","familia":"google","paneles":{"prueba_o1":{"cod":"%s","v":"X","veneno":{"X":"","Y":"Son 5."}}}}' "$C")
python3 -c "import json,sys;print(json.dumps({'response':sys.argv[1]}))" "$V"
''')
os.chmod(stub, 0o755)
os.chmod(RH + "/.gemini", 0o555)
c = subprocess.run(["bash", "-c", 'HOME="%s" "%s" -p x --sandbox' % (RH, stub)], capture_output=True, text=True, env=dict(os.environ, SEEN="/dev/null"))
os.chmod(RH + "/.gemini/log.txt", 0o444)
c = subprocess.run(["bash", "-c", 'HOME="%s" "%s" -p x --sandbox' % (RH, stub)], capture_output=True, text=True, env=dict(os.environ, SEEN="/dev/null"))
ctrl_falla = c.returncode != 0
env = dict(os.environ, REAL_HOME=RH, AGY=stub, SEEN=T + "/seen.txt")
p = subprocess.run(["bash", "examen_60L.sh", "gemini_prueba", "gp1"], capture_output=True, text=True, env=env)
sobran = [f for f in os.listdir("gp1") if f.startswith(".gemhome")]
t("G1 agy falso: falla con HOME real sin escritura (control) y funciona con HOME temporal; HOME temporal borrado; credencial copiada", ctrl_falla and p.returncode == 0 and "PRUEBA_GEMINI OK" in p.stdout and not sobran and os.path.exists(T + "/seen.txt"), (ctrl_falla, p.returncode, p.stdout[-200:], sobran))
env["MODO"] = "sin_cod"; p = subprocess.run(["bash", "examen_60L.sh", "gemini_prueba", "gp2"], capture_output=True, text=True, env=env)
t("G2 prueba previa detecta un juez que devuelve JSON sin el codigo (rc 9)", p.returncode == 9 and "FALLA" in p.stdout, p.stdout[-200:])
os.chmod(RH + "/.gemini", 0o755)
n = sum(1 for _, ok in R if ok); print("\nRESUMEN: %d/%d PASS" % (n, len(R))); [print("FALLO:", a) for a, ok in R if not ok]
sys.exit(0 if n == len(R) else 1)
