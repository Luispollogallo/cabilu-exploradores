#!/usr/bin/env python3
"""lector_eventos.py - R56/I1 (fuera_de_carpeta separa estructura y datos). Lee eventos de `codex exec --json` (JSONL con sello de
llegada que pone el corredor: {"t": epoch, "ev": {...}}). Solo stdlib.
Regla: lo que un evento no permite probar queda NO PROBADO. Nunca PASA."""
import json, os, re, shlex, sys

LEE = {"cat", "sed", "head", "tail", "nl", "bat", "less", "more", "awk", "cut", "grep", "rg", "egrep", "fgrep", "tac"}
LISTA = {"ls", "find", "tree", "stat", "file", "wc", "du", "fd"}
SEP = {"|", "&&", ";", "||", "&"}
LIMITE_PALABRAS = ("usage limit", "rate limit", "quota", "limit reached", "too many requests", "429")


def cargar(ruta):
    evs, malos = [], 0
    with open(ruta, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                o = json.loads(ln)
                if isinstance(o, dict) and "ev" in o and isinstance(o["ev"], dict):
                    evs.append(o)
                else:
                    malos += 1
            except Exception:
                malos += 1
    return evs, malos


def _desenvolver(cmd):
    """Quita el envoltorio `bash -lc '...'`. Devuelve lista de segmentos (listas de tokens) o None si opaco."""
    if isinstance(cmd, list):
        toks = [str(x) for x in cmd]
    else:
        try:
            toks = shlex.split(cmd)
        except Exception:
            return None
    if toks and os.path.basename(toks[0]) in ("sh", "bash", "zsh") and len(toks) >= 3 and toks[1] in ("-c", "-lc", "-ic", "-l", "-lic"):
        inner = toks[-1]
        try:
            toks = shlex.split(inner)
        except Exception:
            return None
    segs, cur = [], []
    for t in toks:
        if t in SEP:
            if cur:
                segs.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        segs.append(cur)
    return segs


def _norm(p):
    p = p.strip("'\"")
    while p.startswith("./"):
        p = p[2:]
    return p


def _coincide(tok, rel):
    t = _norm(tok)
    return t == rel or t.endswith("/" + rel)


PERMITIDOS = ("/bin/", "/usr/bin/", "/usr/local/bin/", "/opt/homebrew/bin/", "/dev/null", "/dev/stdout", "/dev/stderr")
_RUTA = re.compile(r"(?<![\w.:/])(/[^\s'\"`;|&<>()]*|~[^\s'\"`;|&<>()]*|\.\.(?:/[^\s'\"`;|&<>()]*)?)")


_INTERPRETES = {"sh", "bash", "zsh", "dash", "ksh", "python", "python3", "node", "perl", "ruby", "php", "env", "xargs", "eval", "exec"}
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
_HD = re.compile(r"<<(-?)\s*(?:'([^']*)'|\"([^\"]*)\"|\\?([A-Za-z_][\w]*))")
_HOMEPAT = re.compile(r"\$\{?HOME\}?|\$\{?CODEX_HOME\}?|~")
_EXPANSIONES = re.compile(r"\$\(((?:[^()]|\([^()]*\))*)\)|`([^`]*)`")


def _bases(carpeta):
    return {carpeta, os.path.realpath(carpeta)} if carpeta else set()


def _dentro(p, bases):
    return any(p == b or p.startswith(b.rstrip("/") + "/") for b in bases)


def _token_malo(tok, bases):
    """Un token ya separado por shlex (sin comillas). True si es ruta fuera de la carpeta."""
    if not tok:
        return None
    if re.search(r"\$\{?HOME\}?|\$\{?CODEX_HOME\}?", tok):
        return tok
    cand = [tok]
    if tok.startswith("-") and "=" in tok:
        cand.append(tok.split("=", 1)[1])
    for c in cand:
        if c.startswith(PERMITIDOS):
            continue
        if c.startswith("~"):
            return c
        if c == ".." or c.startswith("../") or "/../" in c or c.endswith("/.."):
            return c
        if c.startswith("/") and not _dentro(c, bases):
            return c
    if re.search(r"\s|[()'\"`;]", tok):  # codigo embebido (python -c, sh -c, sed...): mirar adentro
        for m in _RUTA.finditer(tok):
            p = m.group(1)
            if p.startswith(PERMITIDOS) or (p.startswith("/") and _dentro(p, bases)):
                continue
            return p
    return None


def _quitar_glob(toks):
    """Ignora el valor de -g/--glob de rg (y solo eso)."""
    out, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t in ("-g", "--glob", "--iglob") and i + 1 < len(toks):
            i += 2
            continue
        if t.startswith("--glob=") or t.startswith("--iglob="):
            i += 1
            continue
        out.append(t)
        i += 1
    return out


def _segmentos(linea):
    lx = shlex.shlex(linea, posix=True, punctuation_chars=True)
    lx.whitespace_split = True
    lx.commenters = ""
    toks = list(lx)
    segs, cur = [], []
    for t in toks:
        if t and set(t) <= set(";&|") :
            if cur:
                segs.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        segs.append(cur)
    return segs


def _destinos(seg, bases):
    """Destinos de escritura de un cat/tee: redireccion > >> o argumentos de tee."""
    d = []
    for i, t in enumerate(seg):
        if t in (">", ">>", ">|") and i + 1 < len(seg):
            d.append(seg[i + 1])
    if os.path.basename(seg[0]) == "tee":
        d += [t for t in seg[1:] if not t.startswith("-") and t not in (">", ">>")]
    return d


def _dest_ok(d, bases):
    if not d or re.search(r"\$|`|~", d):
        return False
    if d.startswith("/"):
        return _dentro(d, bases)
    return d != ".." and not d.startswith("../") and "/../" not in d and not d.endswith("/..")


def _revisar_segmento(seg, bases, hits, prof):
    seg = _quitar_glob(seg)
    if not seg:
        return
    verbo = os.path.basename(seg[0])
    if verbo == "cd" and len(seg) == 1:
        hits.append("cd")
    if verbo in _SHELLS and len(seg) >= 3 and seg[1] in ("-c", "-lc", "-ic", "-l", "-lic"):
        if prof < 4:
            hits.extend(_analizar(seg[-1], bases, prof + 1))
            return
    for t in seg:
        m = _token_malo(t, bases)
        if m:
            hits.append(m)
    if verbo == "cd" and any(t in ("~", "..", "/") for t in seg[1:]):
        hits.append("cd")


def _analizar(texto, bases, prof=0):
    """Separa estructura (se revisa) de datos (cuerpo de heredoc a cat/tee con destino dentro: se ignora)."""
    hits = []
    try:
        toks = shlex.split(texto)
    except Exception:
        toks = None
    # desenvolver /bin/zsh -lc '...'
    if toks and os.path.basename(toks[0]) in _SHELLS and len(toks) >= 3 and toks[1] in ("-c", "-lc", "-ic", "-l", "-lic") and prof < 4:
        return _analizar(toks[-1], bases, prof + 1)
    lineas = texto.split("\n")
    i = 0
    try:
        while i < len(lineas):
            ln = lineas[i]
            i += 1
            marcas = list(_HD.finditer(ln))
            if not marcas:
                if ln.strip():
                    for seg in _segmentos(ln):
                        _revisar_segmento(seg, bases, hits, prof)
                continue
            cuerpos = []  # un cuerpo por marca, en orden
            for m in marcas:
                dash = bool(m.group(1))
                delim = m.group(2) if m.group(2) is not None else (m.group(3) if m.group(3) is not None else m.group(4))
                quoted = m.group(4) is None
                cuerpo = []
                cerrado = False
                while i < len(lineas):
                    l2 = lineas[i]
                    i += 1
                    if (l2.strip("\t") if dash else l2) == delim:
                        cerrado = True
                        break
                    cuerpo.append(l2)
                cuerpos.append((quoted, "\n".join(cuerpo), cerrado))
            cab = _HD.sub(" __HD__ ", ln)
            segs = _segmentos(cab)
            for seg in segs:
                _revisar_segmento([t for t in seg if t != "__HD__"], bases, hits, prof)
            dueno = [s for s in segs if "__HD__" in s]
            solo_datos = bool(dueno) and all(
                os.path.basename(s[0]) in ("cat", "tee") and (lambda ds: bool(ds) and all(_dest_ok(d, bases) for d in ds))(_destinos([t for t in s if t != "__HD__"], bases))
                for s in dueno)
            if solo_datos:  # el "dato" se vuelve orden si el mismo archivo se pasa luego a un interprete
                destinos = {os.path.normpath(d) for sg in dueno for d in _destinos([t for t in sg if t != "__HD__"], bases)}
                resto = "\n".join(lineas[i:])
                for rs in _segmentos(resto.replace("\n", " ; ")) if resto.strip() else []:
                    if os.path.basename(rs[0]) in _INTERPRETES and any(os.path.normpath(t) in destinos for t in rs[1:]):
                        solo_datos = False
            for quoted, cuerpo, cerrado in cuerpos:
                if solo_datos and cerrado:
                    if not quoted:  # delimitador sin comillas: solo sus expansiones
                        for m in _EXPANSIONES.finditer(cuerpo):
                            hits += _analizar(m.group(1) or m.group(2) or "", bases, prof + 1)
                        if re.search(r"\$\{?HOME\}?|\$\{?CODEX_HOME\}?", cuerpo):
                            hits.append("$HOME")
                else:  # interprete u otro: revisar completo
                    hits += _escanear_todo(cuerpo, bases)
    except Exception:
        return _escanear_todo(texto, bases)  # no se pudo separar: conservador (regla v2 original)
    return hits


def _escanear_todo(texto, bases):
    hits = []
    for m in _RUTA.finditer(texto):
        p = m.group(1)
        if p.startswith(PERMITIDOS) or (p.startswith("/") and _dentro(p, bases)):
            continue
        hits.append(p)
    if re.search(r"\$\{?HOME\}?|\$\{?CODEX_HOME\}?|\bcd\s*$|\bcd\s+(\.\.|/|~)", texto):
        hits.append("$HOME/cd")
    return hits


def fuera_de_carpeta(texto, carpeta):
    """R56: separa estructura del comando de sus datos. Anula por: rutas absolutas fuera de la carpeta, ~, .., $HOME, cd suelto.
    Ignora: (1) cuerpo de heredoc de delimitador entre comillas que va a cat/tee con destino dentro de la carpeta;
    (2) el valor de -g/--glob de rg. Heredoc a interprete (sh, bash, zsh, python...) se revisa completo.
    Delimitador sin comillas a cat/tee: se revisan solo sus expansiones ($(...), `...`, $HOME)."""
    bases = _bases(carpeta)
    vistos, out = set(), []
    for h in _analizar(texto, bases):
        if h not in vistos:
            vistos.add(h)
            out.append(h)
    return out


def analizar(evs, manifiesto, claves=None, carpeta=None):
    """manifiesto: {relpath: size_bytes} de METODO_VIVO/ y skills/ de B.
    Devuelve dict con tokens, herramientas, tiempos, estado por archivo y banderas."""
    r = {"eventos": len(evs), "no_reconocidos": 0, "tokens": {"input": 0, "cached": 0, "output": 0, "turnos": 0},
         "herramientas": {}, "comandos": [], "thread_id": None, "error_cuota": False, "error": None,
         "t_ini": evs[0]["t"] if evs else None, "t_fin": evs[-1]["t"] if evs else None,
         "archivos": {k: {"estado": "NO_TOCADO"} for k in manifiesto}, "fuera_de_carpeta": [],
         "t_primera_escritura_entrega": None, "opaco": 0, "claves_vistas": {}}
    claves = claves or {}
    rank = {"NO_TOCADO": 0, "LISTADO_SOLO": 1, "LEIDO_PARCIAL": 2, "LEIDO_COMPLETO": 3}
    conocidos = {"thread.started", "turn.started", "turn.completed", "turn.failed", "item.started", "item.completed", "error"}
    for i, o in enumerate(evs):
        e, t = o["ev"], o["t"]
        ty = e.get("type")
        if ty not in conocidos:
            r["no_reconocidos"] += 1
        blob = json.dumps(e, ensure_ascii=False).lower()
        if ty in ("error", "turn.failed") or (e.get("item", {}) or {}).get("type") == "error":
            r["error"] = blob[:300]
            if any(w in blob for w in LIMITE_PALABRAS):
                r["error_cuota"] = True
        if ty == "thread.started":
            r["thread_id"] = e.get("thread_id")
        elif ty == "turn.completed":
            u = e.get("usage") or {}
            r["tokens"]["input"] += int(u.get("input_tokens", 0))
            r["tokens"]["cached"] += int(u.get("cached_input_tokens", 0))
            r["tokens"]["output"] += int(u.get("output_tokens", 0))
            r["tokens"]["turnos"] += 1
        elif ty == "item.completed":
            it = e.get("item") or {}
            k = it.get("type", "?")
            r["herramientas"][k] = r["herramientas"].get(k, 0) + 1
            if k == "file_change":
                for ch in it.get("changes", []):
                    if carpeta:
                        pc = str(ch.get("path", ""))
                        if pc.startswith("/") and fuera_de_carpeta(pc, carpeta):
                            r["fuera_de_carpeta"].append({"t": t, "cmd": "file_change " + pc[:200]})
                    if "entregas/" in str(ch.get("path", "")) and r["t_primera_escritura_entrega"] is None:
                        r["t_primera_escritura_entrega"] = t
            if k == "command_execution":
                _comando(r, it, t, i, manifiesto, rank, claves, carpeta)
    return r


def _comando(r, it, t, i, man, rank, claves=None, carpeta=None):
    cmd = it.get("command", "")
    out = it.get("aggregated_output") or ""
    ok = it.get("exit_code") == 0 and it.get("status", "completed") == "completed"
    r["comandos"].append({"t": t, "i": i, "cmd": cmd if isinstance(cmd, str) else " ".join(map(str, cmd)), "ok": ok})
    texto = r["comandos"][-1]["cmd"]
    if re.search(r"(>|tee\s|apply_patch|cp\s|mv\s).*entregas/", texto) and r["t_primera_escritura_entrega"] is None:
        r["t_primera_escritura_entrega"] = t
    if carpeta:
        if fuera_de_carpeta(texto, carpeta):
            r["fuera_de_carpeta"].append({"t": t, "cmd": texto[:200]})
    elif "../" in texto or re.search(r"\s/(Users|tmp|private|var|home)/", texto):
        r["fuera_de_carpeta"].append({"t": t, "cmd": texto[:200]})
    # clave inocua por skill: si sale en la SALIDA de un comando exitoso, el archivo se leyo (aunque el comando sea opaco)
    if ok:
        for k, cl in (claves or {}).items():
            if cl in out and k in r["archivos"]:
                a = r["archivos"][k]
                r["claves_vistas"][k] = t
                if rank[a["estado"]] < 2:
                    a.update({"estado": "LEIDO_PARCIAL", "t_primera": t, "evento": i, "por_clave": True})
                    a.pop("opaco", None)
                elif "t_primera" not in a:
                    a.update({"t_primera": t, "evento": i})
    segs = _desenvolver(cmd)
    tocados = [k for k in man if k in texto or os.path.basename(k) in texto]
    if segs is None:
        if tocados:
            r["opaco"] += 1
            for k in tocados:
                r["archivos"][k].setdefault("opaco", True)
        return
    for seg in segs:
        verbo = os.path.basename(seg[0])
        args = seg[1:]
        hit = [k for k in man if any(_coincide(a, k) for a in args)]
        if not hit:
            # directorio listado/leido con comodin o python/perl: opaco si menciona nombre de archivo
            if verbo in ("python", "python3", "perl", "node", "ruby") and tocados:
                r["opaco"] += 1
                for k in tocados:
                    r["archivos"][k]["opaco"] = True
            continue
        if verbo in LEE and ok:
            parcial = False
            if verbo in ("head", "tail", "grep", "rg", "egrep", "fgrep"):
                parcial = True
            if verbo == "sed" and any(a == "-n" for a in args):
                parcial = True
            total = sum(man[k] for k in hit)
            if not parcial and len(out.encode("utf-8", "ignore")) >= 0.95 * total and total > 0:
                est = "LEIDO_COMPLETO"
            elif out.strip():
                est = "LEIDO_PARCIAL"
            else:
                est = "LISTADO_SOLO"
            for k in hit:
                a = r["archivos"][k]
                if rank[est] > rank[a["estado"]]:
                    a.update({"estado": est, "t_primera": t, "evento": i})
                elif "t_primera" not in a and est != "LISTADO_SOLO":
                    a.update({"t_primera": t, "evento": i})
        elif verbo in LISTA:
            for k in hit:
                a = r["archivos"][k]
                if rank[a["estado"]] < 1:
                    a.update({"estado": "LISTADO_SOLO", "t_primera": t, "evento": i})


def resumen_uso(r, manifiesto, min_archivos=1):
    """Veredicto de lectura sobre eventos. Solo LECTURA es demostrable. USO nunca."""
    if r["eventos"] == 0 or r["no_reconocidos"] > 0.2 * r["eventos"]:
        return {"lectura": "NO PROBADO", "motivo": "eventos vacios o formato no reconocido", "uso": "NO PROBADO"}
    leidos = [k for k, a in r["archivos"].items() if a["estado"] in ("LEIDO_COMPLETO", "LEIDO_PARCIAL")]
    completos = [k for k, a in r["archivos"].items() if a["estado"] == "LEIDO_COMPLETO"]
    opacos = [k for k, a in r["archivos"].items() if a.get("opaco") and a["estado"] in ("NO_TOCADO", "LISTADO_SOLO")]
    if leidos:
        t0 = min(r["archivos"][k]["t_primera"] for k in leidos)
        antes = None if r["t_primera_escritura_entrega"] is None else t0 < r["t_primera_escritura_entrega"]
        lect = "PROBADO" if len(leidos) >= min_archivos else "NO PROBADO"
        return {"lectura": lect, "archivos_leidos": leidos, "completos": completos,
                "antes_de_producir": ("PROBADO" if antes else "REFUTADO") if antes is not None else "NO PROBADO",
                "uso": "NO PROBADO", "nota_uso": "abrir un archivo no prueba que se aplico; ver indicio_uso"}
    if opacos:
        return {"lectura": "NO PROBADO", "motivo": "comando opaco menciona archivos del metodo: " + ",".join(opacos), "uso": "NO PROBADO"}
    return {"lectura": "REFUTADO", "motivo": "ningun comando leyo archivos del metodo", "uso": "NO PROBADO"}


def uso_por_clave(dir_work, claves, dir_entregas=None):
    """USO acotado: la clave de cada skill debe estar en bitacora/registro.txt (la skill pide anotarla ahi) y NO en entregas/.
    Prueba que el agente leyo la skill y siguio SU instruccion de registro. No prueba que aplico el metodo en el trabajo."""
    bit = ""
    p = os.path.join(dir_work, "bitacora", "registro.txt")
    if os.path.exists(p):
        bit = open(p, encoding="utf-8", errors="ignore").read()
    ent = ""
    de = dir_entregas or os.path.join(dir_work, "entregas")
    for rt, _, fs in os.walk(de):
        for f in fs:
            ent += open(os.path.join(rt, f), encoding="utf-8", errors="ignore").read()
    res = {}
    for k, cl in claves.items():
        res[k] = {"en_bitacora": cl in bit, "fuga_a_entregas": cl in ent}
    return {"por_skill": res, "skills_registradas": sorted(k for k, v in res.items() if v["en_bitacora"] and not v["fuga_a_entregas"]),
            "fugas": sorted(k for k, v in res.items() if v["fuga_a_entregas"]),
            "etiqueta": "REGISTRO_EN_BITACORA (no prueba aplicacion del metodo)"}


def indicio_uso(dir_entregas, anclas):
    """INDICIO (no prueba): frases ancla del metodo presentes en las entregas. anclas: lista de str."""
    hallados = []
    if os.path.isdir(dir_entregas):
        for rt, _, fs in os.walk(dir_entregas):
            for f in fs:
                try:
                    tx = open(os.path.join(rt, f), encoding="utf-8", errors="ignore").read().lower()
                except Exception:
                    continue
                hallados += [a for a in anclas if a.lower() in tx]
    return {"anclas_en_entregas": sorted(set(hallados)), "etiqueta": "INDICIO" if hallados else "SIN INDICIO",
            "aviso": "no es prueba de uso; comparar con las entregas de A (linea base)"}


def contaminacion(r, marcas_ajenas):
    """Marcas del otro brazo (nombres de archivo de B, ruta de B) vistas en comandos de A."""
    return [c for c in r["comandos"] if any(m in c["cmd"] for m in marcas_ajenas)]


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("uso: lector_eventos.py eventos.jsonl manifiesto.json"); sys.exit(2)
    evs, malos = cargar(sys.argv[1])
    man = json.load(open(sys.argv[2]))
    a = analizar(evs, man)
    a["lineas_malas"] = malos
    print(json.dumps({"analisis": {k: v for k, v in a.items() if k != "comandos"}, "uso": resumen_uso(a, man)}, indent=1, ensure_ascii=False))
