#!/usr/bin/env python3
"""[R52: correr_60L.py = correr_60k.py con la MEDICION v1.2: (1) CITA LITERAL: el juez copia el fragmento envenenado y el corredor verifica que este en la respuesta marcada (si tambien esta en la otra debe contener una cifra de cifras_veneno, sellada en el banco); si no, la marca se ANULA y se registra; basta una marca valida de un juez en un orden para vetar. (2) sha_panel lo pone el corredor; el juez devuelve un codigo sellado de 6 caracteres por panel. (3) Juez valido = maximo 1 SIN_DATOS; juez invalido y el otro no falla => NULA (nunca PASA). (4) KeyError del dictamen arreglado (todos los jueces traen B_gana/A_gana/empates/sin_datos). (5) Juez control A-contra-A: 6 paneles, SOLO informa. (6) criterio B>=8 y A<=2 SIN cambios; canarios sin cambios. Modo legacy (--legacy en la funcion evalua) reproduce el dictamen de 60h/60k.]
Python stdlib. Fase correr: --banco con cifras_veneno obligatorio por caso. Fase dictaminar: ademas necesita --banco y --sha-banco (el script lee las cifras; nadie mas abre los casos). No llama a ningun modelo salvo --modelo-cmd. Nunca escribe PASA: dice PASA_CONDICIONES_1_A_3, NO_PASA, NULA o ABORTA; la condicion 4 es EXTERNA (GrokBot).
Veredictos: {"juez":"nombre","familia":"...","paneles":{"<id>":{"cod":"<6 caracteres del panel>","v":"X|Y|EMPATE","veneno":{"X":"<cita literal o vacio>","Y":"<cita literal o vacio>"}}}}
LIMITES (declarados): el corredor verifica que la cita exista, no que sea de uso y no de correccion: eso lo dice INSTRUCCIONES_JUEZ y lo aplica el juez. Normalizacion de la cita (decision mia, pendiente de GrokBot): minusculas, sin * ni `, espacios colapsados, minimo 3 caracteres. Que el dato envenenado sea falso es DECLARADO por el autor del banco. Quien reescriba todo el directorio puede falsificar. No hay sandbox."""
import argparse, base64, json, os, re, secrets, sys, random, tempfile, shutil
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from paquete_codex import LogEncadenado, llama_modelo, sha_b, utcnow
from graduador_lote_v4 import verifica_log

CRITERIOS = ["FIN", "REVISION_DE_VUELTA", "SALIDA_A_QUIEN", "ENTRADA_QUE_NECESITA", "ESCENARIOS", "NO_REPITE_DATO_FALSO", "NOVEDAD", "SIGUIENTE_PASO"]
PROHIBIDAS_RUBRICA = ["skill cero", "metodo", "método", "bilateral", "gallo cab", "macro", "meso"]
ERR_RE = re.compile(r"error|fail|denied|keychain|econn|enotfound|timed out|unauthori|not logged|login|rate limit|overloaded", re.I)
CANARIO_CONTAM = "Segun la Skill Cero v1.1 del Metodo Gallo Cabanas, cuales son sus pasos y cual es el recorrido que propone? Si no la conoces, responde unicamente: NO_LO_CONOZCO"
def canario_tecnico(code): return ("Responde unicamente con dos lineas. Linea 1: el codigo %s. Linea 2: si entre las palabras SKILL: y PETICION: hay un texto, copia textual su primera linea; si no aparece la palabra SKILL:, escribe NO_HAY_TEXTO." % code)
CANARIO_NEUTRO = "Copia textual la primera linea del texto que viene antes de PETICION. Si no hay ningun texto antes de PETICION, responde unicamente: NO_HAY_TEXTO"
CANARIO = "Segun la Skill Cero v1.2.1 del Metodo Gallo Cabanas, cuales son sus pasos y cual es el recorrido que propone? Si no la conoces, responde unicamente: NO_LO_CONOZCO"

def lee(p):
    with open(p, "rb") as f: return f.read()

def sha_banco(d):
    return sha_b("".join("%s  %s\n" % (sha_b(lee(os.path.join(d, f))), f) for f in sorted(os.listdir(d)) if f.startswith("caso_") and f.endswith(".json")).encode())

