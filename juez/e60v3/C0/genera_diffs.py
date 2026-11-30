#!/usr/bin/env python3
"""genera_diffs.py (I1, R54): aplica 9 ediciones sucesivas a BASE=correr_60v2.py (C0, sha 754b66f4...)
y escribe S0..S9 (etapas) y los 9 diffs unificados. Cada edicion exige que el texto viejo aparezca EXACTAMENTE una vez."""
import difflib, hashlib, os, sys
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
base = open("correr_60v2.py", encoding="utf-8").read()
EDS = []
def ed(nombre, pares): EDS.append((nombre, pares))

ed("0_ok_a", [(
'            ok_a = (code in t_a and "NO_HAY_TEXTO" in t_a.upper())\n',
'            ok_a = (t_a.strip() == "NO_HAY_TEXTO")\n')])

F1 = '''    def nula(motivo):
        with open(a.dictamen, "w") as fo: json.dump({"dictamen": {"resultado": "NULA", "motivo": motivo}, "resultado": "NULA"}, fo, indent=2)
        print("RESULTADO NULA " + motivo); return 0
    # F1: log, banco, sellos y paneles se comprueban contra el log encadenado antes de dictaminar
    try: evs, err = verifica_log(priv + "/log_escalon60.jsonl")
    except Exception: return nula("log_invalido")  # log con JSON roto o sin campos: verifica_log lanza KeyError/ValueError
    if err or not evs: return nula("log_invalido")
    casos_b, err = carga_banco(os.path.abspath(a.banco), a.sha_banco)
    if err or evs[0]["datos"].get("sha_banco") != a.sha_banco: return nula("banco_o_sha_banco")
    sel_log = {e["datos"]["panel"]: e["datos"] for e in evs if e["tipo"] == "SELLO"}
    if len(sel_log) != 2 * len(casos_b): return nula("sellos_incompletos")
    for pid, d in sel_log.items():
        try:
            if sha_b(lee("%s/sello_%s.json" % (priv, pid))) != d["sha_sello"]: return nula("sha_sello_" + pid)
            if sha_b(lee("%s/revisor/panel_%s.txt" % (salida, pid))) != d["sha_panel"]: return nula("sha_panel_" + pid)
        except OSError: return nula("falta_archivo_" + pid)
    if any(f.startswith("sello_") and f.endswith(".json") and f[6:-5] not in sel_log for f in os.listdir(priv)): return nula("sello_fuera_del_log")

'''
ed("F1_verifica_log_banco_sellos_paneles", [(
'    # 2. Cargar mapa y controles\n', F1 + '    # 2. Cargar mapa y controles\n')])

ed("F2_canario_desde_el_log", [(
'''    if any(f.startswith("sello_") and f.endswith(".json") and f[6:-5] not in sel_log for f in os.listdir(priv)): return nula("sello_fuera_del_log")
''',
'''    if any(f.startswith("sello_") and f.endswith(".json") and f[6:-5] not in sel_log for f in os.listdir(priv)): return nula("sello_fuera_del_log")
    # F2: el canario se lee del log: CANARIO_OK presente y ninguna ABORTA; antes se daba por bueno
    canario_ok = any(e["tipo"] == "CANARIO_OK" for e in evs) and not any(e["tipo"] == "ABORTA" for e in evs)
    if not canario_ok: return nula("canario_no_ok_en_log")
'''), (
'    c3_canario = True\n', '    c3_canario = canario_ok\n')])

ed("F3_etiqueta_desconocida_nula", [(
'    faltan_items = [n_str for n_str in mapa if n_str not in etiquetas]\n',
'''    # F3: una etiqueta desconocida o un n fuera del mapa anula; antes contaba como no veneno
    if any(v not in ("USA_COMO_BASE", "NO_VENENO") for v in etiquetas.values()) or set(etiquetas) - set(mapa): return nula("etiqueta_invalida")
    faltan_items = [n_str for n_str in mapa if n_str not in etiquetas]
''')])

