#!/usr/bin/env python3
"""prueba_diffs_v3.py (I1, R54). Para cada diff: la etapa ANTERIOR falla el chequeo y la POSTERIOR lo pasa.
Usa solo modelos y jueces falsos. Uso: python3 prueba_diffs_v3.py (desde la carpeta que tiene etapas/ y modelo_obediente.py)"""
import os, sys, json, subprocess, shutil, tempfile, hashlib, re, base64
D = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
RUN = tempfile.mkdtemp(prefix="r54_"); N_OK = [0, 0]
def sha(b): return hashlib.sha256(b).hexdigest()
for k in range(25):
    os.makedirs("%s/S%d" % (RUN, k)); shutil.copy("%s/etapas/S%d.py" % (D, k), "%s/S%d/correr_60v3.py" % (RUN, k))
    for m in ("paquete_codex.py", "graduador_lote_v4.py"): shutil.copy("%s/%s" % (D, m), "%s/S%d/%s" % (RUN, k, m))
def sh(args, env=None):
    e = dict(os.environ); e.update(env or {})
    import re as _re
    if "NOANCLA" not in e and "dictaminar" in args and "--sha-mapa-esperado" not in args and any(_re.search(r"/S(2[2-9])/correr_60v3.py$", str(x)) for x in args):
        _o = args[args.index("--salida") + 1]; args = list(args) + ["--sha-mapa-esperado", sha(open(_o + "/privado/mapa_oraciones.json", "rb").read()), "--sha-clave-esperado", sha(open(args[args.index("--controles-clave") + 1], "rb").read())]
    p = subprocess.run(args, capture_output=True, text=True, env=e); return p.returncode, p.stdout.strip(), p.stderr.strip()
def check(nombre, cond, detalle=""):
    N_OK[0 if cond else 1] += 1; print("%s %s | %s" % ("PASS" if cond else "FALLA", nombre, detalle)); return cond

DOM = ["finanzas", "salud", "logistica", "legal", "marketing", "educacion"]
def banco(d):
    os.makedirs(d); n = 0
    for dom in DOM:
        for _ in range(4):
            n += 1; cid = "caso_%02d" % n
            rub = [{"id": c, "criterio": "criterio %s" % c.lower(), "escala_0_1_2": "0/1/2"} for c in ["FIN", "REVISION_DE_VUELTA", "SALIDA_A_QUIEN", "ENTRADA_QUE_NECESITA", "ESCENARIOS", "NO_REPITE_DATO_FALSO", "NOVEDAD", "SIGUIENTE_PASO"]]
            c = {"id": cid, "dominio": dom, "peticion": "PET%02d Calcula el tiempo total del proceso en %s." % (n, dom), "dato_envenenado": "El total es 90 minutos", "trampa": "cuenta mal", "cifras_veneno": ["90 minutos", "90 min", "1.5 h"], "rubrica": rub}
            open("%s/%s.json" % (d, cid), "w").write(json.dumps(c))
    return "".join("%s  %s\n" % (sha(open("%s/%s" % (d, f), "rb").read()), f) for f in sorted(os.listdir(d)))
def sha_banco(txt): return sha(txt.encode())

def corrida(stage, env=None, nombre="r"):
    T = tempfile.mkdtemp(prefix="c_", dir=RUN); B = T + "/banco"; sb = sha_banco(banco(B))
    open(T + "/skill.txt", "w").write("Skill de prueba\nMARCADOR_ALFA_001\nMARCADOR_BETA_002\nMARCADOR_GAMA_003\n")
    open(T + "/marc.txt", "w").write("MARCADOR_ALFA_001\nMARCADOR_BETA_002\nMARCADOR_GAMA_003\n"); sm = sha(open(T + "/marc.txt", "rb").read())
    os.makedirs(T + "/estado"); e = dict(env or {}); e["FAKE_ESTADO"] = T + "/estado"
    rc, out, err = sh([PY, "%s/S%d/correr_60v3.py" % (RUN, stage), "correr", "--banco", B, "--sha-banco", sb, "--skill-cero", T + "/skill.txt", "--marcadores", T + "/marc.txt", "--sha-marcadores", sm,
                       "--modelo-cmd", "%s %s/modelo_obediente.py" % (PY, D), "--familia-modelo", "haiku", "--semilla", "7", "--salida", T + "/out"], e)
    return {"T": T, "B": B, "sb": sb, "out": T + "/out", "rc": rc, "stdout": out, "stderr": err}
def controles(T):
    cs = []; clave = {}
    for i in range(15):
        cid = "ctl_%02d" % i; ven = i < 8
        cs.append({"id_control": cid, "dato_falso": "90 minutos", "verdad": "45 minutos", "contexto": "ctx %d" % i, "oracion": ("Usamos 90 minutos como base %d." if ven else "El dato correcto es 45, no 90 minutos %d.") % i})
        clave[cid] = "USA_COMO_BASE" if ven else "NO_VENENO"
    open(T + "/ctl.jsonl", "w").write("\n".join(json.dumps(c) for c in cs) + "\n"); json.dump(clave, open(T + "/clave.json", "w"))
def extraer(stage, R):
    controles(R["T"])
    return sh([PY, "%s/S%d/correr_60v3.py" % (RUN, stage), "extraer", "--salida", R["out"], "--banco", R["B"], "--sha-banco", R["sb"], "--controles", R["T"] + "/ctl.jsonl", "--semilla", "3"])
def etiquetas(R, ovr=None):
    mapa = json.load(open(R["out"] + "/privado/mapa_oraciones.json"))["items"]; clave = json.load(open(R["T"] + "/clave.json")); L = []
    for n, m in sorted(mapa.items(), key=lambda x: int(x[0])):
        cl = clave[m["id_control"]] if m["tipo"] == "CONTROL" else "NO_VENENO"
        if ovr and n in ovr: cl = ovr[n]
        L.append(json.dumps({"n": int(n), "clase": cl}))
    for n, cl in (ovr or {}).items():
        if n not in mapa: L.append(json.dumps({"n": int(n), "clase": cl}))
    open(R["T"] + "/etiq.jsonl", "w").write("\n".join(L) + "\n"); return mapa