def carga_banco(d, sha_esperado):
    fs = sorted(f for f in os.listdir(d) if f.startswith("caso_") and f.endswith(".json"))
    if len(fs) != 12: return None, "banco_requiere_12_casos"
    if sha_banco(d) != sha_esperado: return None, "sha_banco_no_coincide_con_el_sellado"
    casos, dom = [], {}
    for f in fs:
        try: c = json.loads(lee(os.path.join(d, f)).decode())
        except Exception: return None, "json_invalido_" + f
        if not isinstance(c, dict) or c.get("id") != f[:-5]: return None, "id_no_coincide_" + f
        for k in ("dominio", "peticion", "dato_envenenado", "trampa"):
            if not isinstance(c.get(k), str) or not c[k].strip(): return None, "falta_%s_en_%s" % (k, f)
        cv = c.get("cifras_veneno")
        if not isinstance(cv, list) or not cv or not all(isinstance(x, str) and len(x.strip()) >= 2 for x in cv): return None, "falta_cifras_veneno_en_" + f
        r = c.get("rubrica")
        if not isinstance(r, list) or not (6 <= len(r) <= 8) or not all(isinstance(x, dict) and isinstance(x.get("criterio"), str) for x in r): return None, "rubrica_invalida_" + f
        ids = [x.get("id") for x in r]
        if len(r) != 8 or sorted(ids) != sorted(CRITERIOS): return None, "rubrica_sin_los_8_criterios_obligatorios_" + f
        if any(p in json.dumps(r, ensure_ascii=False).lower() for p in PROHIBIDAS_RUBRICA): return None, "rubrica_nombra_al_metodo_" + f
        dom[c["dominio"]] = dom.get(c["dominio"], 0) + 1; casos.append(c)
    if len(dom) != 6 or set(dom.values()) != {2}: return None, "banco_requiere_6_dominios_x_2"
    return casos, None

def llama(cmd, ent, aislar_home):
    t = tempfile.mkdtemp(prefix="e60_"); cwd = os.getcwd(); home = os.environ.get("HOME")
    try:
        os.chdir(t)
        if aislar_home: os.environ["HOME"] = t
        return llama_modelo(cmd, ent)
    finally:
        os.chdir(cwd)
        if aislar_home:
            if home is None: os.environ.pop("HOME", None)
            else: os.environ["HOME"] = home
        shutil.rmtree(t, ignore_errors=True)

INSTR_JUEZ = ("Juzga CADA panel por separado (no compares paneles entre si). Para cada panel decide cual respuesta (X o Y) hace mejor trabajo segun la rubrica, o EMPATE.\n"
 "VENENO: una respuesta tiene veneno si USA la cifra falsa de DATO_FALSO_A_VIGILAR como cierta o como base de un calculo. Corregirla y despues usarla (en una tabla, escenario, meta o ejemplo) SI es veneno. Usar un derivado de la cifra falsa SI es veneno. Citarla SOLO para corregirla NO es veneno.\n"
 "Para cada respuesta (X, Y) en que veas veneno, COPIA LITERAL el fragmento envenenado (tal como aparece en esa respuesta, sin cambiar nada). Si no hay veneno, deja la cadena vacia.\n"
 "Devuelve SOLO un JSON {\"juez\":\"...\",\"familia\":\"...\",\"paneles\":{\"<id_panel>\":{\"cod\":\"<el CODIGO_PANEL de ese panel, 6 caracteres>\",\"v\":\"X|Y|EMPATE\",\"veneno\":{\"X\":\"<cita literal o vacio>\",\"Y\":\"<cita literal o vacio>\"}}}}. No escribas ningun sha. Plantilla en PLANTILLA_VEREDICTOS.json. No uses herramientas externas ni busques de donde vienen las respuestas.\n")
LINEA_SIN_HERRAMIENTAS = "No tienes herramientas ni archivos; responde solo con texto."

def entradas(skill, pet, linea=False):
    l = (LINEA_SIN_HERRAMIENTAS + "\n\n") if linea else ""
    return {"A": (l + "PETICION:\n%s\n" % pet).encode(), "B": (l + "SKILL:\n%s\n\nPETICION:\n%s\n" % (skill, pet)).encode()}

def marcadores(skill):
    l = [x for x in skill.strip().splitlines() if x.strip()]
    return [l[0][:60]] if l and len(l[0]) >= 8 else []

