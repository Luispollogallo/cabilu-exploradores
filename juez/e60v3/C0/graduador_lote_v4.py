#!/usr/bin/env python3
"""graduador_lote_v4.py (I1, R27: UNA correccion pedida en la tarea r27, declarada no verificada: --dictamen, <dictamen>.log.jsonl y privado/log_dictaminar.jsonl no pueden existir antes ni ser symlink (os.path.lexists, rc 5 ANTES de escribir nada) y se escriben con O_EXCL|O_NOFOLLOW. v3 0f2fb0cf intacto. Antes: graduador_lote_v3.py (I1, R26: UNA correccion pedida en la tarea r26 tras la auditoria de GrokBot, declarada no verificada: (1) los casos con alerta_filtracion_de_brazo NO cuentan; si quedan <3 limpios -> SIN_DATOS(filtracion) y el dictamen lista los excluidos; (2) la fase dictaminar escribe SIEMPRE su log tambien dentro de <salida>/privado/log_dictaminar.jsonl ademas de <dictamen>.log.jsonl. v2 2cc4f8e6 intacto. Antes: graduador_lote_v2.py (I1, R21 P2 v2: UNICA correccion tras ataque de I3; v1 intacto, pilar Crear/graduar). Python 3 stdlib.
REUSA la tuberia de paquete_codex.py (importado SIN modificar): LogEncadenado,
llama_modelo (proceso nuevo por llamada, stdin/stdout, timeout 300 s), sha_b.
Dos fases, separadas A PROPOSITO:
  correr     : por cada candidata, 3 casos x {A sin skill, B con skill} = 6 llamadas
               a --modelo-cmd. Panel ciego POR candidata (X/Y al azar por caso) y sello
               aparte por candidata. NO emite dictamen.
  dictaminar : lee un archivo de veredictos del juez EXTERNO y solo entonces abre los
               sellos y emite GRADUA / RECHAZA / SIN_DATOS por candidata.
Reglas de dictamen (definidas antes de la prueba):
  SIN_DATOS : la candidata no tiene los 3 veredictos validos, o alguna respuesta del
              modelo fallo/quedo vacia, o el sello no coincide con el panel.
  GRADUA    : B gana >=2 de 3 y B gana mas que A.   RECHAZA: cualquier otro caso con datos.
  Toda candidata recibe exactamente UN dictamen (cero en limbo); una candidata del
  archivo de veredictos que no existe en la corrida aborta (rc 4).
Candidata = carpeta con SKILL.md y casos.json ([{"id","peticion"} x3 exactos]).
Entrada al modelo (exacta, registrada por sha):  A: "PETICION:\\n<p>\\n"
  B: "SKILL:\\n<SKILL.md>\\n\\nPETICION:\\n<p>\\n"
Veredictos v2: {"<candidata>": {"sha_panel": "<sha256 del panel_<cand>.txt que juzgo>", "veredictos": {"<id_caso>": "X"|"Y"|"EMPATE"}}}
  (el sha_panel liga el veredicto a ESTA corrida; otro panel => SIN_DATOS)
Uso:
  python3 graduador_lote.py correr --candidatas DIR --modelo-cmd CMD --salida DIR_NUEVO [--semilla N]
  python3 graduador_lote.py dictaminar --salida DIR --veredictos V.json --dictamen OUT.json
Limites v2: el sello se compara con el SELLO del log y la cadena del log se recalcula, pero quien pueda reescribir TODO el directorio (log incluido) sigue pudiendo falsificar; sin sandbox. Proceso nuevo no es sesion limpia; el juez externo no lo aporta este script."""
import argparse, base64, json, os, secrets, sys, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paquete_codex import LogEncadenado, llama_modelo, sha_b, utcnow

def lee(p):
    with open(p, "rb") as f: return f.read()