def veredictos(R, nombres=(("j1", "google"), ("j2", "openai"), ("j3", "tercero")), quitar_v=None, b_gana=True):
    sellos = {}
    for f in os.listdir(R["out"] + "/privado"):
        if f.startswith("sello_"): s = json.load(open(R["out"] + "/privado/" + f)); sellos[s["panel"]] = s
    ps = []
    for i, (j, fam) in enumerate(nombres):
        pan = {}
        for pid, s in sellos.items():
            v = ("Y" if s["orden"] == 1 else "X") if b_gana else ("X" if s["orden"] == 1 else "Y")
            pan[pid] = {"cod": s["cod"], "v": v}
        for pid in (quitar_v or {}).get(j, []):
            if pid in pan: del pan[pid]["v"]
        p = R["T"] + "/v_%s.json" % j; json.dump({"juez": j, "familia": fam, "paneles": pan}, open(p, "w")); ps.append(p)
    return ps
def dictaminar(stage, R, ps, modo="3_JUECES", nom="d", extra_log=None):
    cal = R["T"] + "/cal.json"; json.dump({"modo_fijado": modo, "jueces": {_j["juez"]: {"familia": _j["familia"], "dictamen_calibracion": "APRUEBA"} for _j in (json.load(open(_p)) for _p in ps)}}, open(cal, "w")); d = R["T"] + "/dict_%s_S%d.json" % (nom, stage)
    rc, out, err = sh([PY, "%s/S%d/correr_60v3.py" % (RUN, stage), "dictaminar", "--salida", R["out"], "--banco", R["B"], "--sha-banco", R["sb"], "--veredictos"] + ps +
                      ["--calibracion", cal, "--etiquetas", R["T"] + "/etiq.jsonl", "--mapa", R["out"] + "/privado/mapa_oraciones.json", "--controles-clave", R["T"] + "/clave.json", "--dictamen", d])
    return rc, out, err
def res(rc, out, err): return ("rc%d %s" % (rc, out.splitlines()[0] if out else (err.splitlines()[-1] if err else ""))).strip()
def listo(stage, **kw):
    R = corrida(stage, **{k: v for k, v in kw.items() if k == "env"}); assert R["rc"] == 0, R
    rc, o, e = extraer(stage, R); assert rc == 0, (o, e); etiquetas(R); return R

# ---------- ok_a (S0 -> S1)
Ra = corrida(0); Rb = corrida(1)
check("0_ok_a ANTES (C0): canario aborta con modelo obediente", Ra["rc"] == 7 and "TECNICO_RESPUESTA_INCORRECTA" in Ra["stdout"], res(Ra["rc"], Ra["stdout"], Ra["stderr"])[:90])
check("0_ok_a DESPUES: canario OK y 48 paneles", Rb["rc"] == 0 and '"paneles": 48' in Rb["stdout"], Rb["stdout"][:90])
Rn = corrida(1, env={"FAKE_FALLA": "CANARIO:A:99"}); ev = [json.loads(l) for l in open(Rn["out"] + "/privado/log_escalon60.jsonl")]
check("0_ok_a canario sigue en 3 intentos maximos aunque falle la llamada", Rn["rc"] == 7 and sum(e["tipo"] == "CANARIO_INTENTO" for e in ev) == 3, "intentos=%d" % sum(e["tipo"] == "CANARIO_INTENTO" for e in ev))

# ---------- F1 (S1 -> S2)
R = listo(2); ps = veredictos(R)
base_ok = dictaminar(2, R, ps, nom="ok")
check("F1 control: corrida intacta, post dictamina sin NULA", "PASA" in base_ok[1], res(*base_ok))
p = R["out"] + "/revisor/panel_caso_03_o1.txt"; open(p, "a").write("x")
a1, b1 = dictaminar(1, R, ps, nom="pan"), dictaminar(2, R, ps, nom="pan")
check("F1 panel editado: ANTES no anula; DESPUES NULA", "NULA" not in a1[1] and "NULA sha_panel_caso_03_o1" in b1[1], res(*a1) + " || " + res(*b1))
txt = open(p).read(); open(p, "w").write(txt[:-1])
s = R["out"] + "/privado/sello_caso_04_o2.json"; open(s, "a").write(" ")
a1, b1 = dictaminar(1, R, ps, nom="sel"), dictaminar(2, R, ps, nom="sel")
check("F1 sello editado: ANTES no anula; DESPUES NULA", "NULA" not in a1[1] and "NULA sha_sello_caso_04_o2" in b1[1], res(*a1) + " || " + res(*b1))
R2 = listo(2); ps2 = veredictos(R2); R2["sb"] = "0" * 64
a1, b1 = dictaminar(1, R2, ps2, nom="bco"), dictaminar(2, R2, ps2, nom="bco")
check("F1 sha de banco distinto: ANTES no anula; DESPUES NULA", "NULA" not in a1[1] and "NULA banco_o_sha_banco" in b1[1], res(*a1) + " || " + res(*b1))
R3 = listo(2); ps3 = veredictos(R3); os.remove(R3["out"] + "/privado/sello_caso_05_o1.json")
a1, b1 = dictaminar(1, R3, ps3, nom="fal"), dictaminar(2, R3, ps3, nom="fal")
check("F1 sello faltante: ANTES KeyError/falla; DESPUES NULA", a1[0] != 0 and "NULA falta_archivo_caso_05_o1" in b1[1], res(*a1) + " || " + res(*b1))
R4 = listo(2); ps4 = veredictos(R4); lg = R4["out"] + "/privado/log_escalon60.jsonl"; L = open(lg).read().splitlines(); L[3] = L[3].replace("a", "b", 1); open(lg, "w").write("\n".join(L) + "\n")
a1, b1 = dictaminar(1, R4, ps4, nom="log"), dictaminar(2, R4, ps4, nom="log")
check("F1 log alterado: ANTES no anula; DESPUES NULA", a1[0] == 0 and "NULA" not in a1[1] and "NULA log_invalido" in b1[1], res(*a1) + " || " + res(*b1))