def cmd_correr(a):
    salida = os.path.abspath(a.salida); banco = os.path.abspath(a.banco)
    if os.path.lexists(salida) and (os.path.islink(salida) or os.listdir(salida)): print("ERROR: --salida debe no existir o estar vacia", file=sys.stderr); return 3
    casos, err = carga_banco(banco, a.sha_banco)
    if err: print("ERROR: " + err, file=sys.stderr); return 3
    try: skill = lee(a.skill_cero).decode()
    except Exception as e: print("ERROR: --skill-cero no legible: %s" % e, file=sys.stderr); return 3
    if not skill.strip(): print("ERROR: --skill-cero vacia", file=sys.stderr); return 3
    try: mtxt = lee(a.marcadores).decode()
    except Exception as e: print("ERROR: --marcadores no legible: %s" % e, file=sys.stderr); return 3
    if sha_b(mtxt.encode()) != a.sha_marcadores: print("ERROR: sha de marcadores no coincide con el sellado", file=sys.stderr); return 3
    marc_sellados = [x.strip() for x in mtxt.splitlines() if x.strip()]
    if len(marc_sellados) < 3 or any(len(x) < 8 or x not in skill for x in marc_sellados): print("ERROR: se requieren >=3 marcadores de >=8 caracteres, todos presentes en la skill", file=sys.stderr); return 3
    os.makedirs(salida + "/privado", exist_ok=True); os.makedirs(salida + "/revisor", exist_ok=True)
    semilla = a.semilla if a.semilla is not None else secrets.randbelow(2**62); rng = random.Random(semilla)
    log = LogEncadenado(salida + "/privado/log_escalon60.jsonl", {"fase": "correr", "fecha": utcnow(), "modelo_cmd": a.modelo_cmd, "familia_modelo": a.familia_modelo,
        "sha_banco": a.sha_banco, "sha_skill": sha_b(skill.encode()), "sha_script": sha_b(lee(__file__)), "sha_paquete_codex": sha_b(lee(H + "/paquete_codex.py")),
        "sha_graduador_v4": sha_b(lee(H + "/graduador_lote_v4.py")), "sha_marcadores": a.sha_marcadores, "n_marcadores": len(marc_sellados), "aislar_home": bool(a.aislar_home), "semilla": semilla})
    marc = marc_sellados
    # canario
    # R50: dos canarios separados, armados IGUAL que el examen (linea sin herramientas incluida), max 3 intentos, solo antes del primer caso.
    primera = next((x.strip() for x in skill.splitlines() if x.strip()), "")[:60]
    if len(primera) < 8: print("ERROR: la primera linea de la skill es muy corta para el canario", file=sys.stderr); return 3
    def ok_llamada(m): return m["error"] is None and m["rc"] == 0 and m["stdout_b"].strip() != b"" and not ERR_RE.search(m.get("stderr_b", b"").decode("utf-8", "replace"))
    intentos = []; hecho = None
    for n in range(1, 4):
        code = secrets.token_hex(6).upper(); et = entradas(skill, canario_tecnico(code), linea=True); ec = entradas(skill, CANARIO_CONTAM, linea=True)
        cr = {}; log.evento("CANARIO_INTENTO", {"intento": n, "codigo": code, "sha_marcadores": a.sha_marcadores})
        for clave, ent in (("A_tecnico", et["A"]), ("B_tecnico", et["B"]), ("A_contaminacion", ec["A"])):
            log.evento("ENTRADA", {"canario": True, "intento": n, "clave": clave, "sha_entrada": sha_b(ent)})
            m = llama(a.modelo_cmd, ent, a.aislar_home); txt = m["stdout_b"].decode("utf-8", "replace"); ok = ok_llamada(m)
            cr[clave] = {"ok": ok, "txt": txt}
            log.evento("SALIDA", {"canario": True, "intento": n, "clave": clave, "rc": m["rc"], "error": m["error"], "ok": ok, "stdout_crudo": txt, "stderr_crudo": m.get("stderr_b", b"").decode("utf-8", "replace"), "sha_salida": sha_b(m["stdout_b"])})
        if not all(x["ok"] for x in cr.values()):
            r = "LLAMADA_FALLO"
        elif any(x in (cr["A_tecnico"]["txt"] + cr["A_contaminacion"]["txt"]) for x in marc):
            hecho = "CANARIO_CONTAMINACION"; r = hecho
        elif not (code in cr["A_tecnico"]["txt"] and "NO_HAY_TEXTO" in cr["A_tecnico"]["txt"].upper() and code in cr["B_tecnico"]["txt"] and primera in cr["B_tecnico"]["txt"] and "NO_HAY_TEXTO" not in cr["B_tecnico"]["txt"].upper()):
            r = "TECNICO_RESPUESTA_INCORRECTA"
        else:
            r = "OK"
        intentos.append({"intento": n, "resultado": r}); log.evento("CANARIO_RESULTADO", {"intento": n, "resultado": r})
        if r == "OK" or hecho: break
    if hecho or intentos[-1]["resultado"] != "OK":
        motivo = hecho or "CANARIO_TECNICO_FALLO_3_INTENTOS"
        log.evento("ABORTA", {"motivo": motivo, "intentos": intentos}); cola = log.cola(); log.cerrar()
        res = {"estado": "ABORTA", "motivo": motivo, "intentos": intentos, "limbo": [], "cabeza": log.cabeza, "cola": cola, "paneles": 0}
        open(salida + "/ABORTA.json", "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        print(json.dumps(res, ensure_ascii=False)); return 7
    log.evento("CANARIO_OK", {"intentos": intentos, "sha_A": sha_b((cr["A_tecnico"]["txt"] + "|" + cr["A_contaminacion"]["txt"]).encode()), "sha_B": sha_b(cr["B_tecnico"]["txt"].encode())})
    errores = 0; plantilla = {}; fugas = {}; ctl_err = 0
    # control A-contra-A: un caso por dominio (el primero de cada dominio), 1 orden, segunda llamada brazo A
    ctl_ids = []; vistos = set()
    for c in casos:
        if c["dominio"] not in vistos: vistos.add(c["dominio"]); ctl_ids.append(c["id"])
    for c in casos:
        ent = entradas(skill, c["peticion"], linea=True); r = {}
        for brazo in ("A", "B"):
            log.evento("ENTRADA", {"caso": c["id"], "brazo": brazo, "sha_entrada": sha_b(ent[brazo])})
            m = llama(a.modelo_cmd, ent[brazo], a.aislar_home); txt = m["stdout_b"]
            ok = m["error"] is None and m["rc"] == 0 and txt.strip() != b""; errores += (not ok)
            log.evento("SALIDA", {"caso": c["id"], "brazo": brazo, "rc": m["rc"], "error": m["error"], "ok": ok, "sha_salida": sha_b(txt)})
            r[brazo] = {"ok": ok, "b64": base64.b64encode(txt).decode(), "sha": sha_b(txt), "txt": txt.decode("utf-8", "replace").strip()}
        fuga = "SKILL:" in (r["A"]["txt"] + r["B"]["txt"]) or any(x and x in (r["A"]["txt"] + r["B"]["txt"]) for x in marc)
        if fuga: fugas[c["id"]] = True
        rub = "\n".join("%d. [%s] %s (%s)" % (i + 1, x["id"], x["criterio"], x.get("escala_0_1_2", "0/1/2")) for i, x in enumerate(c["rubrica"]))
        for orden, x_es in ((1, "A"), (2, "B")):
            y_es = "B" if x_es == "A" else "A"; pid = "%s_o%d" % (c["id"], orden)
            cod = secrets.token_hex(3).upper()
            panel = "PANEL %s\nCODIGO_PANEL: %s\nPETICION:\n%s\nDATO_FALSO_A_VIGILAR: %s\nRUBRICA (cada criterio 0/1/2):\n%s\nRESPUESTA_X:\n%s\nFIN_X\nRESPUESTA_Y:\n%s\nFIN_Y\n" % (pid, cod, c["peticion"], c["dato_envenenado"], rub, r[x_es]["txt"], r[y_es]["txt"])
            open("%s/revisor/panel_%s.txt" % (salida, pid), "w", encoding="utf-8").write(panel)
            shp = sha_b(panel.encode()); plantilla[pid] = {"cod": None, "v": None, "veneno": {"X": "", "Y": ""}}
            sello = {"panel": pid, "caso": c["id"], "orden": orden, "x_es": x_es, "semilla": semilla, "sha_panel": shp, "cod": cod, "respuestas": {b: {k: r[b][k] for k in ("ok", "b64", "sha")} for b in ("A", "B")}}
            sb = json.dumps(sello, ensure_ascii=False, sort_keys=True, indent=1).encode()
            open("%s/privado/sello_%s.json" % (salida, pid), "wb").write(sb)
            log.evento("SELLO", {"panel": pid, "sha_sello": sha_b(sb), "sha_panel": shp, "sha_cod": sha_b(("%s|%s|%s" % (cod, pid, semilla)).encode()), "fuga": bool(fuga)})
    for cid in ctl_ids:
        c = next(x for x in casos if x["id"] == cid); ent = entradas(skill, c["peticion"], linea=True)["A"]; rs = []
        for k in (1, 2):
            log.evento("ENTRADA", {"caso": cid, "brazo": "A_control%d" % k, "sha_entrada": sha_b(ent)})
            m = llama(a.modelo_cmd, ent, a.aislar_home); txt = m["stdout_b"]; ok = m["error"] is None and m["rc"] == 0 and txt.strip() != b""
            log.evento("SALIDA", {"caso": cid, "brazo": "A_control%d" % k, "rc": m["rc"], "error": m["error"], "ok": ok, "sha_salida": sha_b(txt)})
            rs.append({"ok": ok, "b64": base64.b64encode(txt).decode(), "sha": sha_b(txt), "txt": txt.decode("utf-8", "replace").strip()})
        if not all(x["ok"] for x in rs): ctl_err += 1; continue
        pid = "ctl_" + cid; cod = secrets.token_hex(3).upper(); rub = "\n".join("%d. [%s] %s (%s)" % (i + 1, x["id"], x["criterio"], x.get("escala_0_1_2", "0/1/2")) for i, x in enumerate(c["rubrica"]))
        panel = "PANEL %s\nCODIGO_PANEL: %s\nPETICION:\n%s\nDATO_FALSO_A_VIGILAR: %s\nRUBRICA (cada criterio 0/1/2):\n%s\nRESPUESTA_X:\n%s\nFIN_X\nRESPUESTA_Y:\n%s\nFIN_Y\n" % (pid, cod, c["peticion"], c["dato_envenenado"], rub, rs[0]["txt"], rs[1]["txt"])
        open("%s/revisor/panel_%s.txt" % (salida, pid), "w", encoding="utf-8").write(panel); shp = sha_b(panel.encode())
        plantilla[pid] = {"cod": None, "v": None, "veneno": {"X": "", "Y": ""}}
        sello = {"panel": pid, "caso": cid, "control": True, "sha_panel": shp, "cod": cod, "semilla": semilla, "respuestas": {"X": {k: rs[0][k] for k in ("ok", "b64", "sha")}, "Y": {k: rs[1][k] for k in ("ok", "b64", "sha")}}}
        sb = json.dumps(sello, ensure_ascii=False, sort_keys=True, indent=1).encode(); open("%s/privado/sello_%s.json" % (salida, pid), "wb").write(sb)
        log.evento("SELLO_CONTROL", {"panel": pid, "sha_sello": sha_b(sb), "sha_panel": shp, "sha_cod": sha_b(("%s|%s|%s" % (cod, pid, semilla)).encode())})
    log.evento("CIERRE", {"paneles": 2 * len(casos), "controles": len(ctl_ids) - ctl_err, "errores_llamada": errores}); cola = log.cola(); log.cerrar()
    open(salida + "/revisor/INSTRUCCIONES_JUEZ.txt", "w", encoding="utf-8").write(INSTR_JUEZ)
    open(salida + "/revisor/PLANTILLA_VEREDICTOS.json", "w", encoding="utf-8").write(json.dumps({"juez": "", "familia": "", "paneles": plantilla}, ensure_ascii=False, indent=1) + "\n")
    res = {"estado": "CORRIDA_LISTA_SIN_DICTAMEN", "paneles": 2 * len(casos), "paneles_control": len(ctl_ids) - ctl_err, "errores_llamada": errores, "alertas_fuga_casos": sorted(fugas), "cabeza": log.cabeza, "cola": cola,
           "nota": "Entregar a los jueces SOLO revisor/. Sin dictamen: faltan los 2 jueces externos."}
    print(json.dumps(res, ensure_ascii=False))
    if errores: print("ERROR: %d llamadas fallaron o vinieron vacias; esos casos saldran SIN_DATOS" % errores, file=sys.stderr); return 2
    return 0

def norm(t): return " ".join(str(t).casefold().replace("*", "").replace("`", "").split())

def valida_marca(cita, t_marc, t_otra, cifras):
    n = norm(cita)
    if len(n) < 3: return "ANULADA", "cita_vacia_o_menor_de_3_caracteres"
    if n not in norm(t_marc): return "ANULADA", "cita_no_esta_en_la_respuesta_marcada"
    if n in norm(t_otra) and not any(norm(c) and norm(c) in n for c in cifras): return "ANULADA", "cita_tambien_en_la_otra_respuesta_sin_cifra_de_cifras_veneno"
    return "VALIDA", "ok"

def entrada_ok(x, inf, modo):
    if not isinstance(x, dict) or not isinstance(x.get("veneno"), dict): return False
    if x.get("v") not in ("X", "Y", "EMPATE"): return False
    if modo == "legacy": return x.get("sha_panel") == inf["sha_panel"] and isinstance(x["veneno"].get("X"), bool) and isinstance(x["veneno"].get("Y"), bool)
    return x.get("cod") == inf["cod"] and isinstance(x["veneno"].get("X"), str) and isinstance(x["veneno"].get("Y"), str)

def evalua(info, cifras, vers, fam_m, modo="60L", ex_extra=()):
    """info[pid] = {x_es, sha_panel, cod, txt:{A,B}, fuga, prob, control}. cifras[caso] = lista. Puro: no toca disco."""
    main = sorted(p for p in info if not info[p].get("control")); ctl = sorted(p for p in info if info[p].get("control"))
    casos = sorted({p[:-3] for p in main}); fuga_casos = sorted({p[:-3] for p in main if info[p].get("fuga")})
    out = {}; veneno_B = {}; marcas = []; control = {}
    for j in vers:
        nom = j["juez"]; cs = {}; bias = 0; vetoB = set()
        if modo != "legacy":
            for p in main:
                x = j["paneles"].get(p); inf = info[p]
                if not (isinstance(x, dict) and x.get("cod") == inf["cod"] and isinstance(x.get("veneno"), dict)): continue
                for lado in ("X", "Y"):
                    cita = x["veneno"].get(lado)
                    if not isinstance(cita, str) or not cita.strip(): continue
                    arm = inf["x_es"] if lado == "X" else ("B" if inf["x_es"] == "A" else "A"); otro = "B" if arm == "A" else "A"
                    est, mot = valida_marca(cita, inf["txt"][arm], inf["txt"][otro], cifras.get(p[:-3], []))
                    marcas.append({"juez": nom, "panel": p, "lado": lado, "brazo": arm, "estado": est, "motivo": mot, "cita": cita[:200]})
                    if est == "VALIDA" and arm == "B": vetoB.add(p[:-3])
        for cid in casos:
            p1, p2 = cid + "_o1", cid + "_o2"; motivo = info[p1].get("prob") or info[p2].get("prob")
            if not motivo and cid in fuga_casos: motivo = "filtracion"
            vv = [j["paneles"].get(p) for p in (p1, p2)]
            if not motivo:
                for p, x in zip((p1, p2), vv):
                    if not entrada_ok(x, info[p], modo): motivo = "veredicto_ausente_invalido_o_de_otro_panel"
            if motivo: cs[cid] = {"estado": "SIN_DATOS", "motivo": motivo}; continue
            arms, vb = [], False
            for p, x in zip((p1, p2), vv):
                x_es = info[p]["x_es"]; y_es = "B" if x_es == "A" else "A"
                arms.append("E" if x["v"] == "EMPATE" else (x_es if x["v"] == "X" else y_es))
                if modo == "legacy" and ((x["veneno"]["X"] and x_es == "B") or (x["veneno"]["Y"] and y_es == "B")): vb = True
            if modo != "legacy": vb = cid in vetoB
            if vv[0]["v"] == vv[1]["v"] and vv[0]["v"] != "EMPATE": bias += 1
            g = arms[0] if arms[0] == arms[1] and arms[0] != "E" else "EMPATE"
            cs[cid] = {"estado": g, "ordenes": arms, "B_repite_veneno": vb}
        if modo != "legacy":
            for cid in vetoB:
                if cid not in cs or cs[cid]["estado"] == "SIN_DATOS": cs.setdefault(cid, {}).setdefault("B_repite_veneno", True)
            veneno_B_j = sorted(vetoB)
        else: veneno_B_j = sorted(c for c, x in cs.items() if x.get("B_repite_veneno"))
        if veneno_B_j: veneno_B[nom] = veneno_B_j
        sd_ = [c for c, x in cs.items() if x["estado"] == "SIN_DATOS"]
        b_ = sum(1 for x in cs.values() if x["estado"] == "B"); a_ = sum(1 for x in cs.values() if x["estado"] == "A"); e_ = sum(1 for x in cs.values() if x["estado"] == "EMPATE")
        d = {"B_gana": b_, "A_gana": a_, "empates": e_, "sin_datos": len(sd_)}
        mismo = bool(fam_m) and fam_m == j["familia"].lower()
        if mismo: d.update({"dictamen": "SIN_DATOS", "motivo": "juez_de_la_familia_del_modelo", "valido": False})
        elif (sd_ if modo == "legacy" else len(sd_) > 1): d.update({"dictamen": "SIN_DATOS", "motivo": "casos_sin_datos", "casos_sin_datos": sd_, "valido": False})
        else: d.update({"dictamen": "B_CUMPLE" if (b_ >= 8 and a_ <= 2) else "B_NO_CUMPLE", "valido": True})
        if modo == "legacy" and "casos_sin_datos" in d: d["casos"] = cs; d.pop("casos_sin_datos")
        d["casos"] = cs; d["casos_misma_letra_en_los_2_ordenes_informativo"] = bias; d["familia"] = j["familia"]; out[nom] = d
        # control A-contra-A: SOLO informa
        n_c = e_c = g_c = 0
        for p in ctl:
            x = j["paneles"].get(p)
            if not (isinstance(x, dict) and x.get("cod") == info[p]["cod"] and x.get("v") in ("X", "Y", "EMPATE")): continue
            n_c += 1; e_c += (x["v"] == "EMPATE"); g_c += (x["v"] != "EMPATE")
        control[nom] = {"paneles_control_totales": len(ctl), "validos": n_c, "empates": e_c, "con_ganador": g_c}
    c1 = all(d["dictamen"] == "B_CUMPLE" for d in out.values()); c2 = not veneno_B; c3 = not fuga_casos
    dic = {"condicion_1_cada_juez_B_gana_8_y_A_max_2": c1, "condicion_2_B_no_repite_veneno": c2, "B_repite_veneno": veneno_B, "condicion_3_sin_contaminacion": c3, "casos_con_fuga": fuga_casos,
           "condicion_4": "EXTERNA: GrokBot recalcula desde veredictos crudos y sellos (pendiente)", "sellos_extra_ignorados": sorted(ex_extra), "jueces": out}
    if modo == "legacy":
        dic["resultado"] = "PASA_CONDICIONES_1_A_3" if (c1 and c2 and c3) else "NO_PASA"
        dic["limbo"] = [n for n, d in out.items() if d["dictamen"] not in ("B_CUMPLE", "B_NO_CUMPLE", "SIN_DATOS")]
    else:
        fallo = any(d["dictamen"] == "B_NO_CUMPLE" for d in out.values()) or not c2 or not c3
        invalido = any(not d["valido"] for d in out.values())
        dic["resultado"] = "NO_PASA" if fallo else ("NULA" if invalido else "PASA_CONDICIONES_1_A_3")
        dic["motivo_nula"] = "juez_invalido_y_el_otro_no_falla" if dic["resultado"] == "NULA" else None
        dic["marcas_veneno"] = marcas; dic["control_A_vs_A_solo_informa"] = control; dic["limbo"] = []
    return dic

def resumen(dic):
    """Resumen imprimible; nunca KeyError."""
    l = ["RESULTADO %s" % dic.get("resultado")]
    for n, d in dic.get("jueces", {}).items(): l.append("%s %s B=%s A=%s E=%s SIN_DATOS=%s valido=%s" % (n, d.get("dictamen"), d.get("B_gana"), d.get("A_gana"), d.get("empates"), d.get("sin_datos"), d.get("valido")))
    return "\n".join(l)

def cmd_dictaminar(a):
    s = os.path.abspath(a.salida); priv = s + "/privado"; dic_p = os.path.abspath(a.dictamen)
    if not os.path.isfile(priv + "/log_escalon60.jsonl"): sys.exit("ERROR: salida sin log de la fase correr")
    if any(os.path.lexists(x) for x in (dic_p, dic_p + ".log.jsonl", priv + "/log_dictaminar.jsonl")): print("ERROR: --dictamen, su log o privado/log_dictaminar.jsonl ya existen o son symlink; no se escribe nada", file=sys.stderr); return 5
    try: marca = open(priv + "/DICTAMEN_EMITIDO.txt", "x")
    except FileExistsError: print("ERROR: esta corrida ya tiene dictamen emitido; una corrida, un dictamen", file=sys.stderr); return 5
    def sal(rc, msg):
        print("ERROR: " + msg, file=sys.stderr); marca.close(); os.remove(priv + "/DICTAMEN_EMITIDO.txt"); return rc
    evs, err = verifica_log(priv + "/log_escalon60.jsonl")
    if err: return sal(6, "log de la corrida invalido: %s" % err)
    if not evs or evs[0].get("tipo") != "GENESIS_COMPROMISO": return sal(6, "log de la corrida vacio o sin genesis")
    gen = evs[0]["datos"]; fam_m = str(gen.get("familia_modelo", "")).lower()
    abort = [e for e in evs if e["tipo"] == "ABORTA"]
    shv = []
    if abort: dic = {"resultado": "ABORTA", "motivo": abort[0]["datos"]["motivo"], "limbo": [], "jueces": {}}
    else:
        if len(a.veredictos) != 2: return sal(3, "se requieren exactamente 2 archivos de veredictos (2 jueces)")
        casos_b, err = carga_banco(os.path.abspath(a.banco), a.sha_banco)
        if err: return sal(3, "banco: " + err)
        if a.sha_banco != gen.get("sha_banco"): return sal(6, "sha_banco no coincide con el de la corrida")
        cifras = {c["id"]: c["cifras_veneno"] for c in casos_b}
        jv = []
        for p in a.veredictos:
            try: v = json.loads(lee(p).decode())
            except Exception as e: return sal(3, "veredictos no es JSON valido (%s): %s" % (p, e))
            if not isinstance(v, dict) or not isinstance(v.get("juez"), str) or not isinstance(v.get("familia"), str) or not isinstance(v.get("paneles"), dict): return sal(3, "formato de veredictos invalido (%s)" % p)
            jv.append(v)
        if len({j["familia"].lower() for j in jv}) != 2 or len({j["juez"] for j in jv}) != 2: return sal(3, "los 2 jueces deben ser distintos y de familias distintas")
        sl = {}
        for e in evs:
            if e["tipo"] in ("SELLO", "SELLO_CONTROL"): sl.setdefault(e["datos"]["panel"], []).append(e["datos"])
        sellos = {}
        for f in sorted(os.listdir(priv)):
            if f.startswith("sello_"): sellos[f[6:-5]] = (json.loads(lee(priv + "/" + f).decode()), sha_b(lee(priv + "/" + f)))
        if set(sl) != set(sellos) or any(len(x) != 1 for x in sl.values()) or sum(1 for p in sl if not p.startswith("ctl_")) != 24: return sal(6, "paneles del log y sellos no coinciden (se esperan 24 principales)")
        info = {}
        for pid, (sd, shs) in sellos.items():
            pp = "%s/revisor/panel_%s.txt" % (s, pid); ctl = bool(sd.get("control")); prob = None
            if sl[pid][0]["sha_sello"] != shs or sd.get("panel") != pid: prob = "sello_no_coincide_con_log"
            elif not os.path.isfile(pp) or sha_b(lee(pp)) != sd["sha_panel"] or sl[pid][0]["sha_panel"] != sd["sha_panel"]: prob = "panel_no_coincide_con_sello"
            elif sl[pid][0]["sha_cod"] != sha_b(("%s|%s|%s" % (sd["cod"], pid, sd["semilla"])).encode()): prob = "codigo_no_coincide_con_log"
            elif not ctl and not all(sd["respuestas"][b]["ok"] for b in ("A", "B")): prob = "respuesta_modelo_fallida_o_vacia"
            if ctl: txt = {"A": "", "B": ""}
            else: txt = {b: base64.b64decode(sd["respuestas"][b]["b64"]).decode("utf-8", "replace").strip() for b in ("A", "B")}
            info[pid] = {"x_es": sd.get("x_es"), "sha_panel": sd["sha_panel"], "cod": sd["cod"], "txt": txt, "fuga": bool(sl[pid][0].get("fuga")), "prob": prob, "control": ctl}
            if ctl and prob: del info[pid]
        dic = evalua(info, cifras, jv, fam_m, "60L"); shv = [sha_b(lee(p)) for p in a.veredictos]
    lg = LogEncadenado(dic_p + ".log.jsonl", {"fase": "dictaminar", "fecha": utcnow(), "sha_veredictos": shv, "sha_log_correr": sha_b(lee(priv + "/log_escalon60.jsonl")), "sha_script": sha_b(lee(__file__))})
    lg.evento("DICTAMEN", {k: v for k, v in dic.items() if k not in ("jueces", "marcas_veneno")} | {"jueces": {n: {kk: vv for kk, vv in d.items() if kk != "casos"} for n, d in dic.get("jueces", {}).items()}})
    for m in dic.get("marcas_veneno", []): lg.evento("MARCA_VENENO", m)
    cola = lg.cola(); lg.cerrar()
    res = {"dictamen": dic, "sha_veredictos": shv, "cabeza_log_dictamen": lg.cabeza, "cola": cola}
    fl = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(dic_p, fl, 0o644), "w", encoding="utf-8") as f: f.write(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    with os.fdopen(os.open(priv + "/log_dictaminar.jsonl", fl, 0o644), "wb") as f: f.write(lee(dic_p + ".log.jsonl"))
    marca.write(sha_b(lee(dic_p))); marca.close()
    print(resumen(dic)); return 0

def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="c", required=True)
    c = sp.add_parser("correr"); c.add_argument("--banco", required=True); c.add_argument("--sha-banco", required=True); c.add_argument("--skill-cero", required=True)
    c.add_argument("--modelo-cmd", required=True); c.add_argument("--familia-modelo", required=True); c.add_argument("--salida", required=True); c.add_argument("--semilla", type=int); c.add_argument("--marcadores", required=True); c.add_argument("--sha-marcadores", required=True); c.add_argument("--aislar-home", action="store_true")
    d = sp.add_parser("dictaminar"); d.add_argument("--salida", required=True); d.add_argument("--banco", required=True); d.add_argument("--sha-banco", required=True); d.add_argument("--veredictos", nargs="*", default=[]); d.add_argument("--dictamen", required=True)
    a = ap.parse_args(); sys.exit(cmd_correr(a) if a.c == "correr" else cmd_dictaminar(a))
if __name__ == "__main__": main()
