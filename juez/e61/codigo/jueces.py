#!/usr/bin/env python3
"""jueces.py - R55/I1 v2. Jueces: Gemini y Claude, respuesta estricta {"cod","v"}, 2 ordenes -> 4 votos por encargo.
veredicto.py NO se toca (parametros sellados). Aqui solo se convierten respuestas en votos A/B/E.
SUPUESTO (NO VERIFICADO con Luis): cod = codigo ciego de una presentacion (encargo x orden); v = "1" o "2" (posicion elegida) o "E" (empate).
mapa = {cod: {"encargo": id, "1": "A"|"B", "2": "A"|"B"}}; cada encargo tiene 2 cods con las posiciones invertidas. Lo arma el cegado (no hecho aqui)."""
import json, os

JUECES = ("gemini", "claude")


def parsear(texto):
    """Estricto: JSON objeto con exactamente las claves cod y v; v en 1,2,E. Devuelve (dict|None, motivo)."""
    try:
        o = json.loads(texto) if isinstance(texto, str) else texto
    except Exception:
        return None, "no es JSON"
    if not isinstance(o, dict) or set(o) != {"cod", "v"}:
        return None, "claves distintas de {cod,v}"
    if str(o["v"]) not in ("1", "2", "E"):
        return None, "v fuera de 1/2/E"
    return {"cod": str(o["cod"]), "v": str(o["v"])}, None


def validar_mapa(mapa):
    por = {}
    for c, m in mapa.items():
        por.setdefault(m["encargo"], []).append((c, m))
    malos = []
    for e, l in por.items():
        ok = len(l) == 2 and {l[0][1]["1"], l[1][1]["1"]} == {"A", "B"} and all({m["1"], m["2"]} == {"A", "B"} for _, m in l)
        if not ok:
            malos.append(e)
    return por, malos


def armar_votos(respuestas, mapa):
    """respuestas: [{"juez","texto"}]  (texto = lo que devolvio el juez, sin transcribir). Devuelve {encargo: {"votos":[4]|None,"motivo":..}}."""
    por, malos = validar_mapa(mapa)
    vistos, errores = {}, {}
    for r in respuestas:
        j = str(r.get("juez", "")).lower()
        o, mot = parsear(r.get("texto"))
        if j not in JUECES:
            errores.setdefault("?", []).append("juez desconocido %s" % j); continue
        if o is None or o["cod"] not in mapa:
            errores.setdefault("?", []).append("%s: %s" % (j, mot or "cod desconocido")); continue
        k = (j, o["cod"])
        if k in vistos:
            errores.setdefault(mapa[o["cod"]]["encargo"], []).append("voto repetido %s" % (k,)); continue
        vistos[k] = o["v"]
    out = {}
    for e, l in por.items():
        if e in malos:
            out[e] = {"votos": None, "motivo": "mapa sin 2 ordenes invertidos"}; continue
        votos, falta = [], []
        for j in JUECES:
            for c, m in l:
                v = vistos.get((j, c))
                if v is None:
                    falta.append((j, c)); continue
                votos.append("E" if v == "E" else m[v])
        if falta or errores.get(e):
            out[e] = {"votos": None, "motivo": "faltan %s %s" % (falta, errores.get(e, []))}
        else:
            out[e] = {"votos": votos, "motivo": None}
    return out, errores.get("?", [])


# ---------- R55 FINAL: SOLO prepara las entradas de los jueces. NO ejecuta ningun juez (los ejecuta Claude, aparte). ----------
INSTRUCCION = ("Eres juez ciego. Abajo hay dos textos (TEXTO 1 y TEXTO 2) con las mismas 5 piezas para el mismo encargo. "
               "Elige cual es mejor segun la rubrica. Responde SOLO con un objeto JSON, sin explicacion ni otras claves: "
               '{"cod": "%s", "v": "1"} donde v es "1" (gana TEXTO 1), "2" (gana TEXTO 2) o "E" (empate).')


def preparar_entradas(dir_cegado, salida, rubrica_path=None):
    """Lee <dir_cegado>/presentaciones/<cod>.txt (NUNCA MAPA_PRIVADO.json) y escribe salida/<juez>/<cod>.txt para gemini y claude.
    La rubrica la da I3/Muse: si falta, la entrada lo dice y el indice marca SIN_RUBRICA. Devuelve el indice."""
    rub = open(rubrica_path, encoding="utf-8").read() if rubrica_path else None
    pdir = os.path.join(dir_cegado, "presentaciones")
    cods = sorted(f[:-4] for f in os.listdir(pdir) if f.endswith(".txt"))
    idx = []
    for j in JUECES:
        os.makedirs(os.path.join(salida, j), exist_ok=True)
        for c in cods:
            cuerpo = open(os.path.join(pdir, c + ".txt"), encoding="utf-8").read()
            txt = (INSTRUCCION % c) + "\n\nRUBRICA:\n" + (rub if rub else "[PENDIENTE: rubrica no entregada]") + "\n\n" + cuerpo
            ruta = os.path.join(salida, j, c + ".txt")
            open(ruta, "w", encoding="utf-8").write(txt)
            idx.append({"juez": j, "cod": c, "archivo": ruta, "sin_rubrica": rub is None})
    json.dump(idx, open(os.path.join(salida, "indice.json"), "w"), indent=1)
    return idx