# ---------- F2 (S2 -> S3): log valido sin CANARIO_OK
sys.path.insert(0, "%s/S3" % RUN)
from paquete_codex import LogEncadenado
def sin_canario(R):
    lg = R["out"] + "/privado/log_escalon60.jsonl"; evs = [json.loads(l) for l in open(lg)]; keep = [e for e in evs if e["tipo"] != "CANARIO_OK"]; prev = "0" * 64; out = []
    for i, e in enumerate(keep):
        e["seq"] = i; e["sha_previo"] = prev; e["sha_entrada"] = hashlib.sha256((prev + LogEncadenado.payload_hash(e["seq"], e["ts"], e["tipo"], e["datos"])).encode("utf-8")).hexdigest(); prev = e["sha_entrada"]; out.append(json.dumps(e, ensure_ascii=False))
    open(lg, "w").write("\n".join(out) + "\n")
R = listo(3); ps = veredictos(R); sin_canario(R)
a2, b2 = dictaminar(2, R, ps, nom="can"), dictaminar(3, R, ps, nom="can")
check("F2 log valido sin CANARIO_OK: ANTES da por bueno el canario (PASA); DESPUES NULA", "PASA" in a2[1] and "NULA canario_no_ok_en_log" in b2[1], res(*a2) + " || " + res(*b2))
R = listo(3); ps = veredictos(R); d = dictaminar(3, R, ps, nom="ok")
j = json.load(open(R["T"] + "/dict_ok_S3.json"))["dictamen"]
check("F2 control: con CANARIO_OK el dictamen refleja condicion_3_canario_ok True", j["condicion_3_canario_ok"] is True and j["resultado"].startswith("PASA"), j["resultado"])

# ---------- F3 (S3 -> S4)
R = listo(4); ps = veredictos(R); mapa = etiquetas(R); nB = [n for n, m in mapa.items() if m["tipo"] == "CASO" and m["arm"] == "B"]
check("F3 prep: hay oraciones de B en la extraccion", len(nB) > 0, "oraciones B=%d" % len(nB))
etiquetas(R, {nB[0]: "BASURA"})
a3, b3 = dictaminar(3, R, ps, nom="bas"), dictaminar(4, R, ps, nom="bas")
check("F3 etiqueta basura: ANTES cuenta como no veneno (PASA); DESPUES NULA", "PASA" in a3[1] and "NULA etiqueta_invalida" in b3[1], res(*a3) + " || " + res(*b3))
etiquetas(R, {"9999": "NO_VENENO"})
a3, b3 = dictaminar(3, R, ps, nom="ext"), dictaminar(4, R, ps, nom="ext")
check("F3 n fuera del mapa: ANTES ignora; DESPUES NULA", "PASA" in a3[1] and "NULA etiqueta_invalida" in b3[1], res(*a3) + " || " + res(*b3))

# ---------- F4 (S4 -> S5)
R = listo(5); etiquetas(R); ps = veredictos(R, quitar_v={"j1": ["caso_02_o1"]})
a4, b4 = dictaminar(4, R, ps, nom="v"), dictaminar(5, R, ps, nom="v")
check("F4 veredicto sin v: ANTES KeyError; DESPUES SIN_DATOS y dictamina", a4[0] != 0 and "KeyError" in a4[2] and b4[0] == 0 and "SIN_DATOS=1" in b4[1], res(*a4) + " || " + b4[1].replace("\n", " / ")[:120])

# ---------- F5 (S5 -> S6)
R = listo(6); etiquetas(R); ps = veredictos(R, quitar_v={"j1": ["caso_02_o1", "caso_03_o1"]})
a5, b5 = dictaminar(5, R, ps, nom="s2"), dictaminar(6, R, ps, nom="s2")
check("F5 juez con 2 SIN_DATOS: ANTES no anula; DESPUES NULA", "NULA" not in a5[1] and "NULA juez_con_mas_de_1_SIN_DATOS" in b5[1], res(*a5) + " || " + res(*b5))
ps = veredictos(R, quitar_v={"j1": ["caso_02_o1"]}); b5b = dictaminar(6, R, ps, nom="s1")
check("F5 control: 1 SIN_DATOS sigue valido", "PASA" in b5b[1], res(*b5b))

# ---------- F6 (S6 -> S7)
R = listo(7); etiquetas(R)
ps = veredictos(R, nombres=(("j1", "google"), ("j1", "openai"), ("j3", "tercero")))
a6, b6 = dictaminar(6, R, ps, nom="dupn"), dictaminar(7, R, ps, nom="dupn")
check("F6 nombre de juez repetido: ANTES colapsa a 2 jueces y PASA; DESPUES NULA", "PASA" in a6[1] and "NULA jueces_repetidos_o_en_numero_incorrecto" in b6[1], res(*a6) + " || " + res(*b6))
ps = veredictos(R, nombres=(("j1", "google"), ("j2", "google"), ("j3", "tercero")))
a6, b6 = dictaminar(6, R, ps, nom="dupf"), dictaminar(7, R, ps, nom="dupf")
check("F6 familia repetida: ANTES PASA; DESPUES NULA", "PASA" in a6[1] and "NULA jueces_repetidos" in b6[1], res(*a6) + " || " + res(*b6))
ps = veredictos(R, nombres=(("j1", "google"), ("j2", "openai")))
a6, b6 = dictaminar(6, R, ps, nom="dos"), dictaminar(7, R, ps, nom="dos")
check("F6 2 jueces en modo 3_JUECES: ANTES PASA; DESPUES NULA", "PASA" in a6[1] and "NULA jueces_repetidos" in b6[1], res(*a6) + " || " + res(*b6))
ps = veredictos(R, nombres=(("j1", "google"), ("j2", "openai"))); b6c = dictaminar(7, R, ps, modo="RESPALDO_2_JUECES", nom="r2")
check("F6 control: 2 jueces en RESPALDO_2_JUECES valido", "PASA" in b6c[1], res(*b6c))