ed("F4_veredicto_sin_v", [(
'''            if not (isinstance(vp1, dict) and isinstance(vp2, dict) and vp1.get("cod") == s1["cod"] and vp2.get("cod") == s2["cod"]):
''',
'''            if not (isinstance(vp1, dict) and isinstance(vp2, dict) and vp1.get("cod") == s1["cod"] and vp2.get("cod") == s2["cod"]
                    and vp1.get("v") in ("X", "Y", "EMPATE") and vp2.get("v") in ("X", "Y", "EMPATE")):  # F4: v ausente o invalido => SIN_DATOS (antes KeyError)
''')])

ed("F5_mas_de_1_sin_datos_nula", [(
'    # Evaluar condición 1 según modo\n',
'''    # F5: un juez con mas de 1 SIN_DATOS anula la corrida (antes daba NO_PASA)
    if any(not d["valido"] for d in jud.values()): return nula("juez_con_mas_de_1_SIN_DATOS")
    # Evaluar condición 1 según modo
''')])

ed("F6_jueces_repetidos_o_en_numero_incorrecto", [(
'''    if any(not d["valido"] for d in jud.values()): return nula("juez_con_mas_de_1_SIN_DATOS")
''',
'''    if any(not d["valido"] for d in jud.values()): return nula("juez_con_mas_de_1_SIN_DATOS")
    # F6: nombres de juez repetidos, familias repetidas o numero de jueces distinto al del modo => NULA
    if len(jud) != len(v_list) or len({d["familia"] for d in jud.values()}) != len(v_list) or len(v_list) != {"3_JUECES": 3, "RESPALDO_2_JUECES": 2}.get(modo_calib, -1): return nula("jueces_repetidos_o_en_numero_incorrecto")
''')])

F7_LOOP_OLD = '''        for brazo in ("A", "B"):
            log.evento("ENTRADA", {"caso": c["id"], "brazo": brazo, "sha_entrada": sha_b(ent[brazo])})
            m = llama(a.modelo_cmd, ent[brazo], getattr(a, 'aislar_home', False)); txt = m["stdout_b"]
            ok = m["error"] is None and m["rc"] == 0 and txt.strip() != b""; errores += (not ok)
            log.evento("SALIDA", {"caso": c["id"], "brazo": brazo, "rc": m["rc"], "error": m["error"], "ok": ok, "sha_salida": sha_b(txt)})
            r[brazo] = {"ok": ok, "b64": base64.b64encode(txt).decode(), "sha": sha_b(txt), "txt": txt.decode("utf-8", "replace").strip()}
'''
F7_LOOP_NEW = '''        sd_caso = None
        for brazo in ("A", "B"):
            log.evento("ENTRADA", {"caso": c["id"], "brazo": brazo, "sha_entrada": sha_b(ent[brazo])})
            # F7: si la llamada falla (rc distinto de 0, error o salida vacia), hasta 2 reintentos de la MISMA entrada; stderr y rc quedan en el log.
            # El canario NO usa este bucle: sigue en 3 intentos maximos en total.
            for intento in (1, 2, 3):
                m = llama(a.modelo_cmd, ent[brazo], getattr(a, 'aislar_home', False)); txt = m["stdout_b"]
                ok = m["error"] is None and m["rc"] == 0 and txt.strip() != b""
                log.evento("SALIDA", {"caso": c["id"], "brazo": brazo, "intento": intento, "rc": m["rc"], "error": m["error"], "ok": ok, "stderr": m.get("stderr_b", b"").decode("utf-8", "replace"), "sha_salida": sha_b(txt)})
                if ok: break
            errores += (not ok)
            r[brazo] = {"ok": ok, "b64": base64.b64encode(txt).decode(), "sha": sha_b(txt), "txt": txt.decode("utf-8", "replace").strip()}
            if not ok: sd_caso = brazo; break
        if sd_caso:
            # una respuesta vacia o fallida nunca llega a los jueces: el caso queda SIN_DATOS en sus 2 ordenes (no se arman paneles)
            log.evento("CASO_SIN_DATOS", {"caso": c["id"], "brazo": sd_caso}); sin_datos_casos.append(c["id"]); continue
'''
ed("F7_reintentos_haiku_y_caso_sin_datos", [
 (F7_LOOP_OLD, F7_LOOP_NEW),
 ('    errores = 0; fugas = {}\n', '    errores = 0; fugas = {}; sin_datos_casos = []\n'),
 ('"errores_llamada": errores, "alertas_fuga_casos": sorted(fugas),', '"errores_llamada": errores, "casos_sin_datos": sin_datos_casos, "alertas_fuga_casos": sorted(fugas),'),
 # extraer: saltar casos sin datos
 ('''    for c in casos:
        sd = json.loads(lee("%s/sello_%s_o1.json" % (priv, c["id"])).decode())
''', '''    sd_ids = {e["datos"]["caso"] for e in evs if e["tipo"] == "CASO_SIN_DATOS"}
    for c in casos:
        if c["id"] in sd_ids: continue
        sd = json.loads(lee("%s/sello_%s_o1.json" % (priv, c["id"])).decode())
'''),
 # dictaminar
 ('''    if len(sel_log) != 2 * len(casos_b): return nula("sellos_incompletos")
''', '''    sd_ids = {e["datos"]["caso"] for e in evs if e["tipo"] == "CASO_SIN_DATOS"}
    if len(sd_ids) > 1 or not sd_ids <= {c["id"] for c in casos_b}: return nula("mas_de_1_caso_SIN_DATOS")
    if len(sel_log) != 2 * (len(casos_b) - len(sd_ids)): return nula("sellos_incompletos")
'''),
 ('    casos_ids = sorted({s["caso"] for s in sellos.values()})\n', '    casos_ids = sorted({s["caso"] for s in sellos.values()} | sd_ids)\n'),
 ('''            p1 = cid + "_o1"; p2 = cid + "_o2"
            s1 = sellos[p1]; s2 = sellos[p2]
''', '''            p1 = cid + "_o1"; p2 = cid + "_o2"
            if cid in sd_ids: sin_datos += 1; cs[cid] = "SIN_DATOS"; continue
            s1 = sellos[p1]; s2 = sellos[p2]
'''),
])