def candidatas(d):
    out = []
    for n in sorted(os.listdir(d)):
        p = os.path.join(d, n)
        if os.path.isdir(p):
            if not (os.path.isfile(p + "/SKILL.md") and os.path.isfile(p + "/casos.json")):
                sys.exit("ERROR: candidata %s sin SKILL.md/casos.json" % n)
            c = json.loads(lee(p + "/casos.json").decode())
            if not isinstance(c, list) or len(c) != 3 or len({x.get("id") for x in c}) != 3 \
               or not all(isinstance(x.get("peticion"), str) and x["peticion"].strip() for x in c):
                sys.exit("ERROR: candidata %s requiere EXACTAMENTE 3 casos con id unico y peticion" % n)
            out.append((n, lee(p + "/SKILL.md").decode(), c))
    if not out: sys.exit("ERROR: sin candidatas")
    return out

def cmd_correr(a):
    if os.path.exists(a.salida) and os.listdir(a.salida): sys.exit("ERROR: --salida debe no existir o estar vacia")
    os.makedirs(a.salida + "/privado", exist_ok=True); os.makedirs(a.salida + "/revisor", exist_ok=True)
    cands = candidatas(a.candidatas)
    semilla = a.semilla if a.semilla is not None else secrets.randbelow(2**62)
    rng = random.Random(semilla)
    log = LogEncadenado(a.salida + "/privado/log_graduador.jsonl", {
        "fase": "correr", "fecha": utcnow(), "modelo_cmd": a.modelo_cmd,
        "candidatas": {n: sha_b(skill.encode()) for n, skill, _ in cands},
        "sha_script": sha_b(lee(__file__)), "sha_paquete_codex": sha_b(lee(os.path.join(os.path.dirname(os.path.abspath(__file__)), "paquete_codex.py")))})
    errores = 0; alertas_f = {}
    for n, skill, casos in cands:
        resp, panel = {}, []
        for c in casos:
            ent = {"A": ("PETICION:\n%s\n" % c["peticion"]).encode(),
                   "B": ("SKILL:\n%s\n\nPETICION:\n%s\n" % (skill, c["peticion"])).encode()}
            r = {}
            for brazo in ("A", "B"):
                log.evento("ENTRADA", {"cand": n, "caso": c["id"], "brazo": brazo, "sha_entrada": sha_b(ent[brazo])})
                m = llama_modelo(a.modelo_cmd, ent[brazo])
                txt = m["stdout_b"]
                ok = m["error"] is None and m["rc"] == 0 and txt.strip() != b""
                errores += (not ok)
                log.evento("SALIDA", {"cand": n, "caso": c["id"], "brazo": brazo, "rc": m["rc"], "error": m["error"],
                                      "ok": ok, "sha_salida": sha_b(txt)})
                r[brazo] = {"ok": ok, "b64": base64.b64encode(txt).decode(), "sha": sha_b(txt), "rc": m["rc"], "error": m["error"]}
            resp[c["id"]] = r
            x_es_B = rng.random() < 0.5
            tx = lambda b: base64.b64decode(r[b]["b64"]).decode("utf-8", "replace").strip()
            X, Y = (tx("B"), tx("A")) if x_es_B else (tx("A"), tx("B"))
            panel.append({"id": c["id"], "peticion": c["peticion"], "X": X, "Y": Y, "x_es_B": x_es_B})
        ln = lambda t: t.replace("\\", "\\\\").replace("\r", "\\r").replace("\n", "\\n")
        txt_panel = "".join("%s | PETICION: %s\n  X: %s\n  Y: %s\n" % (p["id"], ln(p["peticion"]), ln(p["X"]), ln(p["Y"])) for p in panel)
        open("%s/revisor/panel_%s.txt" % (a.salida, n), "w", encoding="utf-8").write(txt_panel)
        marc = [skill.strip().splitlines()[0][:60]] if skill.strip() else []
        alertas = sorted({p["id"] for p in panel if "SKILL:" in (p["X"] + p["Y"]) or any(m and m in (p["X"] + p["Y"]) for m in marc)})
        if alertas: alertas_f[n] = alertas
        sello = {"cand": n, "semilla": semilla, "mapeo": {p["id"]: ("X=B,Y=A" if p["x_es_B"] else "X=A,Y=B") for p in panel},
                 "sha_panel": sha_b(txt_panel.encode()), "respuestas": resp}
        sb = json.dumps(sello, ensure_ascii=False, sort_keys=True, indent=1).encode()
        open("%s/privado/sello_%s.json" % (a.salida, n), "wb").write(sb)
        log.evento("SELLO", {"cand": n, "sha_sello": sha_b(sb), "sha_panel": sello["sha_panel"], "alerta_filtracion_casos": alertas})
    log.evento("CIERRE", {"candidatas": len(cands), "errores_llamada": errores})
    cola = log.cola(); log.cerrar()
    res = {"candidatas": [n for n, _, _ in cands], "errores_llamada": errores, "cabeza": log.cabeza, "cola": cola,
           "alertas_posible_filtracion_de_brazo": alertas_f,
           "nota": "Sin dictamen: falta el juez externo. Entregar al juez SOLO revisor/."}
    print(json.dumps(res, ensure_ascii=False))
    if errores: print("ERROR: %d llamadas al modelo fallaron o vinieron vacias; esas candidatas saldran SIN_DATOS" % errores, file=sys.stderr); return 2
    return 0