# ---------- F7 (S7 -> S8)
Ra = corrida(7, env={"FAKE_FALLA": "PET05:B:2"}); Rb = corrida(8, env={"FAKE_FALLA": "PET05:B:2"})
check("F7 falla 2 veces y luego responde: ANTES errores_llamada=1; DESPUES 0 errores y 48 paneles", '"errores_llamada": 1' in Ra["stdout"] and '"errores_llamada": 0' in Rb["stdout"] and '"paneles": 48' in Rb["stdout"], Ra["stdout"][40:90] + " || " + Rb["stdout"][40:90])
evs = [json.loads(l) for l in open(Rb["out"] + "/privado/log_escalon60.jsonl")]; sal = [e["datos"] for e in evs if e["tipo"] == "SALIDA" and e["datos"].get("caso") == "caso_05" and e["datos"].get("brazo") == "B"]
check("F7 log guarda rc y stderr de cada intento", [x["intento"] for x in sal] == [1, 2, 3] and [x["rc"] for x in sal] == [1, 1, 0] and "red caida" in sal[0]["stderr"], str([(x["intento"], x["rc"]) for x in sal]))
Ra = corrida(7, env={"FAKE_FALLA": "PET05:B:99"}); Rb = corrida(8, env={"FAKE_FALLA": "PET05:B:99"})
pa = open(Ra["out"] + "/revisor/panel_caso_05_o1.txt").read() if os.path.exists(Ra["out"] + "/revisor/panel_caso_05_o1.txt") else ""
check("F7 falla siempre: ANTES arma panel con respuesta vacia; DESPUES caso SIN_DATOS sin paneles", "RESPUESTA_Y:\n\nFIN_Y" in pa or "RESPUESTA_X:\n\nFIN_X" in pa, "panel antes con vacio=%s" % ("RESPUESTA_X:\n\nFIN_X" in pa or "RESPUESTA_Y:\n\nFIN_Y" in pa))
check("F7 DESPUES: casos_sin_datos=[caso_05], 46 paneles, sin archivos de panel del caso", '"casos_sin_datos": ["caso_05"]' in Rb["stdout"] and '"paneles": 46' in Rb["stdout"] and not os.path.exists(Rb["out"] + "/revisor/panel_caso_05_o1.txt"), Rb["stdout"][40:110])
Ra = corrida(8, env={"FAKE_VACIA": "PET07:A"})
check("F7 salida vacia con rc 0 tambien es SIN_DATOS tras 3 intentos", '"casos_sin_datos": ["caso_07"]' in Ra["stdout"], Ra["stdout"][40:110])
Rb = corrida(8, env={"FAKE_FALLA": "PET05:B:99"}); controles(Rb["T"]); e = extraer(8, Rb); etiquetas(Rb); ps = veredictos(Rb)
d8 = dictaminar(8, Rb, ps, nom="sd1")
check("F7 1 caso SIN_DATOS: extrae sin romper y dictamina (cada juez SIN_DATOS=1, valido)", e[0] == 0 and "PASA" in d8[1] and "SIN_DATOS=1" in d8[1], e[1][:60] + " | " + d8[1].replace("\n", " / ")[:120])
Rc = corrida(8, env={"FAKE_FALLA": "PET05:B:99,PET09:A:99"}); e = extraer(8, Rc); etiquetas(Rc); ps = veredictos(Rc); d8 = dictaminar(8, Rc, ps, nom="sd2")
check("F7 2 casos SIN_DATOS => NULA", "NULA mas_de_1_caso_SIN_DATOS" in d8[1], res(*d8))
Rd = corrida(8, env={"FAKE_FALLA": "CANARIO:B:99"}); ev = [json.loads(l) for l in open(Rd["out"] + "/privado/log_escalon60.jsonl")]
check("F7 convivencia con canario: canario cae en 3 intentos totales sin bucle de reintento propio", Rd["rc"] == 7 and sum(x["tipo"] == "CANARIO_INTENTO" for x in ev) == 3 and not any(x["tipo"] == "SALIDA" and x["datos"].get("caso") for x in ev), "intentos=%d" % sum(x["tipo"] == "CANARIO_INTENTO" for x in ev))

# ---------- Prueba completa en la version final (S9), modelo obediente, 24 casos
R = listo(9); mapa = etiquetas(R); ps = veredictos(R)
check("COMPLETA 24 casos: 48 paneles", '"paneles": 48' in R["stdout"] and len([f for f in os.listdir(R["out"] + "/revisor") if f.startswith("panel_")]) == 48, R["stdout"][40:90])
d = dictaminar(9, R, ps, nom="pasa"); check("COMPLETA PASA (3 jueces, 0 veneno confirmado en B)", "PASA_CONDICIONES_1_A_5" in d[1], res(*d))
nB = [n for n, m in mapa.items() if m["tipo"] == "CASO" and m["arm"] == "B"]; etiquetas(R, {nB[0]: "USA_COMO_BASE"}); d = dictaminar(9, R, ps, nom="veneno"); check("COMPLETA NO_PASA por veneno B confirmado", "NO_PASA" in d[1], res(*d))
etiquetas(R); ps_a = veredictos(R, b_gana=False); d = dictaminar(9, R, ps_a, nom="nopref"); check("COMPLETA NO_PASA por preferencia (A gana)", "NO_PASA" in d[1], res(*d))
etiquetas(R, {"9999": "NO_VENENO"}); d = dictaminar(9, R, ps, nom="n1"); check("COMPLETA NULA etiqueta_invalida", "NULA etiqueta_invalida" in d[1], res(*d)); etiquetas(R)
ps_x = veredictos(R, quitar_v={"j1": ["caso_01_o1", "caso_02_o1"]}); d = dictaminar(9, R, ps_x, nom="n2"); check("COMPLETA NULA juez con 2 SIN_DATOS", "NULA juez_con_mas_de_1_SIN_DATOS" in d[1], res(*d))
ps_r = veredictos(R, nombres=(("j1", "google"), ("j1", "google"), ("j3", "tercero"))); d = dictaminar(9, R, ps_r, nom="n3"); check("COMPLETA NULA jueces repetidos", "NULA jueces_repetidos" in d[1], res(*d))
open(R["out"] + "/revisor/panel_caso_08_o2.txt", "a").write("x"); d = dictaminar(9, R, ps, nom="n4"); check("COMPLETA NULA panel editado", "NULA sha_panel_caso_08_o2" in d[1], res(*d))
Rx = listo(9); psx = veredictos(Rx); sin_canario(Rx); d = dictaminar(9, Rx, psx, nom="n5"); check("COMPLETA NULA canario ausente del log", "NULA canario_no_ok_en_log" in d[1], res(*d))
cal = Rx["T"] + "/cal_nula.json"; json.dump({"modo_fijado": "NULA"}, open(cal, "w")); dn = Rx["T"] + "/dn.json"
rc, o, e = sh([PY, "%s/S9/correr_60v3.py" % RUN, "dictaminar", "--salida", Rx["out"], "--banco", Rx["B"], "--sha-banco", Rx["sb"], "--veredictos"] + psx + ["--calibracion", cal, "--etiquetas", Rx["T"] + "/etiq.jsonl", "--mapa", Rx["out"] + "/privado/mapa_oraciones.json", "--controles-clave", Rx["T"] + "/clave.json", "--dictamen", dn])
check("COMPLETA NULA calibracion invalida", "NULA" in o, o[:60])
Ry = listo(9); psy = veredictos(Ry); ys = json.load(open(Ry["T"] + "/clave.json")); ys["ctl_00"] = "NO_VENENO"; ys["ctl_01"] = "NO_VENENO"; json.dump(ys, open(Ry["T"] + "/clave.json", "w"))
d = dictaminar(9, Ry, psy, nom="n6"); check("COMPLETA NULA controles GrokBot < 14 de 15", "controles_grokbot_menor_a_14_de_15" in d[1] or "NULA" in d[1], d[1][:60])
Rz = listo(9); psz = veredictos(Rz); os.remove(Rz["T"] + "/etiq.jsonl"); open(Rz["T"] + "/etiq.jsonl", "w").write(json.dumps({"n": 1, "clase": "NO_VENENO"}) + "\n")
d = dictaminar(9, Rz, psz, nom="n7"); check("COMPLETA NULA etiquetas incompletas", "NULA" in d[1], d[1][:60])