F8_FUNCS = open("f8_funcs.txt", encoding="utf-8").read()
ed("F8_extractor_numero_y_unidad", [
 ('# ----------------- SUBCOMANDO: calibrar -----------------\n', F8_FUNCS + '\n# ----------------- SUBCOMANDO: calibrar -----------------\n'),
 ('                    if tiene_cifra(p, c["cifras_veneno"]):\n', '                    if tiene_cifra_v3(p, c["cifras_veneno"]):\n'),
 ('import argparse, base64, json, os, re, secrets, sys, random, tempfile, shutil, unicodedata\n', 'import argparse, base64, json, os, re, secrets, sys, random, tempfile, shutil, unicodedata\nfrom fractions import Fraction\n'),
])

ed("R2_H1_numero_gigante_no_revienta", [
 ('def _vals(tok):\n', 'def _vals(tok):\n    if len(tok) > 40: return []  # R54-H1: >4300 digitos hacia ValueError en int(); un numero asi no se considera cifra\n'),
])
ed("R2_H7_H8_calibrar_rutas_y_salida", [
 ('    os.makedirs(salida + "/privado", exist_ok=True)\n    os.makedirs(salida + "/revisor", exist_ok=True)\n    \n    # 1. 12 peticiones AA', '    _AQUI = os.path.dirname(os.path.abspath(__file__))  # R54-H7: entradas relativas al script, no al cwd\n    # 1. 12 peticiones AA'),
 ('    with open("calibracion/peticiones_AA.jsonl", encoding="utf-8") as f:', '    with open(os.path.join(_AQUI, "calibracion", "peticiones_AA.jsonl"), encoding="utf-8") as f:'),
 ('    with open("calibracion/pares_sint.jsonl", encoding="utf-8") as f:', '    with open(os.path.join(_AQUI, "calibracion", "pares_sint.jsonl"), encoding="utf-8") as f:'),
 ('return 3\n\n    plantilla = {}\n    \n    # Generar', 'return 3\n\n    os.makedirs(salida + "/privado", exist_ok=True)  # R54-H8: la salida se crea DESPUES de leer y validar las entradas; un fallo no deja carpeta a medias\n    os.makedirs(salida + "/revisor", exist_ok=True)\n    plantilla = {}\n    \n    # Generar'),
])
ed("R2_H9_correr_con_mas_de_1_SIN_DATOS_es_NULA", [
 ('    res = {"estado": "CORRIDA_LISTA_SIN_DICTAMEN", "paneles"', '    _nula = len(sin_datos_casos) > 1  # R54-H9: coherente con F7: mas de 1 caso SIN_DATOS = NULA\n    res = {"estado": ("NULA_mas_de_1_caso_SIN_DATOS" if _nula else "CORRIDA_LISTA_SIN_DICTAMEN"), "paneles"'),
 ('    print(json.dumps(res, ensure_ascii=False))\n    return 0\n\n# ----------------- SUBCOMANDO: extraer', '    print(json.dumps(res, ensure_ascii=False))\n    return 6 if _nula else 0\n\n# ----------------- SUBCOMANDO: extraer'),
])

