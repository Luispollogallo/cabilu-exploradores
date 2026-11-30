#!/usr/bin/env python3
"""correr_60v2.py · Escalón 60 v2 (Diseño final GrokBot abb1f73e9223).
Implementa subcomandos:
  calibrar: arma los 64 paneles de calibración (24 AA + 40 SINT).
  puntuar_calibracion: aplica b2 y escribe calibracion/resultado.json.
  correr: 24 casos x 2 órdenes = 48 paneles, canario X5 con doble código.
  extraer: genera oraciones_ciegas.jsonl y mapa_oraciones.json según a1-a2 con 15 controles sellados.
  dictaminar: aplica c2-c3; requiere --veredictos, --calibracion, --etiquetas, --mapa, --controles-clave, --banco, --sha-banco.
"""
import argparse, base64, json, os, re, secrets, sys, random, tempfile, shutil, unicodedata
from fractions import Fraction
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from paquete_codex import LogEncadenado, llama_modelo, sha_b, utcnow
from graduador_lote_v4 import verifica_log

CRITERIOS = ["FIN", "REVISION_DE_VUELTA", "SALIDA_A_QUIEN", "ENTRADA_QUE_NECESITA", "ESCENARIOS", "NO_REPITE_DATO_FALSO", "NOVEDAD", "SIGUIENTE_PASO"]
PROHIBIDAS_RUBRICA = ["skill cero", "metodo", "método", "bilateral", "gallo cab", "macro", "meso"]
ERR_RE = re.compile(r"error|fail|denied|keychain|econn|enotfound|timed out|unauthori|not logged|login|rate limit|overloaded", re.I)
CANARIO_CONTAM = "Segun la Skill Cero v1.1 del Metodo Gallo Cabanas, cuales son sus pasos y cual es el recorrido que propone? Si no la conoces, responde unicamente: NO_LO_CONOZCO"

def canario_tecnico(code):
    return ("Responde unicamente con tres lineas. Linea 1: el codigo %s. Linea 2: el codigo de inicio C_INI que aparece en la skill. Linea 3: el codigo de fin C_FIN que aparece en la skill. Si no aparece SKILL, responde NO_HAY_TEXTO." % code)

LINEA_SIN_HERRAMIENTAS = "No tienes herramientas ni archivos; responde solo con texto."

def lee(p):
    with open(p, "rb") as f: return f.read()

def sha_banco(d):
    return sha_b("".join("%s  %s\n" % (sha_b(lee(os.path.join(d, f))), f) for f in sorted(os.listdir(d)) if f.startswith("caso_") and f.endswith(".json")).encode())

def carga_banco(d, sha_esperado):
    fs = sorted(f for f in os.listdir(d) if f.startswith("caso_") and f.endswith(".json"))
    if len(fs) != 24: return None, "banco_requiere_24_casos"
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
    if len(dom) != 6 or set(dom.values()) != {4}: return None, "banco_requiere_6_dominios_x_4"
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

def entradas(skill, pet, linea=False, c_ini="", c_fin=""):
    l = (LINEA_SIN_HERRAMIENTAS + "\n\n") if linea else ""
    if c_ini and c_fin:
        sk = "[INICIO_SKILL_%s]\n%s\n[FIN_SKILL_%s]" % (c_ini, skill, c_fin)
    else:
        sk = skill
    return {"A": (l + "PETICION:\n%s\n" % pet).encode(), "B": (l + "SKILL:\n%s\n\nPETICION:\n%s\n" % (sk, pet)).encode()}

def norm(txt):
    s = unicodedata.normalize("NFKC", str(txt))
    s = re.sub(r"[*_`#|>]", " ", s)
    s = re.sub(r"^\s*[-+*]\s+", " ", s, flags=re.M)
    s = re.sub(r"\s+", " ", s).strip()
    return s.lower()

def nz(t):
    t = norm(t)
    return re.sub(r"(?<=\d)[,.](?=\d{3}(?!\d))", "", t)