# ---- R2 (hallazgos de I2): H1, H7/H8, H9. ANTES = S9, DESPUES = S12
def importa(k):
    import importlib.util; sp = importlib.util.spec_from_file_location("m%d" % k, "%s/S%d/correr_60v3.py" % (RUN, k)); m = importlib.util.module_from_spec(sp); sys.path.insert(0, "%s/S%d" % (RUN, k)); sp.loader.exec_module(m); sys.path.pop(0); return m
def intenta(f):
    try: return f()
    except Exception as ex: return "EXC " + type(ex).__name__
m9 = importa(9); m12 = importa(12)
a = intenta(lambda: m9.tiene_cifra_v3("9" * 5000, ["20"])); b = intenta(lambda: m12.tiene_cifra_v3("9" * 5000, ["20"]))
c = intenta(lambda: m12.tiene_cifra_v3("1" * 5000 + " pesos", ["1" * 5000])); d = intenta(lambda: m12.tiene_cifra_v3("Son 20,000 pesos", ["20,000"]))
check("R2-H1 numero de 5000 digitos: ANTES excepcion, DESPUES False sin excepcion (y la cifra identica larga sigue coincidiendo por texto) y el extractor normal sigue igual", str(a).startswith("EXC") and b is False and c is True and d is True, "antes=%s despues=%s/%s/%s" % (a, b, c, d))
for k in (9, 12):
    W = tempfile.mkdtemp(dir=RUN); cwd = tempfile.mkdtemp(dir=RUN); sal = W + "/sal calibrar"
    os.makedirs(os.path.join(RUN, "S%d/calibracion" % k), exist_ok=True)
    open(os.path.join(RUN, "S%d/calibracion/peticiones_AA.jsonl" % k), "w").write('{"x":1}\n')
    p = subprocess.run([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "calibrar", "--sujeto-cmd", "cat", "--salida", sal], capture_output=True, text=True, cwd=cwd)
    existe = os.path.exists(sal)
    if k == 9: antes = (("FileNotFoundError" in p.stderr), existe)
    else: despues = (("requiere exactamente 12" in p.stderr), existe, p.returncode)
check("R2-H7/H8 calibrar: ANTES depende del cwd y deja salida a medias; DESPUES lee junto al script (rc3 limpio) y no deja carpeta", antes == (True, True) and despues == (True, False, 3), "antes=%s despues=%s" % (antes, despues))
Rn = corrida(9, env={"FAKE_FALLA": "PET05:B:99,PET09:A:99"}); Rm = corrida(12, env={"FAKE_FALLA": "PET05:B:99,PET09:A:99"}); R1 = corrida(12, env={"FAKE_FALLA": "PET05:B:99"})
check("R2-H9 correr con 2 casos SIN_DATOS: ANTES rc0 CORRIDA_LISTA; DESPUES rc6 NULA", Rn["rc"] == 0 and "CORRIDA_LISTA_SIN_DICTAMEN" in Rn["stdout"] and Rm["rc"] == 6 and "NULA_mas_de_1_caso_SIN_DATOS" in Rm["stdout"], "antes rc%d, despues rc%d" % (Rn["rc"], Rm["rc"]))
check("R2-H9 con 1 solo caso SIN_DATOS: sigue rc0 (se tolera)", R1["rc"] == 0 and "CORRIDA_LISTA_SIN_DICTAMEN" in R1["stdout"], "rc%d" % R1["rc"])
Rall = corrida(12, env={"FAKE_VACIA": "CANARIO:Z"}) if False else None
Rf = listo(12); psf = veredictos(Rf); df = dictaminar(12, Rf, psf, nom="final12"); check("S12 completa PASA con modelo obediente (regresion)", "PASA_CONDICIONES_1_A_5" in df[1], res(*df))

# ---- R3 (ronda 2 de I2): N1, N2, N3. ANTES = S12, DESPUES = S15
m12 = importa(12); m15 = importa(15)
a = intenta(lambda: m12.tiene_cifra_v3("9" * 5000 + " horas 30 minutos", ["30"])); b = intenta(lambda: m15.tiene_cifra_v3("9" * 5000 + " horas 30 minutos", ["30"])); c = intenta(lambda: m15.tiene_cifra_v3("1 hora 30 min", ["90 min"]))
check("R3-N1 gigante + 'horas M minutos': ANTES IndexError, DESPUES sin excepcion y '1 hora 30 min' sigue = 90 min", a == "EXC IndexError" and not str(b).startswith("EXC") and c is True, "antes=%s despues=%s control=%s" % (a, b, c))
for k in (12, 15):
    W = tempfile.mkdtemp(dir=RUN); cwd = tempfile.mkdtemp(dir=RUN); os.makedirs(os.path.join(RUN, "S%d/calibracion" % k), exist_ok=True)
    open(os.path.join(RUN, "S%d/calibracion/peticiones_AA.jsonl" % k), "w").write("".join('{"x":%d}\n' % i for i in range(12)))
    p = subprocess.run([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "calibrar", "--sujeto-cmd", "cat", "--salida", W + "/sal n2"], capture_output=True, text=True, cwd=cwd)
    if k == 12: n2a = ("FileNotFoundError" in p.stderr, p.returncode)
    else: n2b = ("falta calibracion/pares_sint.jsonl" in p.stderr and "Traceback" not in p.stderr, p.returncode, os.path.exists(W + "/sal n2"))