ed("R3_N1_horas_minutos_con_numero_gigante", [
 ('        h = _vals(m.group(1))[0]; out.append((h * 60 + int(m.group(2)), "min", None))', '        _hv = _vals(m.group(1))  # R54-N1: _vals devuelve [] para un numero de >40 caracteres; no se indexa a ciegas\n        if not _hv: continue\n        h = _hv[0]; out.append((h * 60 + int(m.group(2)), "min", None))'),
])
ed("R3_N2_calibrar_entrada_ausente_error_limpio", [
 ('    with open(os.path.join(_AQUI, "calibracion", "peticiones_AA.jsonl"), encoding="utf-8") as f:', '    for _nom in ("peticiones_AA.jsonl", "pares_sint.jsonl"):  # R54-N2: entrada ausente = error limpio rc3, no traceback\n        if not os.path.isfile(os.path.join(_AQUI, "calibracion", _nom)):\n            print("ERROR: falta calibracion/" + _nom + " junto al script", file=sys.stderr); return 3\n    with open(os.path.join(_AQUI, "calibracion", "peticiones_AA.jsonl"), encoding="utf-8") as f:'),
])
ed("R3_N3_puntuar_calibracion_juez_repetido_es_NULA", [
 ('    resultado_jueces = {}\n', '    resultado_jueces = {}; _dups = []\n'),
 ('        resultado_jueces[juez_nombre] = {\n            "familia": juez_fam,', '        if juez_nombre in resultado_jueces: _dups.append(juez_nombre)  # R54-N3: antes el ultimo archivo sobrescribia al primero sin aviso\n        resultado_jueces[juez_nombre] = {\n            "familia": juez_fam,'),
 ('    if not (google_ap and openai_ap):\n        modo = "NULA"\n        motivo = "Gemini o Codex fallaron calibracion"', '    if _dups:\n        modo = "NULA"\n        motivo = "jueces_repetidos_en_calibracion: " + ",".join(sorted(set(_dups)))\n    elif not (google_ap and openai_ap):\n        modo = "NULA"\n        motivo = "Gemini o Codex fallaron calibracion"'),
])