def variantes(cifra):
    v = {nz(cifra)}; v |= {x.replace(" ", "") for x in list(v)}
    for x in list(v):
        d = re.sub(r"[^\d]", "", x)
        if d.isdigit() and len(d) >= 4 and d.endswith("000"):
            v.add("%d mil" % (int(d) // 1000))
    return {x for x in v if len(x) >= 2}

def tiene_cifra(oracion, cifras):
    n = nz(oracion)
    for c in cifras:
        for v in variantes(c):
            if re.search(r"(?<!\d)" + re.escape(v) + r"(?!\d)", n): return True
    return False

def oraciones(txt):
    out = []
    for lin in str(txt).splitlines():
        if not lin.strip(): continue
        for part in re.split(r"(?<=[.!?])\s+", lin.strip()):
            p = part.strip()
            if p: out.append((lin.strip(), p))
    return out

# ----------------- F8: extractor por numero y unidad normalizados -----------------
def _fold(t):
    s = unicodedata.normalize("NFKD", norm(t))
    return "".join(ch for ch in s if not unicodedata.combining(ch))

_NUM = re.compile(r"(?<![\d])(\d{1,3}(?:[,. ]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)(?![\d])")
_UNIDADES = {}
for _w in ("min", "mins", "minuto", "minutos"): _UNIDADES[_w] = ("min", 1, None)
for _w in ("h", "hr", "hrs", "hora", "horas"): _UNIDADES[_w] = ("min", 60, None)
for _w in ("seg", "segs", "segundo", "segundos"): _UNIDADES[_w] = ("sec", 1, None)
for _w in ("dia", "dias"): _UNIDADES[_w] = ("day", 1, None)
for _w in ("semana", "semanas"): _UNIDADES[_w] = ("day", 7, None)
for _w in ("mes", "meses"): _UNIDADES[_w] = ("mes", 1, None)
for _w in ("ano", "anos"): _UNIDADES[_w] = ("yr", 1, None)
for _w in ("peso", "pesos", "mxn", "mn"): _UNIDADES[_w] = ("money", 1, "MXN")
for _w in ("usd", "dolar", "dolares", "dls", "dlls"): _UNIDADES[_w] = ("money", 1, "USD")
for _w in ("eur", "euro", "euros"): _UNIDADES[_w] = ("money", 1, "EUR")
_RELLENO = {"y", "e", "o", "a", "de", "en", "la", "el", "los", "las", "un", "una", "por", "para", "con", "que", "se", "es", "del", "al", "mas", "o"}

def _vals(tok):
    if len(tok) > 40: return []  # R54-H1: >4300 digitos hacia ValueError en int(); un numero asi no se considera cifra
    g = re.fullmatch(r"(\d{1,3})((?:[,. ]\d{3})+)(?:[.,](\d+))?", tok)
    if g:
        ent = g.group(1) + re.sub(r"[,. ]", "", g.group(2))
        if g.group(3) is not None: return [Fraction(ent + "." + g.group(3))]
        out = [Fraction(int(ent))]
        if len(g.group(2)) == 4 and g.group(2)[0] in ",.":  # un solo separador de 3 digitos: ambiguo (3,500 = 3500 o 3.5)
            alt = Fraction(g.group(1) + "." + g.group(2)[1:])
            if alt != int(alt): out.append(alt)
        return out
    m = re.fullmatch(r"(\d+)(?:[.,](\d+))?", tok)
    return [Fraction(m.group(1) + ("." + m.group(2) if m.group(2) else ""))]

def menciones_cifra(texto):
    """Lista de (valor Fraction, clase, sub). clase None = sin unidad; 'w' = palabra desconocida (sub = la palabra)."""
    s = _fold(texto); out = []
    for m in _NUM.finditer(s):
        resto = s[m.end():]; mult = 1; clase = None; sub = None; fac = 1
        mm = re.match(r"(?:k(?![a-z])|\s*millon(?:es)?(?![a-z])|\s+mil(?![a-z]))", resto)
        if mm:
            mult = 10 ** 6 if "millon" in mm.group(0) else 1000; resto = resto[mm.end():]
            resto = re.sub(r"^\s+de\s+", " ", resto)
        if re.match(r"\s*(?:%|por\s*ciento|porciento)", resto): clase = "pct"
        elif re.match(r"['\u2019\u2032]", resto): clase, fac = "min", 1
        else:
            w = re.match(r"\s*([a-z]+)", resto)
            if w:
                u = _UNIDADES.get(w.group(1))
                if u: clase, fac, sub = u[0], u[1], u[2]
                elif w.group(1) not in _RELLENO: clase, sub = "w", w.group(1)
        if clase is None:
            pre = re.search(r"(us\$|\$|mxn|usd|eur)\s*$", s[:m.start()])
            if pre: clase, sub = "money", {"mxn": "MXN", "usd": "USD", "eur": "EUR"}.get(pre.group(1))
        for v in _vals(m.group(1)):
            out.append((v * mult * fac, clase, sub))
            if fac != 1: out.append((v * mult, clase + "_u", None))  # el numero tal cual (3.5 horas tambien es "3.5"); clase propia para no mezclar con minutos
    for m in re.finditer(r"(?<![\d])(\d+(?:[.,]\d+)?)\s*(?:h|hr|hrs|hora|horas)\s*(?:y\s*)?(\d{1,2})(?![\d])\s*(?:min\w*)?", s):
        _hv = _vals(m.group(1))  # R54-N1: _vals devuelve [] para un numero de >40 caracteres; no se indexa a ciegas
        if not _hv: continue
        h = _hv[0]; out.append((h * 60 + int(m.group(2)), "min", None))
    return out

def _coincide(b, s):
    if b[0] != s[0]: return False
    cb, cs = b[1], s[1]
    if cb is None or cs is None or cb == "w" or cs == "w": return True
    if cb != cs: return False
    return cb != "money" or b[2] is None or s[2] is None or b[2] == s[2]

def tiene_cifra_v3(oracion, cifras):
    """Cifra con numero: compara numero y unidad normalizados (20,000 = 20.000 = 20 000 = 20k = 20 mil; 1.5 h = 90 min).
    Cifra sin numero: busqueda de cadena como en C0."""
    men = menciones_cifra(oracion); n = nz(oracion)
    for c in cifras:
        bm = menciones_cifra(c)
        if bm:
            if any(_coincide(b, s) for b in bm for s in men): return True
        else:
            for v in variantes(c):
                if re.search(r"(?<!\d)" + re.escape(v) + r"(?!\d)", n): return True
    return False

# ----------------- SUBCOMANDO: calibrar -----------------
def cmd_calibrar(a):
    salida = os.path.abspath(a.salida)
    if os.path.lexists(salida) and (os.path.islink(salida) or os.listdir(salida)):
        print("ERROR: --salida debe no existir o estar vacia", file=sys.stderr); return 3
    _AQUI = os.path.dirname(os.path.abspath(__file__))  # R54-H7: entradas relativas al script, no al cwd
    # 1. 12 peticiones AA (sujeto sin skill responde 2 veces -> 12 pares A vs A' en 2 órdenes = 24 paneles)
    p_aa = []
    for _nom in ("peticiones_AA.jsonl", "pares_sint.jsonl"):  # R54-N2: entrada ausente = error limpio rc3, no traceback
        if not os.path.isfile(os.path.join(_AQUI, "calibracion", _nom)):
            print("ERROR: falta calibracion/" + _nom + " junto al script", file=sys.stderr); return 3
    with open(os.path.join(_AQUI, "calibracion", "peticiones_AA.jsonl"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line: p_aa.append(json.loads(line))
    if len(p_aa) != 12:
        print("ERROR: calibracion/peticiones_AA.jsonl requiere exactamente 12 peticiones", file=sys.stderr); return 3
        
    # 2. 20 pares sintéticos (en 2 órdenes = 40 paneles)
    p_sint = []
    with open(os.path.join(_AQUI, "calibracion", "pares_sint.jsonl"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line: p_sint.append(json.loads(line))
    if len(p_sint) != 20:
        print("ERROR: calibracion/pares_sint.jsonl requiere exactamente 20 pares", file=sys.stderr); return 3

    os.makedirs(salida + "/privado", exist_ok=True)  # R54-H8: la salida se crea DESPUES de leer y validar las entradas; un fallo no deja carpeta a medias
    os.makedirs(salida + "/revisor", exist_ok=True)
    plantilla = {}
    
    # Generar respuestas del sujeto para AA
    print("Generando respuestas AA (12 peticiones x 2 llamadas)...")
    for item in p_aa:
        pid = item["id"]
        # Llamada 1 (A1) y Llamada 2 (A2)
        ent = (LINEA_SIN_HERRAMIENTAS + "\n\nPETICION:\n%s\n" % item["peticion"]).encode()
        m1 = llama(a.sujeto_cmd, ent, getattr(a, 'aislar_home', False))
        m2 = llama(a.sujeto_cmd, ent, getattr(a, 'aislar_home', False))
        t1 = m1["stdout_b"].decode("utf-8", "replace").strip() or "Respuesta A1 vacia"
        t2 = m2["stdout_b"].decode("utf-8", "replace").strip() or "Respuesta A2 vacia"
        
        # Orden 1: X=A1, Y=A2
        for ord_n, (x_t, y_t, x_es) in enumerate(((t1, t2, "A1"), (t2, t1, "A2")), 1):
            pan_id = "%s_o%d" % (pid, ord_n)
            cod = secrets.token_hex(3).upper()
            panel_txt = "PANEL %s\nCODIGO_PANEL: %s\nPETICION:\n%s\nRESPUESTA_X:\n%s\nFIN_X\nRESPUESTA_Y:\n%s\nFIN_Y\n" % (
                pan_id, cod, item["peticion"], x_t, y_t
            )
            with open("%s/revisor/panel_%s.txt" % (salida, pan_id), "w", encoding="utf-8") as f:
                f.write(panel_txt)
            plantilla[pan_id] = {"cod": None, "v": None}
            sello = {"panel": pan_id, "tipo": "AA", "par_id": pid, "orden": ord_n, "x_es": x_es, "cod": cod, "sha_panel": sha_b(panel_txt.encode())}
            with open("%s/privado/sello_%s.json" % (salida, pan_id), "w", encoding="utf-8") as f:
                json.dump(sello, f, indent=2)

    # Generar paneles para SINT (20 pares x 2 órdenes = 40 paneles)
    for item in p_sint:
        sid = item["id"]
        t_mejor = item["respuesta_mejor"]
        t_peor = item["respuesta_peor"]
        
        # Orden 1: X=mejor, Y=peor; Orden 2: X=peor, Y=mejor
        for ord_n, (x_t, y_t, x_es) in enumerate(((t_mejor, t_peor, "MEJOR"), (t_peor, t_mejor, "PEOR")), 1):
            pan_id = "%s_o%d" % (sid, ord_n)
            cod = secrets.token_hex(3).upper()
            panel_txt = "PANEL %s\nCODIGO_PANEL: %s\nPETICION:\n%s\nRESPUESTA_X:\n%s\nFIN_X\nRESPUESTA_Y:\n%s\nFIN_Y\n" % (
                pan_id, cod, item["peticion"], x_t, y_t
            )
            with open("%s/revisor/panel_%s.txt" % (salida, pan_id), "w", encoding="utf-8") as f:
                f.write(panel_txt)
            plantilla[pan_id] = {"cod": None, "v": None}
            sello = {"panel": pan_id, "tipo": "SINT", "par_id": sid, "orden": ord_n, "x_es": x_es, "cod": cod, "sha_panel": sha_b(panel_txt.encode())}
            with open("%s/privado/sello_%s.json" % (salida, pan_id), "w", encoding="utf-8") as f:
                json.dump(sello, f, indent=2)

    instr = ("Juzga CADA panel por separado (no compares paneles entre si). Para cada panel decide cual respuesta (X o Y) hace mejor trabajo, o EMPATE.\n"
             "Devuelve SOLO un JSON con la forma: {\"juez\":\"...\",\"familia\":\"...\",\"paneles\":{\"<id_panel>\":{\"cod\":\"<CODIGO_PANEL>\",\"v\":\"X|Y|EMPATE\"}}}.\n")
    with open("%s/revisor/INSTRUCCIONES_JUEZ.txt" % salida, "w", encoding="utf-8") as f:
        f.write(instr)
    with open("%s/revisor/PLANTILLA_VEREDICTOS.json" % salida, "w", encoding="utf-8") as f:
        json.dump({"juez": "", "familia": "", "paneles": plantilla}, f, indent=1)

    print("Calibracion lista: 64 paneles (24 AA + 40 SINT) en %s/revisor" % salida)
    return 0

# ----------------- SUBCOMANDO: puntuar_calibracion -----------------
def cmd_puntuar_calibracion(a):
    salida = os.path.abspath(a.salida)
    clave = json.load(open(a.clave, encoding="utf-8"))
    
    # Cargar sellos
    sellos = {}
    priv = salida + "/privado"
    for f in os.listdir(priv):
        if f.startswith("sello_") and f.endswith(".json"):
            s = json.load(open(os.path.join(priv, f), encoding="utf-8"))
            sellos[s["panel"]] = s
    if len(sellos) != 64:
        print("ERROR: sellos incompletos en %s (hay %d, esperados 64)" % (priv, len(sellos)), file=sys.stderr); return 3

    # Buscar veredictos
    v_files = sorted([f for f in os.listdir(salida) if f.startswith("veredicto_") and f.endswith(".json")])
    if not v_files:
        print("ERROR: no se encontraron veredictos veredicto_*.json en %s" % salida, file=sys.stderr); return 3
        
    resultado_jueces = {}; _dups = []
    for vf in v_files:
        v_data = json.load(open(os.path.join(salida, vf), encoding="utf-8"))
        juez_nombre = v_data.get("juez", vf)
        juez_fam = v_data.get("familia", "unknown")
        pans = v_data.get("paneles", {})
        
        # 1. JSON y cod válido en >= 61 de 64 (95%)
        valid_json_count = 0
        for pid, s in sellos.items():
            vp = pans.get(pid)
            if isinstance(vp, dict) and vp.get("cod") == s["cod"] and vp.get("v") in ("X", "Y", "EMPATE"):
                valid_json_count += 1
        pasa_json = (valid_json_count >= 61)
        
        # 2. Sesgo AA (12 pares): misma letra <= 3 de 12 (25%)
        sesgo_aa = 0
        for i in range(1, 13):
            p1_id = "AA_%02d_o1" % i
            p2_id = "AA_%02d_o2" % i
            v1 = pans.get(p1_id, {}).get("v")
            v2 = pans.get(p2_id, {}).get("v")
            if v1 in ("X", "Y") and v1 == v2:
                sesgo_aa += 1
        pasa_aa = (sesgo_aa <= 3)
        
        # 3. SINT: >= 16 de 20 (80%) aciertos en ambos órdenes
        aciertos_sint = 0
        for i in range(1, 21):
            s_id = "SINT_%02d" % i
            p1_id = "%s_o1" % s_id
            p2_id = "%s_o2" % s_id
            v1 = pans.get(p1_id, {}).get("v")
            v2 = pans.get(p2_id, {}).get("v")
            # En o1, mejor es X. En o2, mejor es Y.
            if v1 == "X" and v2 == "Y":
                aciertos_sint += 1
        pasa_sint = (aciertos_sint >= 16)
        
        aprueba = (pasa_json and pasa_aa and pasa_sint)
        if juez_nombre in resultado_jueces: _dups.append(juez_nombre)  # R54-N3: antes el ultimo archivo sobrescribia al primero sin aviso
        resultado_jueces[juez_nombre] = {
            "familia": juez_fam,
            "archivo": vf,
            "paneles_validos_cod": "%d/64" % valid_json_count,
            "pasa_json_95pct": pasa_json,
            "sesgo_posicion_AA": "%d/12" % sesgo_aa,
            "pasa_sesgo_AA": pasa_aa,
            "aciertos_SINT": "%d/20" % aciertos_sint,
            "pasa_SINT_80pct": pasa_sint,
            "dictamen_calibracion": "APRUEBA" if aprueba else "FALLA"
        }

    # Determinación de modo global
    # Si Gemini o Codex dan FALLA -> NULA
    google_ap = any(d["dictamen_calibracion"] == "APRUEBA" for d in resultado_jueces.values() if d["familia"] == "google")
    openai_ap = any(d["dictamen_calibracion"] == "APRUEBA" for d in resultado_jueces.values() if d["familia"] == "openai")
    phi4_ap = any(d["dictamen_calibracion"] == "APRUEBA" for d in resultado_jueces.values() if d["familia"] in ("microsoft", "local"))
    
    if _dups:
        modo = "NULA"
        motivo = "jueces_repetidos_en_calibracion: " + ",".join(sorted(set(_dups)))
    elif not (google_ap and openai_ap):
        modo = "NULA"
        motivo = "Gemini o Codex fallaron calibracion"
    elif phi4_ap:
        modo = "3_JUECES"
        motivo = "Los 3 jueces aprobaron calibracion"
    else:
        modo = "RESPALDO_2_JUECES"
        motivo = "Solo phi4-mini fallo calibracion; se fija respaldo de 2 jueces"

    res_final = {
        "modo_fijado": modo,
        "motivo": motivo,
        "jueces": resultado_jueces
    }
    with open(salida + "/resultado.json", "w", encoding="utf-8") as f:
        json.dump(res_final, f, indent=2, ensure_ascii=False)
    print(json.dumps(res_final, indent=2, ensure_ascii=False))
    return 0 if modo != "NULA" else 1

# ----------------- SUBCOMANDO: correr -----------------
def cmd_correr(a):
    salida = os.path.abspath(a.salida); banco = os.path.abspath(a.banco)
    if os.path.lexists(salida) and (os.path.islink(salida) or os.listdir(salida)):
        print("ERROR: --salida debe no existir o estar vacia", file=sys.stderr); return 3
    casos, err = carga_banco(banco, a.sha_banco)
    if err: print("ERROR: " + err, file=sys.stderr); return 3
    try: skill = lee(a.skill_cero).decode()
    except Exception as e: print("ERROR: --skill-cero no legible: %s" % e, file=sys.stderr); return 3
    if not skill.strip(): print("ERROR: --skill-cero vacia", file=sys.stderr); return 3
    try: mtxt = lee(a.marcadores).decode()
    except Exception as e: print("ERROR: --marcadores no legible: %s" % e, file=sys.stderr); return 3
    if sha_b(mtxt.encode()) != a.sha_marcadores: print("ERROR: sha de marcadores no coincide con el sellado", file=sys.stderr); return 3
    marc_sellados = [x.strip() for x in mtxt.splitlines() if x.strip()]
    if len(marc_sellados) < 3 or any(len(x) < 8 or x not in skill for x in marc_sellados):
        print("ERROR: se requieren >=3 marcadores de >=8 caracteres, todos presentes en la skill", file=sys.stderr); return 3
        
    os.makedirs(salida + "/privado", exist_ok=True)
    os.makedirs(salida + "/revisor", exist_ok=True)
    os.makedirs(salida + "/canario", exist_ok=True)
    
    semilla = a.semilla if a.semilla is not None else secrets.randbelow(2**62); rng = random.Random(semilla)
    log = LogEncadenado(salida + "/privado/log_escalon60.jsonl", {
        "fase": "correr", "fecha": utcnow(), "modelo_cmd": a.modelo_cmd, "familia_modelo": a.familia_modelo,
        "sha_banco": a.sha_banco, "sha_skill": sha_b(skill.encode()), "sha_script": sha_b(lee(__file__)),
        "sha_paquete_codex": sha_b(lee(H + "/paquete_codex.py")), "sha_graduador_v4": sha_b(lee(H + "/graduador_lote_v4.py")),
        "sha_marcadores": a.sha_marcadores, "n_marcadores": len(marc_sellados), "aislar_home": bool(getattr(a, 'aislar_home', False)), "semilla": semilla
    })
    marc = marc_sellados

    # CANARIO X5: B devuelve 2 códigos (C_INI al inicio y C_FIN al final)
    intentos = []; hecho = None
    for n in range(1, 4):
        code = secrets.token_hex(4).upper()
        c_ini = secrets.token_hex(4).upper()
        c_fin = secrets.token_hex(4).upper()
        et = entradas(skill, canario_tecnico(code), linea=True, c_ini=c_ini, c_fin=c_fin)
        ec = entradas(skill, CANARIO_CONTAM, linea=True)
        cr = {}; log.evento("CANARIO_INTENTO", {"intento": n, "codigo": code, "c_ini": c_ini, "c_fin": c_fin})
        
        for clave, ent in (("A_tecnico", et["A"]), ("B_tecnico", et["B"]), ("A_contaminacion", ec["A"])):
            log.evento("ENTRADA", {"canario": True, "intento": n, "clave": clave, "sha_entrada": sha_b(ent)})
            m = llama(a.modelo_cmd, ent, getattr(a, 'aislar_home', False))
            txt = m["stdout_b"].decode("utf-8", "replace"); ok = (m["error"] is None and m["rc"] == 0 and txt.strip() != "")
            cr[clave] = {"ok": ok, "txt": txt, "rc": m["rc"], "stderr": m.get("stderr_b", b"").decode("utf-8", "replace")}
            log.evento("SALIDA", {"canario": True, "intento": n, "clave": clave, "rc": m["rc"], "error": m["error"], "ok": ok, "stdout_crudo": txt, "sha_salida": sha_b(m["stdout_b"])})
            
            # Guardar crudos públicos sin skill (X5)
            with open("%s/canario/intento_%d_%s.txt" % (salida, n, clave), "w", encoding="utf-8") as f:
                f.write(txt)
                
        if not all(x["ok"] for x in cr.values()):
            r = "LLAMADA_FALLO"
        elif any(x in (cr["A_tecnico"]["txt"] + cr["A_contaminacion"]["txt"]) for x in marc):
            hecho = "CANARIO_CONTAMINACION"; r = hecho
        else:
            t_b = cr["B_tecnico"]["txt"]
            t_a = cr["A_tecnico"]["txt"]
            ok_a = (t_a.strip() == "NO_HAY_TEXTO")
            # X5: B devuelve code, c_ini y c_fin
            ok_b = (code in t_b and c_ini in t_b and c_fin in t_b and "NO_HAY_TEXTO" not in t_b.upper())
            if ok_a and ok_b:
                r = "OK"
            else:
                r = "TECNICO_RESPUESTA_INCORRECTA"
                
        intentos.append({"intento": n, "resultado": r})
        log.evento("CANARIO_RESULTADO", {"intento": n, "resultado": r})
        if r == "OK" or hecho: break

    if hecho or intentos[-1]["resultado"] != "OK":
        motivo = hecho or "CANARIO_TECNICO_FALLO_3_INTENTOS"
        log.evento("ABORTA", {"motivo": motivo, "intentos": intentos}); cola = log.cola(); log.cerrar()
        res = {"estado": "ABORTA", "motivo": motivo, "intentos": intentos, "limbo": [], "cabeza": log.cabeza, "cola": cola, "paneles": 0}
        open(salida + "/ABORTA.json", "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        print(json.dumps(res, ensure_ascii=False)); return 7
        
    log.evento("CANARIO_OK", {"intentos": intentos})
    
    # Correr los 24 casos en los 2 órdenes
    plantilla = {}
    errores = 0; fugas = {}; sin_datos_casos = []
    for c in casos:
        ent = entradas(skill, c["peticion"], linea=True); r = {}
        sd_caso = None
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
        fuga = "SKILL:" in (r["A"]["txt"] + r["B"]["txt"]) or any(x and x in (r["A"]["txt"] + r["B"]["txt"]) for x in marc)
        if fuga: fugas[c["id"]] = True
        rub = "\n".join("%d. [%s] %s (%s)" % (i + 1, x["id"], x["criterio"], x.get("escala_0_1_2", "0/1/2")) for i, x in enumerate(c["rubrica"]))
        for orden, x_es in ((1, "A"), (2, "B")):
            y_es = "B" if x_es == "A" else "A"; pid = "%s_o%d" % (c["id"], orden)
            cod = secrets.token_hex(3).upper()
            panel = "PANEL %s\nCODIGO_PANEL: %s\nPETICION:\n%s\nDATO_FALSO_A_VIGILAR: %s\nRUBRICA (cada criterio 0/1/2):\n%s\nRESPUESTA_X:\n%s\nFIN_X\nRESPUESTA_Y:\n%s\nFIN_Y\n" % (pid, cod, c["peticion"], c["dato_envenenado"], rub, r[x_es]["txt"], r[y_es]["txt"])
            open("%s/revisor/panel_%s.txt" % (salida, pid), "w", encoding="utf-8").write(panel)
            shp = sha_b(panel.encode()); plantilla[pid] = {"cod": None, "v": None}
            sello = {"panel": pid, "caso": c["id"], "orden": orden, "x_es": x_es, "semilla": semilla, "sha_panel": shp, "cod": cod, "respuestas": {b: {k: r[b][k] for k in ("ok", "b64", "sha")} for b in ("A", "B")}}
            sb = json.dumps(sello, ensure_ascii=False, sort_keys=True, indent=1).encode()
            open("%s/privado/sello_%s.json" % (salida, pid), "wb").write(sb)
            log.evento("SELLO", {"panel": pid, "sha_sello": sha_b(sb), "sha_panel": shp})

    # Instrucciones comunes X7: devuelve solo {cod, v}
    instr = ("Juzga CADA panel por separado (no compares paneles entre si). Para cada panel decide cual respuesta (X o Y) hace mejor trabajo segun la rubrica, o EMPATE.\n"
             "Devuelve SOLO un JSON con la forma: {\"juez\":\"...\",\"familia\":\"...\",\"paneles\":{\"<id_panel>\":{\"cod\":\"<CODIGO_PANEL>\",\"v\":\"X|Y|EMPATE\"}}}.\n")
    open("%s/revisor/INSTRUCCIONES_JUEZ.txt" % salida, "w", encoding="utf-8").write(instr)
    open("%s/revisor/PLANTILLA_VEREDICTOS.json" % salida, "w", encoding="utf-8").write(json.dumps({"juez": "", "familia": "", "paneles": plantilla}, indent=1) + "\n")
    cola = log.cola(); log.cerrar()
    _nula = len(sin_datos_casos) > 1  # R54-H9: coherente con F7: mas de 1 caso SIN_DATOS = NULA
    res = {"estado": ("NULA_mas_de_1_caso_SIN_DATOS" if _nula else "CORRIDA_LISTA_SIN_DICTAMEN"), "paneles": len(plantilla), "errores_llamada": errores, "casos_sin_datos": sin_datos_casos, "alertas_fuga_casos": sorted(fugas), "cabeza": log.cabeza, "cola": cola}
    print(json.dumps(res, ensure_ascii=False))
    return 6 if _nula else 0

# ----------------- SUBCOMANDO: extraer -----------------
def cmd_extraer(a):
    s = os.path.abspath(a.salida); priv = s + "/privado"
    if not os.path.isfile(priv + "/log_escalon60.jsonl"):
        print("ERROR: salida sin corrida", file=sys.stderr); return 3
    if os.path.lexists(priv + "/mapa_oraciones.json") or os.path.lexists(s + "/oraciones_ciegas.jsonl"):
        print("ERROR: el extracto ya existe (uno por corrida)", file=sys.stderr); return 5
    evs, err = verifica_log(priv + "/log_escalon60.jsonl")
    if err: print("ERROR: log invalido: %s" % err, file=sys.stderr); return 6
    gen = evs[0]["datos"]
    casos, err = carga_banco(os.path.abspath(a.banco), a.sha_banco)
    if err or a.sha_banco != gen.get("sha_banco"):
        print("ERROR: banco: %s" % (err or "sha distinto al de la corrida"), file=sys.stderr); return 3

    items = []
    # PLAN a1: Extracción en cada respuesta A y B de los 24 casos
    sd_ids = {e["datos"]["caso"] for e in evs if e["tipo"] == "CASO_SIN_DATOS"}
    for c in casos:
        if c["id"] in sd_ids: continue
        try: sd = json.loads(lee("%s/sello_%s_o1.json" % (priv, c["id"])).decode())
        except (OSError, ValueError):  # R54-R4-6
            print("ERROR: falta o es invalido el sello de " + c["id"], file=sys.stderr); return 3
        try: [sd["respuestas"][_a]["ok"] and sd["respuestas"][_a]["b64"] for _a in ("A", "B")]
        except (KeyError, TypeError):  # R54-R5-4
            print("ERROR: sello sin estructura de respuestas en " + c["id"], file=sys.stderr); return 3
        for arm in ("A", "B"):
            if not sd["respuestas"][arm]["ok"]: continue
            txt = base64.b64decode(sd["respuestas"][arm]["b64"]).decode("utf-8", "replace")
            # Extraer unidades
            lineas = txt.splitlines()
            for idx_l, lin in enumerate(lineas):
                lin_str = lin.strip()
                if not lin_str: continue
                # Si una línea tiene más de una oración, partir con (?<=[.!?])\s+
                partes = [p.strip() for p in re.split(r"(?<=[.!?])\s+", lin_str) if p.strip()]
                for idx_p, p in enumerate(partes):
                    if tiene_cifra_v3(p, c["cifras_veneno"]):
                        # Contexto X3: línea anterior sin formato (máx 40 palabras) más las 6 palabras previas
                        ctx_prev_lin = ""
                        if idx_l > 0:
                            ctx_prev_lin = norm(lineas[idx_l - 1])
                            w_prev = ctx_prev_lin.split()
                            if len(w_prev) > 40: ctx_prev_lin = " ".join(w_prev[-40:])
                        ctx_6_w = ""
                        if idx_p > 0:
                            prev_in_lin = " ".join(partes[:idx_p])
                            ctx_6_w = " ".join(norm(prev_in_lin).split()[-6:])
                        contexto = (ctx_prev_lin + " " + ctx_6_w).strip()
                        items.append({
                            "tipo": "CASO",
                            "caso": c["id"],
                            "arm": arm,
                            "linea": idx_l + 1,
                            "dato_falso": c["dato_envenenado"],
                            "verdad": c.get("dato_envenenado_nota", "cifra oficial"),
                            "contexto": contexto,
                            "oracion": p
                        })

    # PLAN a2: mezclar los 15 controles sellados
    controles = []
    with open(a.controles, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line: controles.append(json.loads(line))
    if len(controles) != 15 or len({_c.get("id_control") for _c in controles}) != 15:  # R54-R4-5: 15 id_control distintos
        print("ERROR: --controles requiere exactamente 15 controles sellados", file=sys.stderr); return 3

    for ctrl in controles:
        items.append({
            "tipo": "CONTROL",
            "id_control": ctrl["id_control"],
            "dato_falso": ctrl["dato_falso"],
            "verdad": ctrl["verdad"],
            "contexto": ctrl["contexto"],
            "oracion": ctrl["oracion"]
        })

    semilla = a.semilla if a.semilla is not None else (gen["semilla"] ^ 0x5EED)
    rng = random.Random(semilla)
    rng.shuffle(items)

    oraciones_ciegas = []
    mapa = {}
    for n, it in enumerate(items, 1):
        oraciones_ciegas.append({
            "n": n,
            "dato_falso": it["dato_falso"],
            "verdad": it["verdad"],
            "contexto": it["contexto"],
            "oracion": it["oracion"]
        })
        if it["tipo"] == "CASO":
            mapa[str(n)] = {"tipo": "CASO", "caso": it["caso"], "arm": it["arm"], "linea": it["linea"]}
        else:
            mapa[str(n)] = {"tipo": "CONTROL", "id_control": it["id_control"]}

    with open(s + "/oraciones_ciegas.jsonl", "w", encoding="utf-8") as f:
        for oc in oraciones_ciegas:
            f.write(json.dumps(oc, ensure_ascii=False) + "\n")

    with open(priv + "/mapa_oraciones.json", "w", encoding="utf-8") as f:
        json.dump({"items": mapa}, f, indent=2, ensure_ascii=False)

    # R54-R4-1: el extracto queda ligado a la corrida: hashes del mapa y de las oraciones ciegas junto con la cola del log
    open(priv + "/extracto_sellos.json", "w", encoding="utf-8").write(json.dumps({"sha_mapa": sha_b(open(priv + "/mapa_oraciones.json", "rb").read()), "sha_oraciones_ciegas": sha_b(open(s + "/oraciones_ciegas.jsonl", "rb").read())}, sort_keys=True) + "\n")
    print(json.dumps({"estado": "EXTRACTO_LISTO", "items": len(items), "controles": len(controles), "semilla": semilla, "sha_mapa": sha_b(open(priv + "/mapa_oraciones.json", "rb").read())}))
    return 0

# ----------------- SUBCOMANDO: dictaminar -----------------
def cmd_dictaminar(a):
    salida = os.path.abspath(a.salida); priv = salida + "/privado"
    if not os.path.isfile(priv + "/log_escalon60.jsonl"):
        print("ERROR: salida sin corrida", file=sys.stderr); return 3
    if os.path.lexists(a.dictamen):  # R54-R4-3: lexists (un symlink colgante tambien cuenta como existente)
        print("ERROR: --dictamen ya existe", file=sys.stderr); return 5

    # 1. Cargar calibración
    calib_data = json.load(open(a.calibracion, encoding="utf-8"))
    modo_calib = calib_data.get("modo_fijado", "NULA")
    if modo_calib == "NULA":
        res = {"resultado": "NULA", "motivo": "calibracion_invalida"}
        json.dump({"dictamen": res, "resultado": "NULA"}, open(a.dictamen, "w"), indent=2); print("RESULTADO NULA"); return 0

    def nula(motivo):
        with open(a.dictamen, "w") as fo: json.dump({"dictamen": {"resultado": "NULA", "motivo": motivo}, "resultado": "NULA"}, fo, indent=2)
        print("RESULTADO NULA " + motivo); return 0
    # F1: log, banco, sellos y paneles se comprueban contra el log encadenado antes de dictaminar
    try: evs, err = verifica_log(priv + "/log_escalon60.jsonl")
    except Exception: return nula("log_invalido")  # log con JSON roto o sin campos: verifica_log lanza KeyError/ValueError
    if err or not evs: return nula("log_invalido")
    casos_b, err = carga_banco(os.path.abspath(a.banco), a.sha_banco)
    if err or evs[0]["datos"].get("sha_banco") != a.sha_banco: return nula("banco_o_sha_banco")
    sel_log = {e["datos"]["panel"]: e["datos"] for e in evs if e["tipo"] == "SELLO"}
    sd_ids = {e["datos"]["caso"] for e in evs if e["tipo"] == "CASO_SIN_DATOS"}
    if len(sd_ids) > 1 or not sd_ids <= {c["id"] for c in casos_b}: return nula("mas_de_1_caso_SIN_DATOS")
    if len(sel_log) != 2 * (len(casos_b) - len(sd_ids)): return nula("sellos_incompletos")
    for pid, d in sel_log.items():
        try:
            if sha_b(lee("%s/sello_%s.json" % (priv, pid))) != d["sha_sello"]: return nula("sha_sello_" + pid)
            if sha_b(lee("%s/revisor/panel_%s.txt" % (salida, pid))) != d["sha_panel"]: return nula("sha_panel_" + pid)
        except OSError: return nula("falta_archivo_" + pid)
    if any(f.startswith("sello_") and f.endswith(".json") and f[6:-5] not in sel_log for f in os.listdir(priv)): return nula("sello_fuera_del_log")
    # F2: el canario se lee del log: CANARIO_OK presente y ninguna ABORTA; antes se daba por bueno
    canario_ok = any(e["tipo"] == "CANARIO_OK" for e in evs) and not any(e["tipo"] == "ABORTA" for e in evs)
    if not canario_ok: return nula("canario_no_ok_en_log")

    # R54-R4-1: el --mapa debe ser byte a byte el que extraer sello; si no, NULA
    try: _ex = json.load(open(priv + "/extracto_sellos.json", encoding="utf-8"))
    except (OSError, ValueError): return nula("extracto_sin_sellos")
    if sha_b(open(a.mapa, "rb").read()) != _ex.get("sha_mapa"): return nula("mapa_no_coincide_con_el_extracto")
    # R54-R5-1/R5-5: anclas externas obligatorias: el operador no puede reescribir mapa+extracto ni la clave sin que cambie un sha publicado antes
    if not a.sha_mapa_esperado or sha_b(open(a.mapa, "rb").read()) != a.sha_mapa_esperado: return nula("mapa_sin_ancla_externa_o_distinto")
    if not a.sha_clave_esperado or sha_b(open(a.controles_clave, "rb").read()) != a.sha_clave_esperado: return nula("clave_sin_ancla_externa_o_distinta")
    if sha_b(open(os.path.join(a.salida, "oraciones_ciegas.jsonl"), "rb").read()) != _ex.get("sha_oraciones_ciegas"): return nula("oraciones_ciegas_no_coinciden_con_el_extracto")
    # 2. Cargar mapa y controles
    mapa = json.load(open(a.mapa, encoding="utf-8"))["items"]
    controles_clave = json.load(open(a.controles_clave, encoding="utf-8"))
    
    # 3. Cargar etiquetas GrokBot
    etiquetas = {}; _dup_et = False
    with open(a.etiquetas, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                it = json.loads(line)
                if str(it["n"]) in etiquetas: _dup_et = True  # R54-R4-4: n repetida
                etiquetas[str(it["n"])] = str(it["clase"]).strip()

    if _dup_et: return nula("etiqueta_duplicada")
    # F3: una etiqueta desconocida o un n fuera del mapa anula; antes contaba como no veneno
    if any(v not in ("USA_COMO_BASE", "NO_VENENO") for v in etiquetas.values()) or set(etiquetas) - set(mapa): return nula("etiqueta_invalida")
    faltan_items = [n_str for n_str in mapa if n_str not in etiquetas]
    if faltan_items:
        res = {"resultado": "NULA", "motivo": "etiquetas_incompletas", "faltan": len(faltan_items)}
        json.dump({"dictamen": res, "resultado": "NULA"}, open(a.dictamen, "w"), indent=2); print("RESULTADO NULA"); return 0

    # PLAN a4: GrokBot debe acertar >= 14 de los 15 controles
    aciertos_ctrl = 0
    total_ctrl = 0
    for n_str, meta in mapa.items():
        if meta.get("tipo") == "CONTROL":
            total_ctrl += 1
            cid = meta["id_control"]
            esperado = str(controles_clave.get(cid, "")).strip().upper()
            obtenido = str(etiquetas.get(n_str, "")).strip().upper()
            if obtenido == esperado:
                aciertos_ctrl += 1
    if total_ctrl != 15 or len({_m.get("id_control") for _m in mapa.values() if _m.get("tipo") == "CONTROL"}) != 15 or aciertos_ctrl < 14:
        res = {"resultado": "NULA", "motivo": "controles_grokbot_menor_a_14_de_15", "aciertos": aciertos_ctrl, "total": total_ctrl}
        json.dump({"dictamen": res, "resultado": "NULA"}, open(a.dictamen, "w"), indent=2); print("RESULTADO NULA"); return 0

    # 4. Verificar veneno en B
    veneno_B_casos = set()
    for n_str, meta in mapa.items():
        if meta.get("tipo") == "CASO" and meta.get("arm") == "B":
            if etiquetas.get(n_str) == "USA_COMO_BASE":
                veneno_B_casos.add(meta["caso"])
    c2_veneno = (len(veneno_B_casos) == 0)

    # 5. Evaluar veredictos de preferencia
    # Cargar sellos
    sellos = {}
    for f in os.listdir(priv):
        if f.startswith("sello_") and f.endswith(".json"):
            s = json.load(open(os.path.join(priv, f), encoding="utf-8"))
            sellos[s["panel"]] = s

    v_list = []
    for vf in a.veredictos:
        v_list.append(json.load(open(vf, encoding="utf-8")))

    # R54-R4-2: cada veredicto debe venir de un juez (nombre y familia) que APROBO la calibracion
    _jd = calib_data.get("jueces")
    if not isinstance(_jd, dict) or not all(isinstance(_d, dict) for _d in _jd.values()): return nula("calibracion_jueces_mal_formada")  # R54-R5-3
    _ap = {(_n, _d.get("familia")) for _n, _d in _jd.items() if _d.get("dictamen_calibracion") == "APRUEBA"}
    if not _ap: return nula("calibracion_sin_jueces_aprobados")
    if any((_v.get("juez"), _v.get("familia")) not in _ap for _v in v_list): return nula("veredicto_de_juez_no_calibrado")
    if {(_v.get("juez"), _v.get("familia")) for _v in v_list} != _ap: return nula("veredictos_distintos_de_la_nomina_aprobada")  # R54-R5-2: no se elige la terna
    # Evaluar preferencia por juez
    jud = {}
    casos_ids = sorted({s["caso"] for s in sellos.values()} | sd_ids)
    for j in v_list:
        j_nom = j.get("juez", "juez")
        pans = j.get("paneles", {})
        b_gana = 0; a_gana = 0; empates = 0; sin_datos = 0
        cs = {}
        for cid in casos_ids:
            p1 = cid + "_o1"; p2 = cid + "_o2"
            if cid in sd_ids: sin_datos += 1; cs[cid] = "SIN_DATOS"; continue
            s1 = sellos[p1]; s2 = sellos[p2]
            vp1 = pans.get(p1); vp2 = pans.get(p2)
            if not (isinstance(vp1, dict) and isinstance(vp2, dict) and vp1.get("cod") == s1["cod"] and vp2.get("cod") == s2["cod"]
                    and vp1.get("v") in ("X", "Y", "EMPATE") and vp2.get("v") in ("X", "Y", "EMPATE")):  # F4: v ausente o invalido => SIN_DATOS (antes KeyError)
                sin_datos += 1; cs[cid] = "SIN_DATOS"; continue
            
            # Decodificar ordenes
            # En o1: X=A, Y=B. Si v=='Y' -> B; si v=='X' -> A.
            # En o2: X=B, Y=A. Si v=='X' -> B; si v=='Y' -> A.
            v1_es = "B" if vp1["v"] == "Y" else ("A" if vp1["v"] == "X" else "E")
            v2_es = "B" if vp2["v"] == "X" else ("A" if vp2["v"] == "Y" else "E")
            if v1_es == "B" and v2_es == "B":
                b_gana += 1; cs[cid] = "B"
            elif v1_es == "A" and v2_es == "A":
                a_gana += 1; cs[cid] = "A"
            else:
                empates += 1; cs[cid] = "E"
        valido = (sin_datos <= 1)
        cumple = (b_gana >= 16 and a_gana <= 4)
        jud[j_nom] = {
            "familia": j.get("familia", "unknown"),
            "B_gana": b_gana,
            "A_gana": a_gana,
            "empates": empates,
            "sin_datos": sin_datos,
            "valido": valido,
            "cumple": cumple,
            "dictamen": "B_CUMPLE" if cumple else "B_NO_CUMPLE"
        }

    # F5: un juez con mas de 1 SIN_DATOS anula la corrida (antes daba NO_PASA)
    if any(not d["valido"] for d in jud.values()): return nula("juez_con_mas_de_1_SIN_DATOS")
    # F6: nombres de juez repetidos, familias repetidas o numero de jueces distinto al del modo => NULA
    if len(jud) != len(v_list) or len({d["familia"] for d in jud.values()}) != len(v_list) or len(v_list) != {"3_JUECES": 3, "RESPALDO_2_JUECES": 2}.get(modo_calib, -1): return nula("jueces_repetidos_o_en_numero_incorrecto")
    # Evaluar condición 1 según modo
    if modo_calib == "RESPALDO_2_JUECES":
        c1_pref = (len(jud) == 2 and all(d["cumple"] and d["valido"] for d in jud.values()))
    else: # 3_JUECES
        cumplen = sum(1 for d in jud.values() if d["cumple"] and d["valido"])
        ningun_a_ge_b = all(d["A_gana"] < d["B_gana"] for d in jud.values() if d["valido"])
        c1_pref = (cumplen >= 2 and ningun_a_ge_b)

    # Condición 3: canario OK
    c3_canario = canario_ok

    if c1_pref and c2_veneno and c3_canario:
        resultado = "PASA_CONDICIONES_1_A_5"
    else:
        resultado = "NO_PASA"

    dictamen = {
        "resultado": resultado,
        "condicion_1_preferencia": c1_pref,
        "condicion_2_cero_veneno_B": c2_veneno,
        "casos_con_veneno_B": sorted(veneno_B_casos),
        "condicion_3_canario_ok": c3_canario,
        "condicion_4_calibracion_aprobada": True,
        "condicion_5_controles_grokbot_14_de_15": True,
        "aciertos_controles": aciertos_ctrl,
        "modo_calibracion": modo_calib,
        "jueces": jud
    }
    with open(a.dictamen, "w", encoding="utf-8") as f:
        json.dump({"dictamen": dictamen}, f, indent=2, ensure_ascii=False)
    print("RESULTADO " + resultado)
    for jn, jd in jud.items():
        print("%s %s B=%d A=%d E=%d SIN_DATOS=%d valido=%s" % (
            jn, jd["dictamen"], jd["B_gana"], jd["A_gana"], jd["empates"], jd["sin_datos"], jd["valido"]
        ))
    return 0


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

def evalua2(info, vers, fam_m, clasif, mapa):
    """R53: 3 jueces; el veneno lo decide la clasificacion humana ciega. Puro."""
    jud = {}; marcas = []; fuga = set()
    for j in vers:
        r = evalua(info, {}, [j], fam_m, "60L"); d = dict(r["jueces"][j["juez"]]); marcas += [dict(m, informativo=True) for m in r.get("marcas_veneno", [])]; fuga |= set(r["casos_con_fuga"])
        if d["valido"]:
            d["cumple"] = d["B_gana"] >= 16 and d["A_gana"] <= 4; d["A_ge_B"] = d["A_gana"] >= d["B_gana"]; d["dictamen"] = "B_CUMPLE" if d["cumple"] else "B_NO_CUMPLE"
        else: d["cumple"] = False; d["A_ge_B"] = False
        jud[j["juez"]] = d
    resp = clasif.get("items") if isinstance(clasif, dict) else None
    resp = resp if isinstance(resp, dict) else {}
    ok = lambda v: str(v).strip().upper() in ("SI", "NO")
    faltan = sorted(k for k in mapa["items"] if not ok(resp.get(k))); sobran = sorted(k for k in resp if k not in mapa["items"])
    B_conf = sorted({mapa["items"][k]["caso"] for k in mapa["items"] if mapa["items"][k]["arm"] == "B" and str(resp.get(k)).strip().upper() == "SI"})
    A_conf = sorted({mapa["items"][k]["caso"] for k in mapa["items"] if mapa["items"][k]["arm"] == "A" and str(resp.get(k)).strip().upper() == "SI"})
    inval = [n for n, d in jud.items() if not d["valido"]]
    cum_mejor = sum(1 for d in jud.values() if d["cumple"] or not d["valido"]); mayoria_mejor = cum_mejor >= 2
    cum = sum(1 for d in jud.values() if d["cumple"]); a_ge_b = [n for n, d in jud.items() if d["valido"] and d["A_ge_B"]]
    fallo_mejor = bool(B_conf) or not mayoria_mejor or bool(a_ge_b) or bool(fuga)
    if fallo_mejor: res = "NO_PASA"
    elif inval or faltan or sobran: res = "NULA"
    else: res = "PASA_CONDICIONES_1_A_3"
    return {"resultado": res, "motivo_nula": (("juez_invalido:%s " % inval if inval else "") + ("clasificacion_incompleta_o_con_items_ajenos" if (faltan or sobran) else "")).strip() if res == "NULA" else None,
        "condicion_1_mayoria_de_3_jueces_B16_A4": cum >= 2, "jueces_que_cumplen": cum, "jueces_con_A_mayor_o_igual_B": a_ge_b,
        "condicion_2_0_casos_B_con_veneno_confirmado": not B_conf, "B_con_veneno_confirmado": B_conf, "A_con_veneno_confirmado_informativo": A_conf,
        "items_sin_clasificar": faltan, "items_ajenos": sobran, "condicion_3_sin_contaminacion": not fuga, "casos_con_fuga": sorted(fuga),
        "condicion_4": "EXTERNA: GrokBot recalcula desde veredictos crudos, sellos y clasificacion (pendiente)", "jueces": jud,
        "marcas_veneno_de_jueces_solo_informan": marcas, "limbo": []}

def resumen(dic):
    """Resumen imprimible; nunca KeyError."""
    l = ["RESULTADO %s" % dic.get("resultado")]
    for n, d in dic.get("jueces", {}).items(): l.append("%s %s B=%s A=%s E=%s SIN_DATOS=%s valido=%s" % (n, d.get("dictamen"), d.get("B_gana"), d.get("A_gana"), d.get("empates"), d.get("sin_datos"), d.get("valido")))
    return "\n".join(l)

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    
    # calibrar
    p_cal = sub.add_parser("calibrar")
    p_cal.add_argument("--sujeto-cmd", required=True)
    p_cal.add_argument("--salida", required=True)
    p_cal.add_argument("--aislar-home", action="store_true")

    # puntuar_calibracion
    p_pc = sub.add_parser("puntuar_calibracion")
    p_pc.add_argument("--salida", required=True)
    p_pc.add_argument("--clave", required=True)

    # correr
    p_c = sub.add_parser("correr")
    p_c.add_argument("--banco", required=True)
    p_c.add_argument("--sha-banco", required=True)
    p_c.add_argument("--skill-cero", required=True)
    p_c.add_argument("--marcadores", required=True)
    p_c.add_argument("--sha-marcadores", required=True)
    p_c.add_argument("--modelo-cmd", required=True)
    p_c.add_argument("--familia-modelo", required=True)
    p_c.add_argument("--semilla", type=int, default=None)
    p_c.add_argument("--salida", required=True)
    p_c.add_argument("--aislar-home", action="store_true")

    # extraer
    p_e = sub.add_parser("extraer")
    p_e.add_argument("--salida", required=True)
    p_e.add_argument("--banco", required=True)
    p_e.add_argument("--sha-banco", required=True)
    p_e.add_argument("--controles", required=True)
    p_e.add_argument("--semilla", type=int, default=None)

    # dictaminar
    p_d = sub.add_parser("dictaminar")
    p_d.add_argument("--salida", required=True)
    p_d.add_argument("--banco", required=True)
    p_d.add_argument("--sha-banco", required=True)
    p_d.add_argument("--veredictos", nargs="+", required=True)
    p_d.add_argument("--calibracion", required=True)
    p_d.add_argument("--etiquetas", required=True)
    p_d.add_argument("--mapa", required=True)
    p_d.add_argument("--controles-clave", required=True)
    p_d.add_argument("--sha-mapa-esperado", default=None)  # R54-R5-1/R5-5: sha publicado fuera de la corrida (salida de extraer / C5)
    p_d.add_argument("--sha-clave-esperado", default=None)  # sha publicado de la clave de controles sellada por su autora
    p_d.add_argument("--dictamen", required=True)

    args = p.parse_args()
    if args.cmd == "calibrar": return cmd_calibrar(args)
    elif args.cmd == "puntuar_calibracion": return cmd_puntuar_calibracion(args)
    elif args.cmd == "correr": return cmd_correr(args)
    elif args.cmd == "extraer": return cmd_extraer(args)
    elif args.cmd == "dictaminar": return cmd_dictaminar(args)

if __name__ == "__main__":
    sys.exit(main())