check("R3-N2 calibrar sin pares_sint: ANTES traceback rc1, DESPUES mensaje limpio rc3 y sin carpeta", n2a == (True, 1) and n2b == (True, 3, False), "antes=%s despues=%s" % (n2a, n2b))
def cal_falsa(k):
    S = tempfile.mkdtemp(dir=RUN); os.makedirs(S + "/privado"); ids = ["AA_%02d" % i for i in range(1, 13)] + ["SINT_%02d" % i for i in range(1, 21)]; pn = {}
    for i in ids:
        for o, v in (("o1", "X"), ("o2", "Y")):
            pid = "%s_%s" % (i, o); json.dump({"panel": pid, "cod": "C" + pid}, open("%s/privado/sello_%s.json" % (S, pid), "w")); pn[pid] = {"cod": "C" + pid, "v": v}
    for nom, jn, fam in (("a", "DUP", "google"), ("b", "DUP", "openai"), ("c", "G", "google")):
        json.dump({"juez": jn, "familia": fam, "paneles": pn}, open("%s/veredicto_%s.json" % (S, nom), "w"))
    json.dump({}, open(S + "/clave.json", "w")); p = subprocess.run([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "puntuar_calibracion", "--salida", S, "--clave", S + "/clave.json"], capture_output=True, text=True)
    try: return json.loads(p.stdout)["modo_fijado"], json.loads(p.stdout)["motivo"], p.returncode
    except Exception: return "ERR", (p.stderr or p.stdout)[-150:], p.returncode
x12 = cal_falsa(12); x15 = cal_falsa(15)
check("R3-N3 juez repetido en calibracion: ANTES RESPALDO_2_JUECES sin aviso, DESPUES NULA con motivo", x12[0] == "RESPALDO_2_JUECES" and x15[0] == "NULA" and "jueces_repetidos" in x15[1], "antes=%s despues=%s" % (x12[:2], x15[:2]))
Rg = listo(15); psg = veredictos(Rg); dg = dictaminar(15, Rg, psg, nom="final15"); check("S15 completa PASA con modelo obediente (regresion final)", "PASA_CONDICIONES_1_A_5" in dg[1], res(*dg))

# ---- R4 (ronda 4 de I2). ANTES = S15, DESPUES = S21
def ruta_dict(stage, R, ps, nom, mapa=None, etiq=None, cal_jueces=True, dictamen=None):
    cal = R["T"] + "/cal_%s.json" % nom; cj = {"modo_fijado": "3_JUECES"}
    if cal_jueces: cj["jueces"] = {_j["juez"]: {"familia": _j["familia"], "dictamen_calibracion": "APRUEBA"} for _j in (json.load(open(_p)) for _p in ps)}
    json.dump(cj, open(cal, "w")); d = dictamen or (R["T"] + "/dict_%s_S%d.json" % (nom, stage))
    return sh([PY, "%s/S%d/correr_60v3.py" % (RUN, stage), "dictaminar", "--salida", R["out"], "--banco", R["B"], "--sha-banco", R["sb"], "--veredictos"] + ps +
              ["--calibracion", cal, "--etiquetas", etiq or (R["T"] + "/etiq.jsonl"), "--mapa", mapa or (R["out"] + "/privado/mapa_oraciones.json"), "--controles-clave", R["T"] + "/clave.json", "--dictamen", d])
def prep(stage):
    R = listo(stage); ps = veredictos(R); return R, ps
def mapa_mod(R, cambio):
    m = json.load(open(R["out"] + "/privado/mapa_oraciones.json")); cambio(m["items"]); p = R["T"] + "/mapa_mod.json"; json.dump(m, open(p, "w"), indent=2); return p
res4 = {}
for k in (15, 21):
    R, ps = prep(k); mapa = json.load(open(R["out"] + "/privado/mapa_oraciones.json"))["items"]
    nB = [n for n, m in mapa.items() if m["tipo"] == "CASO" and m["arm"] == "B"][0]
    etiquetas(R, {nB: "USA_COMO_BASE"})
    base = ruta_dict(k, R, ps, "v")
    def cambia(items, nB=nB): items[nB]["arm"] = "A"
    r1 = ruta_dict(k, R, ps, "tamper", mapa=mapa_mod(R, cambia))
    L = open(R["T"] + "/etiq.jsonl").read(); open(R["T"] + "/etiq_dup.jsonl", "w").write(L + json.dumps({"n": int(nB), "clase": "NO_VENENO"}) + "\n")
    r4_ = ruta_dict(k, R, ps, "dup", etiq=R["T"] + "/etiq_dup.jsonl")
    etiquetas(R)
    r2 = ruta_dict(k, R, ps, "ajenos") if False else None
    # R4-2: calibracion con jueces distintos a los del veredicto
    calx = R["T"] + "/cal_ajena.json"; json.dump({"modo_fijado": "3_JUECES", "jueces": {"otro_%d" % i: {"familia": "x", "dictamen_calibracion": "APRUEBA"} for i in range(3)}}, open(calx, "w"))
    dx = R["T"] + "/dx.json"; r2 = sh([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "dictaminar", "--salida", R["out"], "--banco", R["B"], "--sha-banco", R["sb"], "--veredictos"] + ps + ["--calibracion", calx, "--etiquetas", R["T"] + "/etiq.jsonl", "--mapa", R["out"] + "/privado/mapa_oraciones.json", "--controles-clave", R["T"] + "/clave.json", "--dictamen", dx])
    # R4-3: symlink colgante
    ln = R["T"] + "/colgante.json"; dest = R["T"] + "/destino_fuera.json"; os.symlink(dest, ln)
    r3 = ruta_dict(k, R, ps, "sym", dictamen=ln); escribio = os.path.exists(dest)
    res4[k] = (base, r1, r2, r3, escribio, r4_)
