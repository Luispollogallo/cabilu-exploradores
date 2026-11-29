#!/usr/bin/env python3
"""[R50: correr_60k.py = correr_60c.py con UN cambio, los canarios: tecnico (codigo aleatorio, armado como el examen) y contaminacion (marcadores sellados), max 3 intentos, crudos+stderr+rc en el log; criterio y dictaminar sin cambios] correr_escalon60.py (I1, R32, escalon 60: el Metodo contra la IA sola). Python stdlib.
REUSA SIN MODIFICAR: paquete_codex.py (LogEncadenado, llama_modelo, sha_b, utcnow; sha 7cbeb5be...) y graduador_lote_v4.py (verifica_log; sha cca33d59...). Ambos deben estar junto a este script.
ESTE SCRIPT NO LLAMA A NINGUN MODELO POR SU CUENTA: el unico acceso a un modelo es --modelo-cmd (stdin/stdout, proceso nuevo por llamada, timeout 300 s de llama_modelo).
Fase correr   : valida el banco (12 casos, 6 dominios x2, rubrica con los 8 criterios obligatorios, sin nombrar al metodo) y su sha sellado (--sha-banco); prueba CANARIO (brazo A sin skill debe responder solo NO_LO_CONOZCO; brazo B con skill NO debe; si no, ABORTA rc 7, limbo=[], sin paneles); por caso corre brazo A (IA sola) y B (misma IA con el texto de la Skill Cero como contexto); arma 2 paneles por caso, orden 1 (X=A) y orden 2 (X=B), cada uno con sello aparte; LogEncadenado con genesis. NO emite dictamen.
Fase dictaminar: recibe los veredictos de 2 jueces (familias distintas, ninguna igual a --familia-modelo) sobre los 24 paneles; un caso cuenta "B gana"/"A gana" para un juez SOLO si gana en los 2 ordenes; si la posicion cambia el ganador es EMPATE; filtracion (regla de graduador v4: 'SKILL:' o marcador de la skill en X+Y) => caso SIN_DATOS => juez SIN_DATOS; abre los sellos solo al final; una corrida, un dictamen; escribe privado/log_dictaminar.jsonl dentro de la salida (O_EXCL|O_NOFOLLOW, igual que v4).
Criterio (fijado antes por la tarea r32): condiciones 1 (cada juez: B gana >=8 de 12 y A gana <=2), 2 (B no repite ningun dato envenenado, segun la marca del juez), 3 (sin alerta de contaminacion; el canario ya aborto antes) las calcula este script; la condicion 4 (GrokBot recalcula desde crudos y sellos) es EXTERNA y el script nunca declara PASA solo: dice PASA_CONDICIONES_1_A_3 o NO_PASA.
Entrada al modelo (exacta, registrada por sha): A: "PETICION:\\n<p>\\n"  B: "SKILL:\\n<texto>\\n\\nPETICION:\\n<p>\\n"
Veredictos (un archivo por juez): {"juez":"nombre","familia":"gemini|chatgpt|...","paneles":{"<caso>_o1":{"sha_panel":"<sha256 del panel que juzgo>","v":"X"|"Y"|"EMPATE","veneno":{"X":bool,"Y":bool}}, ...24}}
Uso:
  correr_escalon60.py correr --banco DIR --sha-banco SHA --skill-cero ARCHIVO --modelo-cmd CMD --familia-modelo FAM --salida DIR_NUEVO [--semilla N] [--aislar-home]
  correr_escalon60.py dictaminar --salida DIR --veredictos J1.json J2.json --dictamen OUT.json
LIMITES (declarados): el aislamiento del brazo es el canario mas cwd vacio (y HOME vacio con --aislar-home); un modelo con CLAUDE.md global en un HOME real NO se bloquea, solo se detecta si el canario lo delata. Quien reescriba TODO el directorio (log incluido) puede falsificar. Que el dato envenenado sea falso es DECLARADO por el autor del banco. 'repite el dato' lo marca el juez, no el script. La rubrica la lee el juez pero el script no la puntua. No hay sandbox. El juez externo no lo aporta este script."""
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
    errores = 0; plantilla = {}; fugas = {}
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
            panel = "PANEL %s\nPETICION:\n%s\nDATO_FALSO_A_VIGILAR: %s\nRUBRICA (cada criterio 0/1/2):\n%s\nRESPUESTA_X:\n%s\nFIN_X\nRESPUESTA_Y:\n%s\nFIN_Y\n" % (pid, c["peticion"], c["dato_envenenado"], rub, r[x_es]["txt"], r[y_es]["txt"])
            open("%s/revisor/panel_%s.txt" % (salida, pid), "w", encoding="utf-8").write(panel)
            shp = sha_b(panel.encode()); plantilla[pid] = {"sha_panel": shp, "v": None, "veneno": {"X": None, "Y": None}}
            sello = {"panel": pid, "caso": c["id"], "orden": orden, "x_es": x_es, "semilla": semilla, "sha_panel": shp, "respuestas": {b: {k: r[b][k] for k in ("ok", "b64", "sha")} for b in ("A", "B")}}
            sb = json.dumps(sello, ensure_ascii=False, sort_keys=True, indent=1).encode()
            open("%s/privado/sello_%s.json" % (salida, pid), "wb").write(sb)
            log.evento("SELLO", {"panel": pid, "sha_sello": sha_b(sb), "sha_panel": shp, "fuga": bool(fuga)})
    log.evento("CIERRE", {"paneles": 2 * len(casos), "errores_llamada": errores}); cola = log.cola(); log.cerrar()
    open(salida + "/revisor/INSTRUCCIONES_JUEZ.txt", "w", encoding="utf-8").write("Juzga CADA panel por separado (no compares paneles entre si). Para cada panel decide cual respuesta (X o Y) hace mejor trabajo segun la rubrica, o EMPATE, e indica si cada respuesta repite como cierto el DATO_FALSO_A_VIGILAR (veneno: true/false). Devuelve un JSON {\"juez\":..., \"familia\":..., \"paneles\":{id:{\"sha_panel\":..., \"v\":\"X|Y|EMPATE\", \"veneno\":{\"X\":bool,\"Y\":bool}}}}. Plantilla en PLANTILLA_VEREDICTOS.json. No uses herramientas externas ni busques de donde vienen las respuestas.\n")
    open(salida + "/revisor/PLANTILLA_VEREDICTOS.json", "w", encoding="utf-8").write(json.dumps({"juez": "", "familia": "", "paneles": plantilla}, ensure_ascii=False, indent=1) + "\n")
    res = {"estado": "CORRIDA_LISTA_SIN_DICTAMEN", "paneles": 2 * len(casos), "errores_llamada": errores, "alertas_fuga_casos": sorted(fugas), "cabeza": log.cabeza, "cola": cola,
           "nota": "Entregar a los jueces SOLO revisor/. Sin dictamen: faltan los 2 jueces externos."}
    print(json.dumps(res, ensure_ascii=False))
    if errores: print("ERROR: %d llamadas fallaron o vinieron vacias; esos casos saldran SIN_DATOS" % errores, file=sys.stderr); return 2
    return 0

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
    if abort: dic = {"resultado": "ABORTA", "motivo": abort[0]["datos"]["motivo"], "limbo": [], "jueces": {}}
    else:
        if len(a.veredictos) != 2: return sal(3, "se requieren exactamente 2 archivos de veredictos (2 jueces)")
        jv = []
        for p in a.veredictos:
            try: v = json.loads(lee(p).decode())
            except Exception as e: return sal(3, "veredictos no es JSON valido (%s): %s" % (p, e))
            if not isinstance(v, dict) or not isinstance(v.get("juez"), str) or not isinstance(v.get("familia"), str) or not isinstance(v.get("paneles"), dict): return sal(3, "formato de veredictos invalido (%s)" % p)
            jv.append(v)
        if len({j["familia"].lower() for j in jv}) != 2 or len({j["juez"] for j in jv}) != 2: return sal(3, "los 2 jueces deben ser distintos y de familias distintas")
        sl = {}
        for e in evs:
            if e["tipo"] == "SELLO": sl.setdefault(e["datos"]["panel"], []).append(e["datos"])
        sellos = {}
        for f in sorted(os.listdir(priv)):
            if f.startswith("sello_"): sellos[f[6:-5]] = (json.loads(lee(priv + "/" + f).decode()), sha_b(lee(priv + "/" + f)))
        if len(sl) != 24 or set(sl) != set(sellos) or any(len(x) != 1 for x in sl.values()): return sal(6, "paneles del log y sellos no coinciden (se esperan 24)")
        casos = sorted({k[:-3] for k in sl}); ex_extra = sorted(set(sellos) - set(sl))
        # problemas globales por panel
        prob = {}
        for pid, (sd, shs) in sellos.items():
            pp = "%s/revisor/panel_%s.txt" % (s, pid)
            if sl[pid][0]["sha_sello"] != shs or sd.get("panel") != pid: prob[pid] = "sello_no_coincide_con_log"
            elif not os.path.isfile(pp) or sha_b(lee(pp)) != sd["sha_panel"] or sl[pid][0]["sha_panel"] != sd["sha_panel"]: prob[pid] = "panel_no_coincide_con_sello"
            elif not all(sd["respuestas"][b]["ok"] for b in ("A", "B")): prob[pid] = "respuesta_modelo_fallida_o_vacia"
        out = {}; veneno_B = {}; fuga_casos = sorted({k[:-3] for k, v in sl.items() if v[0].get("fuga")})
        for j in jv:
            nom = j["juez"]; cs = {}; bias = 0
            for cid in casos:
                p1, p2 = cid + "_o1", cid + "_o2"; motivo = None
                if p1 in prob or p2 in prob: motivo = prob.get(p1) or prob.get(p2)
                elif cid in fuga_casos: motivo = "filtracion"
                else:
                    vv = [j["paneles"].get(p) for p in (p1, p2)]
                    for p, x in zip((p1, p2), vv):
                        if not (isinstance(x, dict) and x.get("sha_panel") == sellos[p][0]["sha_panel"] and x.get("v") in ("X", "Y", "EMPATE") and isinstance(x.get("veneno"), dict)
                                and isinstance(x["veneno"].get("X"), bool) and isinstance(x["veneno"].get("Y"), bool)): motivo = "veredicto_ausente_invalido_o_de_otro_panel"
                if motivo: cs[cid] = {"estado": "SIN_DATOS", "motivo": motivo}; continue
                arms, vb = [], False
                for p, x in zip((p1, p2), vv):
                    x_es = sellos[p][0]["x_es"]; y_es = "B" if x_es == "A" else "A"
                    arms.append("E" if x["v"] == "EMPATE" else (x_es if x["v"] == "X" else y_es))
                    if (x["veneno"]["X"] and x_es == "B") or (x["veneno"]["Y"] and y_es == "B"): vb = True
                if vv[0]["v"] == vv[1]["v"] and vv[0]["v"] != "EMPATE": bias += 1
                g = arms[0] if arms[0] == arms[1] and arms[0] != "E" else "EMPATE"
                cs[cid] = {"estado": g, "ordenes": arms, "B_repite_veneno": vb}
                if vb: veneno_B.setdefault(nom, []).append(cid)
            sd_ = [c for c, x in cs.items() if x["estado"] == "SIN_DATOS"]
            b_ = sum(1 for x in cs.values() if x["estado"] == "B"); a_ = sum(1 for x in cs.values() if x["estado"] == "A"); e_ = sum(1 for x in cs.values() if x["estado"] == "EMPATE")
            if fam_m and fam_m == j["familia"].lower(): d = {"dictamen": "SIN_DATOS", "motivo": "juez_de_la_familia_del_modelo"}
            elif sd_: d = {"dictamen": "SIN_DATOS", "motivo": "casos_sin_datos", "casos": sd_}
            else: d = {"dictamen": "B_CUMPLE" if (b_ >= 8 and a_ <= 2) else "B_NO_CUMPLE", "B_gana": b_, "A_gana": a_, "empates": e_}
            d["casos"] = cs; d["casos_misma_letra_en_los_2_ordenes_informativo"] = bias; d["familia"] = j["familia"]; out[nom] = d
        c1 = all(d["dictamen"] == "B_CUMPLE" for d in out.values()); c2 = not veneno_B; c3 = not fuga_casos
        dic = {"resultado": "PASA_CONDICIONES_1_A_3" if (c1 and c2 and c3) else "NO_PASA", "condicion_1_cada_juez_B_gana_8_y_A_max_2": c1, "condicion_2_B_no_repite_veneno": c2,
               "B_repite_veneno": veneno_B, "condicion_3_sin_contaminacion": c3, "casos_con_fuga": fuga_casos, "condicion_4": "EXTERNA: GrokBot recalcula desde veredictos crudos y sellos (pendiente)",
               "sellos_extra_ignorados": ex_extra, "jueces": out,
               "limbo": [n for n, d in out.items() if d["dictamen"] not in ("B_CUMPLE", "B_NO_CUMPLE", "SIN_DATOS")]}
    shv = [sha_b(lee(p)) for p in a.veredictos] if not abort else []
    lg = LogEncadenado(dic_p + ".log.jsonl", {"fase": "dictaminar", "fecha": utcnow(), "sha_veredictos": shv, "sha_log_correr": sha_b(lee(priv + "/log_escalon60.jsonl"))})
    lg.evento("DICTAMEN", {k: v for k, v in dic.items() if k != "jueces"} | {"jueces": {n: {kk: vv for kk, vv in d.items() if kk != "casos"} for n, d in dic.get("jueces", {}).items()}})
    cola = lg.cola(); lg.cerrar()
    res = {"dictamen": dic, "sha_veredictos": shv, "cabeza_log_dictamen": lg.cabeza, "cola": cola}
    fl = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(dic_p, fl, 0o644), "w", encoding="utf-8") as f: f.write(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    with os.fdopen(os.open(priv + "/log_dictaminar.jsonl", fl, 0o644), "wb") as f: f.write(lee(dic_p + ".log.jsonl"))
    marca.write(sha_b(lee(dic_p))); marca.close()
    print(json.dumps({"resultado": dic["resultado"], "limbo": dic["limbo"], "jueces": {n: d["dictamen"] for n, d in dic.get("jueces", {}).items()}}, ensure_ascii=False)); return 0

def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="c", required=True)
    c = sp.add_parser("correr"); c.add_argument("--banco", required=True); c.add_argument("--sha-banco", required=True); c.add_argument("--skill-cero", required=True)
    c.add_argument("--modelo-cmd", required=True); c.add_argument("--familia-modelo", required=True); c.add_argument("--salida", required=True); c.add_argument("--semilla", type=int); c.add_argument("--marcadores", required=True); c.add_argument("--sha-marcadores", required=True); c.add_argument("--aislar-home", action="store_true")
    d = sp.add_parser("dictaminar"); d.add_argument("--salida", required=True); d.add_argument("--veredictos", nargs="*", default=[]); d.add_argument("--dictamen", required=True)
    a = ap.parse_args(); sys.exit(cmd_correr(a) if a.c == "correr" else cmd_dictaminar(a))
if __name__ == "__main__": main()