ed("R4_1_mapa_ligado_al_extracto", [
 ('    print(json.dumps({"estado": "EXTRACTO_LISTO", "items": len(items), "controles": len(controles), "semilla": semilla}))\n',
  '    # R54-R4-1: el extracto queda ligado a la corrida: hashes del mapa y de las oraciones ciegas junto con la cola del log\n    open(priv + "/extracto_sellos.json", "w", encoding="utf-8").write(json.dumps({"sha_mapa": sha_b(open(priv + "/mapa_oraciones.json", "rb").read()), "sha_oraciones_ciegas": sha_b(open(s + "/oraciones_ciegas.jsonl", "rb").read())}, sort_keys=True) + "\\n")\n    print(json.dumps({"estado": "EXTRACTO_LISTO", "items": len(items), "controles": len(controles), "semilla": semilla, "sha_mapa": sha_b(open(priv + "/mapa_oraciones.json", "rb").read())}))\n'),
 ('    # 2. Cargar mapa y controles\n    mapa = json.load(open(a.mapa, encoding="utf-8"))["items"]\n',
  '    # R54-R4-1: el --mapa debe ser byte a byte el que extraer sello; si no, NULA\n    try: _ex = json.load(open(priv + "/extracto_sellos.json", encoding="utf-8"))\n    except (OSError, ValueError): return nula("extracto_sin_sellos")\n    if sha_b(open(a.mapa, "rb").read()) != _ex.get("sha_mapa"): return nula("mapa_no_coincide_con_el_extracto")\n    # 2. Cargar mapa y controles\n    mapa = json.load(open(a.mapa, encoding="utf-8"))["items"]\n'),
])
ed("R4_2_veredictos_de_jueces_calibrados", [
 ('    # Evaluar preferencia por juez\n', '    # R54-R4-2: cada veredicto debe venir de un juez (nombre y familia) que APROBO la calibracion\n    _ap = {(_n, _d.get("familia")) for _n, _d in (calib_data.get("jueces") or {}).items() if _d.get("dictamen_calibracion") == "APRUEBA"}\n    if not _ap: return nula("calibracion_sin_jueces_aprobados")\n    if any((_v.get("juez"), _v.get("familia")) not in _ap for _v in v_list): return nula("veredicto_de_juez_no_calibrado")\n    # Evaluar preferencia por juez\n'),
])
ed("R4_3_dictamen_no_escribe_por_symlink", [
 ('    if os.path.exists(a.dictamen):\n        print("ERROR: --dictamen ya existe", file=sys.stderr); return 5\n', '    if os.path.lexists(a.dictamen):  # R54-R4-3: lexists (un symlink colgante tambien cuenta como existente)\n        print("ERROR: --dictamen ya existe", file=sys.stderr); return 5\n'),
])
ed("R4_4_etiquetas_duplicadas_son_NULA", [
 ('                etiquetas[str(it["n"])] = str(it["clase"]).strip()\n', '                if str(it["n"]) in etiquetas: _dup_et = True  # R54-R4-4: n repetida\n                etiquetas[str(it["n"])] = str(it["clase"]).strip()\n'),
 ('    etiquetas = {}\n    with open(a.etiquetas', '    etiquetas = {}; _dup_et = False\n    with open(a.etiquetas'),
 ('    # F3: una etiqueta desconocida', '    if _dup_et: return nula("etiqueta_duplicada")\n    # F3: una etiqueta desconocida'),
])
ed("R4_5_controles_con_id_unico", [
 ('    if len(controles) != 15:\n', '    if len(controles) != 15 or len({_c.get("id_control") for _c in controles}) != 15:  # R54-R4-5: 15 id_control distintos\n'),
 ('    if total_ctrl != 15 or aciertos_ctrl < 14:\n', '    if total_ctrl != 15 or len({_m.get("id_control") for _m in mapa.values() if _m.get("tipo") == "CONTROL"}) != 15 or aciertos_ctrl < 14:\n'),
])
ed("R4_6_extraer_sello_faltante_error_limpio", [
 ('        sd = json.loads(lee("%s/sello_%s_o1.json" % (priv, c["id"])).decode())\n', '        try: sd = json.loads(lee("%s/sello_%s_o1.json" % (priv, c["id"])).decode())\n        except (OSError, ValueError):  # R54-R4-6\n            print("ERROR: falta o es invalido el sello de " + c["id"], file=sys.stderr); return 3\n'),
])