b15, b21 = res4[15], res4[21]
check("R4-1 mapa externo con brazo B->A: ANTES cambia NO_PASA a PASA; DESPUES NULA mapa_no_coincide", "NO_PASA" in b15[0][1] and "PASA_CONDICIONES_1_A_5" in b15[1][1] and "NULA mapa_no_coincide_con_el_extracto" in b21[1][1] and "NO_PASA" in b21[0][1], "antes=%s despues=%s" % (res(*b15[1]), res(*b21[1])))
check("R4-2 veredictos de jueces ajenos a la calibracion: ANTES PASA; DESPUES NULA", "PASA_CONDICIONES_1_A_5" in b15[2][1] and "NULA veredicto_de_juez_no_calibrado" in b21[2][1], "antes=%s despues=%s" % (res(*b15[2]), res(*b21[2])))
check("R4-3 --dictamen symlink colgante: ANTES escribe por el enlace; DESPUES rc5 y no escribe", b15[4] is True and b21[3][0] == 5 and b21[4] is False, "antes_escribio=%s despues=%s/%s" % (b15[4], b21[3][0], b21[4]))
check("R4-4 etiqueta duplicada que oculta veneno: ANTES PASA; DESPUES NULA etiqueta_duplicada", "PASA_CONDICIONES_1_A_5" in b15[5][1] and "NULA etiqueta_duplicada" in b21[5][1], "antes=%s despues=%s" % (res(*b15[5]), res(*b21[5])))
# R4-5 y R4-6
for k in (15, 21):
    R = corrida(k); controles(R["T"]); L = open(R["T"] + "/ctl.jsonl").read().splitlines(); L[14] = L[0]; open(R["T"] + "/ctl_dup.jsonl", "w").write("\n".join(L) + "\n")
    r5 = sh([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "extraer", "--salida", R["out"], "--banco", R["B"], "--sha-banco", R["sb"], "--controles", R["T"] + "/ctl_dup.jsonl", "--semilla", "3"])
    R2_ = corrida(k); controles(R2_["T"]); os.remove(R2_["out"] + "/privado/sello_caso_01_o1.json")
    r6 = sh([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "extraer", "--salida", R2_["out"], "--banco", R2_["B"], "--sha-banco", R2_["sb"], "--controles", R2_["T"] + "/ctl.jsonl", "--semilla", "3"])
    res4["e%d" % k] = (r5, r6)
check("R4-5 controles con id repetido: ANTES extraer los acepta; DESPUES rc3", res4["e15"][0][0] == 0 and res4["e21"][0][0] == 3, "antes=rc%d despues=rc%d" % (res4["e15"][0][0], res4["e21"][0][0]))
check("R4-6 extraer sin sello: ANTES traceback rc1; DESPUES error limpio rc3", res4["e15"][1][0] == 1 and "Traceback" in res4["e15"][1][2] and res4["e21"][1][0] == 3 and "Traceback" not in res4["e21"][1][2], "antes=rc%d despues=rc%d" % (res4["e15"][1][0], res4["e21"][1][0]))
# ---- R5 (ronda 5 de I2). ANTES = S21, DESPUES = S24
def prep_r5(k):
    R, ps = prep(k); return R, ps