def verifica_log(ruta):
    prev, ev = "0" * 64, []
    for n, l in enumerate(open(ruta, encoding="utf-8")):
        e = json.loads(l)
        if e["seq"] != n or e["sha_previo"] != prev: return None, "cadena_rota_en_%d" % n
        if sha_b((prev + LogEncadenado.payload_hash(e["seq"], e["ts"], e["tipo"], e["datos"])).encode("utf-8")) != e["sha_entrada"]: return None, "hash_incorrecto_en_%d" % n
        prev = e["sha_entrada"]; ev.append(e)
    return ev, None

def cmd_dictaminar(a):
    ruta_v = a.veredictos; priv = a.salida + "/privado"
    if not os.path.isfile(ruta_v): sys.exit("ERROR: sin archivo de veredictos; no hay dictamen sin juez externo")
    if not os.path.isfile(priv + "/log_graduador.jsonl"): sys.exit("ERROR: salida sin log de la fase correr")
    if any(os.path.lexists(x) for x in (a.dictamen, a.dictamen + ".log.jsonl", priv + "/log_dictaminar.jsonl")): print("ERROR: --dictamen, su log o privado/log_dictaminar.jsonl ya existen o son symlink; no se escribe nada", file=sys.stderr); return 5
    try: marca = open(priv + "/DICTAMEN_EMITIDO.txt", "x")
    except FileExistsError: print("ERROR: esta corrida ya tiene dictamen emitido; una corrida, un dictamen", file=sys.stderr); return 5
    try: ver = json.loads(lee(ruta_v).decode())
    except Exception as e: print("ERROR: veredictos no es JSON valido: %s" % e, file=sys.stderr); os.remove(priv + "/DICTAMEN_EMITIDO.txt"); return 3
    if not isinstance(ver, dict) or not all(isinstance(k, str) and isinstance(v, dict) for k, v in ver.items()):
        print("ERROR: veredictos debe ser {candidata: {sha_panel, veredictos}}", file=sys.stderr); os.remove(priv + "/DICTAMEN_EMITIDO.txt"); return 3
    evs, err = verifica_log(priv + "/log_graduador.jsonl")
    if err: print("ERROR: log de la corrida invalido: %s" % err, file=sys.stderr); os.remove(priv + "/DICTAMEN_EMITIDO.txt"); return 6
    sellos_log = {}
    for e in evs:
        if e["tipo"] == "SELLO": sellos_log.setdefault(e["datos"]["cand"], []).append(e["datos"])
    sellos, dup = {}, set()
    for f in sorted(os.listdir(priv)):
        if f.startswith("sello_"):
            s = json.loads(lee(priv + "/" + f).decode())
            if s["cand"] in sellos or f != "sello_%s.json" % s["cand"]: dup.add(s["cand"])
            sellos[s["cand"]] = (s, sha_b(lee(priv + "/" + f)))
    desconocidas = sorted(set(ver) - set(sellos))
    if desconocidas: print("ERROR: veredictos de candidatas inexistentes: %s" % desconocidas, file=sys.stderr); os.remove(priv + "/DICTAMEN_EMITIDO.txt"); return 4
    dic = {}
    for n, (s, shas) in sorted(sellos.items()):
        motivo = None
        panel_p = "%s/revisor/panel_%s.txt" % (a.salida, n)
        sl = sellos_log.get(n, [])
        if n in dup or len(sl) != 1 or sl[0]["sha_sello"] != shas: motivo = "sello_no_coincide_con_log"
        elif not os.path.isfile(panel_p) or sha_b(lee(panel_p)) != s["sha_panel"] or sl[0]["sha_panel"] != s["sha_panel"]: motivo = "panel_no_coincide_con_sello"
        elif any((not r["A"]["ok"]) or (not r["B"]["ok"]) for r in s["respuestas"].values()): motivo = "respuesta_modelo_fallida_o_vacia"
        excl = sorted(sl[0].get("alerta_filtracion_casos") or []) if len(sl) == 1 else []
        vv = ver.get(n, {})
        v = vv.get("veredictos")
        if motivo is None and vv.get("sha_panel") != s["sha_panel"]: motivo = "veredicto_de_otro_panel_o_sin_sha_panel"
        if motivo is None and (not isinstance(v, dict) or set(v) != set(s["mapeo"]) or any(x not in ("X", "Y", "EMPATE") for x in v.values())): motivo = "veredictos_incompletos_o_invalidos"
        if motivo: dic[n] = {"dictamen": "SIN_DATOS", "motivo": motivo}; continue
        limpios = [c for c in v if c not in excl]
        if len(limpios) < 3:
            dic[n] = {"dictamen": "SIN_DATOS", "motivo": "filtracion", "casos_limpios": len(limpios), "casos_excluidos": excl}; continue
        a_, b_, e_ = 0, 0, 0
        for cid, x in v.items():
            if cid in excl: continue
            if x == "EMPATE": e_ += 1; continue
            x_es_B = s["mapeo"][cid] == "X=B,Y=A"
            if (x == "X") == x_es_B: b_ += 1
            else: a_ += 1
        dic[n] = {"dictamen": "GRADUA" if (b_ >= 2 and b_ > a_) else "RECHAZA", "B_gana": b_, "A_gana": a_, "empates": e_}
        if excl: dic[n]["casos_excluidos"] = excl
    log = LogEncadenado(a.dictamen + ".log.jsonl", {"fase": "dictaminar", "fecha": utcnow(), "sha_veredictos": sha_b(lee(ruta_v)),
            "sha_log_correr": sha_b(lee(priv + "/log_graduador.jsonl"))})
    log.evento("DICTAMEN", dic); cola = log.cola(); log.cerrar()
    out = {"dictamen": dic, "sha_veredictos": sha_b(lee(ruta_v)), "cabeza_log_dictamen": log.cabeza, "cola": cola,
           "limbo": [n for n, d in dic.items() if d["dictamen"] not in ("GRADUA", "RECHAZA", "SIN_DATOS")]}
    _fl = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    _fd = os.open(a.dictamen, _fl, 0o644)
    with os.fdopen(_fd, "w", encoding="utf-8") as _f: _f.write(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    _fd = os.open(priv + "/log_dictaminar.jsonl", _fl, 0o644)
    with os.fdopen(_fd, "wb") as _f: _f.write(lee(a.dictamen + ".log.jsonl"))
    marca.write(sha_b(lee(a.dictamen))); marca.close()
    print(json.dumps(out, ensure_ascii=False)); return 0

def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="c", required=True)
    c = sp.add_parser("correr"); c.add_argument("--candidatas", required=True); c.add_argument("--modelo-cmd", required=True)
    c.add_argument("--salida", required=True); c.add_argument("--semilla", type=int)
    d = sp.add_parser("dictaminar"); d.add_argument("--salida", required=True); d.add_argument("--veredictos", required=True); d.add_argument("--dictamen", required=True)
    a = ap.parse_args(); sys.exit(cmd_correr(a) if a.c == "correr" else cmd_dictaminar(a))
if __name__ == "__main__": main()