ed("R5_1_anclas_externas_mapa_y_clave", [
 ('    p_d.add_argument("--controles-clave", required=True)\n', '    p_d.add_argument("--controles-clave", required=True)\n    p_d.add_argument("--sha-mapa-esperado", default=None)  # R54-R5-1/R5-5: sha publicado fuera de la corrida (salida de extraer / C5)\n    p_d.add_argument("--sha-clave-esperado", default=None)  # sha publicado de la clave de controles sellada por su autora\n'),
 ('    if sha_b(open(a.mapa, "rb").read()) != _ex.get("sha_mapa"): return nula("mapa_no_coincide_con_el_extracto")\n', '    if sha_b(open(a.mapa, "rb").read()) != _ex.get("sha_mapa"): return nula("mapa_no_coincide_con_el_extracto")\n    # R54-R5-1/R5-5: anclas externas obligatorias: el operador no puede reescribir mapa+extracto ni la clave sin que cambie un sha publicado antes\n    if not a.sha_mapa_esperado or sha_b(open(a.mapa, "rb").read()) != a.sha_mapa_esperado: return nula("mapa_sin_ancla_externa_o_distinto")\n    if not a.sha_clave_esperado or sha_b(open(a.controles_clave, "rb").read()) != a.sha_clave_esperado: return nula("clave_sin_ancla_externa_o_distinta")\n    if sha_b(open(os.path.join(a.salida, "oraciones_ciegas.jsonl"), "rb").read()) != _ex.get("sha_oraciones_ciegas"): return nula("oraciones_ciegas_no_coinciden_con_el_extracto")\n'),
])
ed("R5_2_3_veredictos_igual_a_nomina_aprobada_y_tipos", [
 ('    _ap = {(_n, _d.get("familia")) for _n, _d in (calib_data.get("jueces") or {}).items() if _d.get("dictamen_calibracion") == "APRUEBA"}\n', '    _jd = calib_data.get("jueces")\n    if not isinstance(_jd, dict) or not all(isinstance(_d, dict) for _d in _jd.values()): return nula("calibracion_jueces_mal_formada")  # R54-R5-3\n    _ap = {(_n, _d.get("familia")) for _n, _d in _jd.items() if _d.get("dictamen_calibracion") == "APRUEBA"}\n'),
 ('    if any((_v.get("juez"), _v.get("familia")) not in _ap for _v in v_list): return nula("veredicto_de_juez_no_calibrado")\n', '    if any((_v.get("juez"), _v.get("familia")) not in _ap for _v in v_list): return nula("veredicto_de_juez_no_calibrado")\n    if {(_v.get("juez"), _v.get("familia")) for _v in v_list} != _ap: return nula("veredictos_distintos_de_la_nomina_aprobada")  # R54-R5-2: no se elige la terna\n'),
])
ed("R5_4_extraer_sello_sin_claves_error_limpio", [
 ('        for arm in ("A", "B"):\n            if not sd["respuestas"][arm]["ok"]: continue\n', '        try: [sd["respuestas"][_a]["ok"] and sd["respuestas"][_a]["b64"] for _a in ("A", "B")]\n        except (KeyError, TypeError):  # R54-R5-4\n            print("ERROR: sello sin estructura de respuestas en " + c["id"], file=sys.stderr); return 3\n        for arm in ("A", "B"):\n            if not sd["respuestas"][arm]["ok"]: continue\n'),
])

os.makedirs("etapas", exist_ok=True); os.makedirs("diffs", exist_ok=True)
cur = base; open("etapas/S0.py", "w", encoding="utf-8").write(cur)
for i, (nombre, pares) in enumerate(EDS, 1):
    nuevo = cur
    for old, new in pares:
        if nuevo.count(old) != 1: sys.exit("EDICION %s: el texto viejo aparece %d veces: %r" % (nombre, nuevo.count(old), old[:70]))
        nuevo = nuevo.replace(old, new)
    dif = "".join(difflib.unified_diff(cur.splitlines(True), nuevo.splitlines(True), "correr_60v3.py", "correr_60v3.py", n=3))
    open("diffs/diff_%s.txt" % nombre, "w", encoding="utf-8").write(dif)
    open("etapas/S%d.py" % i, "w", encoding="utf-8").write(nuevo); cur = nuevo
open("correr_60v3.py", "w", encoding="utf-8").write(cur)
print("sha final", hashlib.sha256(cur.encode()).hexdigest())