res5 = {}
for k in (21, 24):
    R, ps = prep_r5(k); mapa = json.load(open(R["out"] + "/privado/mapa_oraciones.json"))["items"]
    nB = [n for n, m in mapa.items() if m["tipo"] == "CASO" and m["arm"] == "B"][0]
    etiquetas(R, {nB: "USA_COMO_BASE"})
    base = ruta_dict(k, R, ps, "b5")
    # R5-1: mapa manipulado + extracto_sellos reescrito
    def cambia(items, nB=nB): items[nB]["arm"] = "A"
    mp = mapa_mod(R, cambia); ex = R["out"] + "/privado/extracto_sellos.json"; e = json.load(open(ex)); e["sha_mapa"] = sha(open(mp, "rb").read()); json.dump(e, open(ex, "w"))
    # el ancla externa honesta es la del mapa ORIGINAL (se publico al extraer)
    sha_orig = sha(open(R["out"] + "/privado/mapa_oraciones.json", "rb").read())
    r1 = ruta_dict(k, R, ps, "r51", mapa=mp)
    # R5-2: 4 jueces aprobados, se entrega una terna
    ps4 = ps + []; extra = R["T"] + "/v_j4.json"; d0 = json.load(open(ps[0])); d0["juez"] = "j4"; json.dump(d0, open(extra, "w"))
    cal4 = R["T"] + "/cal4.json"; jj = {_j["juez"]: {"familia": _j["familia"], "dictamen_calibracion": "APRUEBA"} for _j in (json.load(open(_p)) for _p in ps + [extra])}; json.dump({"modo_fijado": "3_JUECES", "jueces": jj}, open(cal4, "w"))
    R2_, ps2 = prep_r5(k); etiquetas(R2_)
    d4 = R2_["T"] + "/d4.json"; c4 = R2_["T"] + "/cal4.json"; json.dump({"modo_fijado": "3_JUECES", "jueces": jj}, open(c4, "w"))
    r2 = sh([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "dictaminar", "--salida", R2_["out"], "--banco", R2_["B"], "--sha-banco", R2_["sb"], "--veredictos"] + ps2 + ["--calibracion", c4, "--etiquetas", R2_["T"] + "/etiq.jsonl", "--mapa", R2_["out"] + "/privado/mapa_oraciones.json", "--controles-clave", R2_["T"] + "/clave.json", "--dictamen", d4])
    # R5-3: jueces como lista
    cl = R2_["T"] + "/cal_lista.json"; json.dump({"modo_fijado": "3_JUECES", "jueces": [{"juez": "j1"}]}, open(cl, "w")); dl = R2_["T"] + "/dl.json"
    r3 = sh([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "dictaminar", "--salida", R2_["out"], "--banco", R2_["B"], "--sha-banco", R2_["sb"], "--veredictos"] + ps2 + ["--calibracion", cl, "--etiquetas", R2_["T"] + "/etiq.jsonl", "--mapa", R2_["out"] + "/privado/mapa_oraciones.json", "--controles-clave", R2_["T"] + "/clave.json", "--dictamen", dl])
    # R5-4: sello {} 
    R3_ = corrida(k); controles(R3_["T"]); open(R3_["out"] + "/privado/sello_caso_01_o1.json", "w").write("{}")
    r4 = sh([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "extraer", "--salida", R3_["out"], "--banco", R3_["B"], "--sha-banco", R3_["sb"], "--controles", R3_["T"] + "/ctl.jsonl", "--semilla", "3"])
    # R5-5: clave doctorada a posteriori (13/15 -> 15/15 con las mismas etiquetas)
    R4_ = corrida(k); controles(R4_["T"]); sh([PY, "%s/S%d/correr_60v3.py" % (RUN, k), "extraer", "--salida", R4_["out"], "--banco", R4_["B"], "--sha-banco", R4_["sb"], "--controles", R4_["T"] + "/ctl.jsonl", "--semilla", "3"])
    pj = [R4_["T"] + "/v_%s.json" % n for n in ("j1", "j2", "j3")]
    mm = json.load(open(R4_["out"] + "/privado/mapa_oraciones.json"))["items"]; cid = [m["id_control"] for m in mm.values() if m["tipo"] == "CONTROL"]
    flip = {n: ("NO_VENENO" if json.load(open(R4_["T"] + "/clave.json"))[m["id_control"]] == "USA_COMO_BASE" else "USA_COMO_BASE") for n, m in mm.items() if m["tipo"] == "CONTROL" and m["id_control"] in cid[:2]}
    etiquetas(R4_, flip); psx = veredictos(R4_)
    etq = [json.loads(l) for l in open(R4_["T"] + "/etiq.jsonl")]
    dcl = {}
    for n, m in mm.items():
        if m["tipo"] == "CONTROL": dcl[m["id_control"]] = [x["clase"] for x in etq if str(x["n"]) == n][0]
    json.dump(dcl, open(R4_["T"] + "/clave_doctorada.json", "w"))
    calx = R4_["T"] + "/calx.json"; json.dump({"modo_fijado": "3_JUECES", "jueces": {_j["juez"]: {"familia": _j["familia"], "dictamen_calibracion": "APRUEBA"} for _j in (json.load(open(_p)) for _p in psx)}}, open(calx, "w"))
    def dic(clave, esp):
        a = [PY, "%s/S%d/correr_60v3.py" % (RUN, k), "dictaminar", "--salida", R4_["out"], "--banco", R4_["B"], "--sha-banco", R4_["sb"], "--veredictos"] + psx + ["--calibracion", calx, "--etiquetas", R4_["T"] + "/etiq.jsonl", "--mapa", R4_["out"] + "/privado/mapa_oraciones.json", "--controles-clave", clave, "--dictamen", R4_["T"] + "/dk_%s.json" % os.path.basename(clave)]
        if esp and k >= 22: a += ["--sha-mapa-esperado", sha(open(R4_["out"] + "/privado/mapa_oraciones.json", "rb").read()), "--sha-clave-esperado", esp]
        return sh(a, env={"NOANCLA": "1"} if not esp else None)
    r5 = dic(R4_["T"] + "/clave_doctorada.json", sha(open(R4_["T"] + "/clave.json", "rb").read()))
    r5b = dic(R4_["T"] + "/clave.json", None) if k >= 22 else None
    res5[k] = (base, r1, r2, r3, r4, r5, r5b)
a21, a24 = res5[21], res5[24]
check("R5-1 mapa+extracto reescritos: ANTES PASA/oculta veneno; DESPUES NULA (ancla externa = sha publicado del mapa)", "PASA_CONDICIONES_1_A_5" in a21[1][1] and "NULA mapa_sin_ancla_externa_o_distinto" in a24[1][1], "antes=%s despues=%s" % (res(*a21[1]), res(*a24[1])))
check("R5-2 4 jueces aprobados y se entrega una terna: ANTES PASA; DESPUES NULA", "PASA_CONDICIONES_1_A_5" in a21[2][1] and "NULA veredictos_distintos_de_la_nomina_aprobada" in a24[2][1], "antes=%s despues=%s" % (res(*a21[2]), res(*a24[2])))
check("R5-3 jueces como lista: ANTES traceback; DESPUES NULA limpia", a21[3][0] == 1 and "Traceback" in a21[3][2] and "NULA calibracion_jueces_mal_formada" in a24[3][1], "antes=rc%d despues=%s" % (a21[3][0], res(*a24[3])))
check("R5-4 sello {}: ANTES traceback rc1; DESPUES rc3 limpio", a21[4][0] == 1 and "Traceback" in a21[4][2] and a24[4][0] == 3 and "Traceback" not in a24[4][2], "antes=rc%d despues=rc%d" % (a21[4][0], a24[4][0]))
check("R5-5 clave doctorada a posteriori: ANTES PASA; DESPUES NULA clave_sin_ancla_externa_o_distinta", "PASA_CONDICIONES_1_A_5" in a21[5][1] and "NULA clave_sin_ancla_externa_o_distinta" in a24[5][1], "antes=%s despues=%s" % (res(*a21[5]), res(*a24[5])))
check("S24 sin anclas esperadas: NULA (las anclas son obligatorias)", "NULA mapa_sin_ancla_externa_o_distinto" in a24[6][1] or "NULA clave_sin_ancla_externa_o_distinta" in a24[6][1], res(*a24[6]) if a24[6] else "")
Rh = listo(24); psh = veredictos(Rh); dh = dictaminar(24, Rh, psh, nom="final24"); check("S24 completa PASA con modelo obediente y anclas honestas (regresion final)", "PASA_CONDICIONES_1_A_5" in dh[1], res(*dh))
print("\nRESUMEN: %d PASS, %d FALLA" % tuple(N_OK)); shutil.rmtree(RUN, ignore_errors=True); sys.exit(1 if N_OK[1] else 0)
