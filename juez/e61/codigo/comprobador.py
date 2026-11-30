#!/usr/bin/env python3
"""comprobador.py: prepara el texto para el juez, valida JSON y citas. Supuestos NO VERIFICADOS marcados con [S]: ver SUPUESTOS."""
import json, random, re, unicodedata

SUPUESTOS = [
 "[S propuesto, pendiente de decision del usuario] consistencia+NO: minimo 2 citas verificables (POLITICA). Verificacion es solo mecanica (existen literalmente); que las cifras de verdad choquen es juicio semantico NO VERIFICADO.",
 "[S] ausencia+NO: 'minimo 1 cita'; se exige >=1.",
 "[S] En 'sin cita' (presencia+NO, ausencia+SI) citas presentes = respuesta invalida (la regla dice 'sin cita').",
 "[S propuesto, pendiente de decision del usuario] La cita solo cuenta si su pieza esta en el campo 'piezas' de la pregunta (POLITICA); otra pieza = respuesta invalida.",
 "[S] Limites numericos: una cita que empieza/termina en cifra no puede ser parte de un numero mayor ni perder signo '-' previo ni '%' siguiente (rechazada).",
 "[S] Cita vacia tras normalizar = invalida. Claves JSON repetidas, claves extra y tipos invalidos = JSON roto (reintento).",
 "[S] Ceguera: no garantizada; prepara_con_avisos() avisa si piezas/preguntas contienen palabras de identidad, sin editarlas.",
 "[S] Normalizacion: NFD sin marcas combinantes, comillas tipograficas->', dobles->\", guiones/menos Unicode->-, espacios colapsados, sin minusculas; cifras intactas (separadores , . y % no se tocan).",
]
PIEZAS_N, PREGUNTAS_N = 5, 10
POLITICA = {"consistencia_NO_min_citas": 2, "citas_solo_piezas_listadas": True}   # supuestos propuestos, pendientes de decision del usuario
_COMILLAS = {"\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u2032": "'", "\u00b4": "'", "`": "'",
             "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"', "\u00ab": '"', "\u00bb": '"'}
_GUIONES = {c: "-" for c in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d"}

def normalizar(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = "".join(_COMILLAS.get(c, _GUIONES.get(c, c)) for c in s)
    s = s.replace("**", "").replace("`", "")   # marcas de formato Markdown; cifras intactas (Claude, igual para A y B)
    return re.sub(r"\s+", " ", s).strip()

def instrucciones(politica=None):
    """Instrucciones del juez GENERADAS desde POLITICA, para que lo anunciado coincida con la validacion."""
    pol = dict(POLITICA, **(politica or {}))
    k = pol["consistencia_NO_min_citas"]
    t = ("Eres un evaluador. Abajo hay 5 piezas de texto y 10 preguntas. Responde cada pregunta solo con lo que dicen las piezas. "
         "Devuelve SOLO un arreglo JSON, sin texto extra: [{\"id\": \"...\", \"r\": \"SI\" o \"NO\", \"citas\": [{\"pieza\": n, \"texto\": \"cita literal\"}]}], "
         "exactamente un objeto por cada una de las 10 preguntas, sin repetir ids, siempre con los tres campos (citas puede ser una lista vacia). "
         "Cada cita debe copiarse literal de la pieza indicada, con las cifras exactas y completas (no cortes un numero ni quites su signo o su %%). "
         "Presencia: si respondes SI, cita al menos 1 fragmento; si NO, citas vacias. "
         "Consistencia: si respondes SI, cita fragmentos de al menos 2 piezas distintas; si NO, cita al menos %d fragmentos que muestren la contradiccion. "
         "Ausencia: si respondes NO, cita al menos 1 fragmento que lo muestre; si SI, citas vacias. " % k)
    if pol["citas_solo_piezas_listadas"]:
        t += "Solo cuentan las citas de las piezas listadas en cada pregunta (campo 'Piezas permitidas'); una cita de otra pieza invalida la respuesta."
    else:
        t += "Puedes citar cualquiera de las 5 piezas."
    return t

def preparar_caso(entrega, preguntas, politica=None, semilla=0):
    """Devuelve {"texto","mapa","preguntas_ciegas","avisos"}. Ids de pregunta reemplazados por ids ciegos Q01.. (orden mezclado con semilla);
    'mapa' (ciego->original) es PRIVADO y nunca va en el texto. Entrega y preguntas se escanean y se AVISA si pueden delatar identidad; no se edita nada.
    El texto de piezas/preguntas puede seguir delatando el caso o el brazo: ceguera no garantizada."""
    if sorted(int(k) for k in entrega) != list(range(1, PIEZAS_N + 1)): raise ValueError("se requieren exactamente 5 piezas 1..5")
    if len(preguntas) != PREGUNTAS_N or len({q["id"] for q in preguntas}) != PREGUNTAS_N: raise ValueError("se requieren exactamente 10 preguntas sin repetir")
    ent = {int(k): v for k, v in entrega.items()}
    orden = list(preguntas); random.Random(f"{semilla}|ciego").shuffle(orden)
    mapa, ciegas = {}, []
    for n, q in enumerate(orden, 1):
        b = f"Q{n:02d}"; mapa[b] = q["id"]; ciegas.append(dict(q, id=b))
    partes = [instrucciones(politica), ""]
    for n in range(1, PIEZAS_N + 1): partes += [f"PIEZA {n}:", ent[n], ""]
    partes.append("PREGUNTAS:")
    for q in ciegas:
        partes.append(f"{q['id']} ({q['tipo']}; Piezas permitidas: {', '.join(str(p) for p in sorted(q['piezas']))}): {q['pregunta']}")
    texto = "\n".join(partes)
    contenido = normalizar("\n".join(list(ent.values()) + [q["pregunta"] for q in preguntas])).lower()
    avisos = [w for w in PALABRAS_IDENTIDAD if w in contenido]
    avisos += [f"id original {q['id']} aparece en el contenido" for q in preguntas if q["id"].lower() in contenido]
    return {"texto": texto, "mapa": mapa, "preguntas_ciegas": ciegas, "avisos": avisos}

PALABRAS_IDENTIDAD = ("brazo", "modelo", "metodo", "origen", "gemini", "claude", "agy")

def prepara(entrega, preguntas, politica=None, semilla=0):
    return preparar_caso(entrega, preguntas, politica, semilla)["texto"]

def traducir(evaluacion, mapa):
    """Vuelve de ids ciegos a ids originales."""
    return {mapa[k]: v for k, v in evaluacion.items()}

def _pares(pairs):
    d = {}
    for k, v in pairs:
        if k in d: raise ValueError("clave repetida")
        d[k] = v
    return d

def _const(x): raise ValueError("constante no JSON")

def parsear(texto):
    """Estricto. Devuelve (lista|None, motivo). Falla de forma = JSON roto (se reintenta). No arregla ni transcribe."""
    try: d = json.loads(texto, object_pairs_hook=_pares, parse_constant=_const)
    except Exception: return None, "no es JSON valido o clave repetida"
    if not isinstance(d, list) or len(d) != PREGUNTAS_N: return None, "no es arreglo de 10"
    ids = []
    for r in d:
        if not isinstance(r, dict) or set(r) != {"id", "r", "citas"}: return None, "claves distintas de id,r,citas"
        if not isinstance(r["id"], str) or r["r"] not in ("SI", "NO") or not isinstance(r["citas"], list): return None, "tipos invalidos"
        for c in r["citas"]:
            if not isinstance(c, dict) or set(c) != {"pieza", "texto"} or type(c["pieza"]) is not int or not isinstance(c["texto"], str):
                return None, "cita mal formada"
        ids.append(r["id"])
    if len(set(ids)) != PREGUNTAS_N: return None, "ids repetidos"
    return d, None

def forma_ok(d, preguntas):
    return {r["id"] for r in d} == {q["id"] for q in preguntas}

def _num_ok(c, p):
    """True si alguna aparicion de c en p no corta un numero, ni quita signo - previo ni % siguiente."""
    start = 0
    while True:
        i = p.find(c, start)
        if i < 0: return False
        k = i + len(c); ok = True
        f, l = c[0], c[-1]
        if f.isdigit() or (f in ",." and len(c) > 1 and c[1].isdigit()):
            pv = p[i - 1] if i > 0 else ""
            if pv.isdigit() or (pv in (",", ".") and i >= 2 and p[i - 2].isdigit()) or (pv == "-" and (i == 1 or not p[i - 2].isalnum())): ok = False
        if l.isdigit() or (l in ",." and len(c) > 1 and c[-2].isdigit()):
            nx = p[k] if k < len(p) else ""
            if nx.isdigit() or nx == "%" or (nx in (",", ".") and k + 1 < len(p) and p[k + 1].isdigit()): ok = False
        if ok: return True
        start = i + 1

def evaluar_cita(c, piezas_norm):
    if not isinstance(c, dict) or not isinstance(c.get("texto"), str) or type(c.get("pieza")) is not int: return False
    if c["pieza"] not in piezas_norm: return False
    t = normalizar(c["texto"])
    return bool(t) and _num_ok(t, piezas_norm[c["pieza"]])

def evaluar(d, preguntas, entrega, politica=None):
    """Devuelve {id: {"r","valida","motivo"}}. Invalida = evidencia no valida (sin punto, contada aparte). Falta de punto es otra cosa:
    un NO valido tampoco da punto. 'semantica' marca lo que la comprobacion mecanica NO demuestra."""
    pol = dict(POLITICA, **(politica or {}))
    pn = {int(k): normalizar(v) for k, v in entrega.items()}
    tipo = {q["id"]: q["tipo"] for q in preguntas}; lista = {q["id"]: set(q["piezas"]) for q in preguntas}
    out = {}
    for r in d:
        t, v, cs = tipo[r["id"]], r["r"], r.get("citas", [])
        n, ok, mot, sem = len(cs), True, None, None
        if not all(evaluar_cita(c, pn) for c in cs): ok, mot = False, "cita falsa o mal formada"
        elif pol["citas_solo_piezas_listadas"] and any(c["pieza"] not in lista[r["id"]] for c in cs): ok, mot = False, "pieza no listada en la pregunta"
        elif t == "presencia": ok = (n >= 1) if v == "SI" else (n == 0)
        elif t == "consistencia":
            if v == "SI": ok = len({c["pieza"] for c in cs}) >= 2
            else: ok = n >= pol["consistencia_NO_min_citas"]; sem = "NO VERIFICADO: que las cifras citadas choquen es juicio semantico"
        elif t == "ausencia": ok = (n >= 1) if v == "NO" else (n == 0)
        else: ok, mot = False, "tipo desconocido"
        if not ok and mot is None: mot = "cardinalidad"
        out[r["id"]] = {"r": v, "valida": ok, "motivo": mot, "semantica": sem}
    return out
