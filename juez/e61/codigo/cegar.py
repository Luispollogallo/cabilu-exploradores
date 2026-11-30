#!/usr/bin/env python3
"""cegar.py - R55 FINAL. Cegado de entregas para los jueces. Solo stdlib. No ejecuta modelos.
Por encargo: las MISMAS 5 piezas (pieza_1..5) de A y de B, sin proceso, rutas, marcas del Metodo ni claves; reporta largo;
produce 2 presentaciones (2 ordenes, posiciones invertidas) con codigo ciego y mapa {cod: {encargo,"1","2"}} (compatible con jueces.armar_votos).
SUPUESTO (NO VERIFICADO): las entregas son pieza_N.<ext> en entregas/ de cada brazo. Lo que se quita son LINEAS completas:
 rutas (entregas/, bitacora/, METODO_VIVO, skills/, /abs/ruta, ../, ~/), marcas del Metodo (anclas de config, 'metodo', 'skill'), claves K-xxxxxxxxxx,
 y proceso (lineas que empiezan por 'proceso', 'bitacora', 'como lo hice', 'notas del proceso', 'segui', 'lei ').
Si despues de limpiar queda algo de eso, se ABORTA. Mapa y largos se guardan aparte; los jueces NUNCA reciben el mapa."""
import hashlib, json, os, random, re, sys
import checks as CK

RUTA = re.compile(r"(entregas|bitacora|metodo_vivo|skills)/|(^|\s)/[\w.\-]+/[\w.\-/]+|\.\./|(^|\s)~/|sesiones_codex|codex_home", re.I)
CLAVE = re.compile(r"\bK-[0-9a-f]{8,}\b")
PROCESO = re.compile(r"^\s*[#>*\-\s]*(proceso|bitacora|como lo hice|notas? del proceso|segui|lei\b|aplique el metodo)", re.I)


def marcas(cfg_anclas):
    pats = [re.escape(a) for a in cfg_anclas if a and not a.startswith("COMPLETAR")]
    pats += [r"\bmetodo\b", r"\bskill", r"skill\.md"]
    return re.compile("|".join(pats), re.I)


def limpiar(texto, mk):
    """Devuelve (limpio, [motivos de lineas quitadas])."""
    out, quit = [], []
    for ln in texto.splitlines():
        plano = CK.quitar_acentos(ln)
        mot = ("ruta" if RUTA.search(plano) else "clave" if CLAVE.search(ln) else "marca" if mk.search(plano) else "proceso" if PROCESO.search(plano) else None)
        if mot:
            quit.append(mot)
        else:
            out.append(ln)
    return "\n".join(out).strip() + "\n", quit


def residuo(texto, mk):
    p = CK.quitar_acentos(texto)
    return bool(RUTA.search(p) or CLAVE.search(texto) or mk.search(p) or any(PROCESO.search(l) for l in p.splitlines()))


def cegar_encargo(enc, dir_A, dir_B, mk, semilla, claves_conocidas=()):
    pa, pb = CK.leer_entregas(dir_A), CK.leer_entregas(dir_B)
    if sorted(pa) != [1, 2, 3, 4, 5] or sorted(pb) != [1, 2, 3, 4, 5]:
        raise SystemExit("INVALIDO %s: se necesitan las mismas 5 piezas en A y B (A %s, B %s)" % (enc, sorted(pa), sorted(pb)))
    limpio, quitadas, largo = {}, {}, {}
    for arm, pz in (("A", pa), ("B", pb)):
        limpio[arm] = {}
        quitadas[arm] = {}
        for n in range(1, 6):
            t, q = limpiar(pz[n], mk)
            if residuo(t, mk) or any(k in t for k in claves_conocidas):
                raise SystemExit("ABORTA %s %s pieza %d: queda residuo de ruta/marca/clave/proceso" % (enc, arm, n))
            if not t.strip():
                raise SystemExit("INVALIDO %s %s pieza %d: vacia tras limpiar" % (enc, arm, n))
            limpio[arm][n] = t
            quitadas[arm][n] = len(q)
        largo[arm] = {"palabras": sum(len(t.split()) for t in limpio[arm].values()), "caracteres": sum(len(t) for t in limpio[arm].values()),
                      "lineas_quitadas": sum(quitadas[arm].values())}
    ratio = largo["B"]["palabras"] / max(largo["A"]["palabras"], 1)
    largo["razon_B_sobre_A_palabras"] = round(ratio, 3)
    largo["aviso_largo"] = ratio > 1.3 or ratio < 1 / 1.3   # solo se reporta; no se recorta nada (no se toca el contenido)
    rnd = random.Random(int(hashlib.sha256(("%s|%s" % (semilla, enc)).encode()).hexdigest()[:8], 16))
    primero = rnd.choice("AB")
    ordenes = [(primero, "B" if primero == "A" else "A"), ("B" if primero == "A" else "A", primero)]
    pres, mapa = {}, {}
    for k, (x, y) in enumerate(ordenes, 1):
        cod = "c" + hashlib.sha256(("%s|%s|%d" % (semilla, enc, k)).encode()).hexdigest()[:8]
        cuerpo = ""
        for pos, arm in ((1, x), (2, y)):
            cuerpo += "===== TEXTO %d =====\n" % pos
            for n in range(1, 6):
                cuerpo += "--- Pieza %d ---\n%s\n" % (n, limpio[arm][n])
        pres[cod] = cuerpo
        mapa[cod] = {"encargo": enc, "1": x, "2": y}
    return pres, mapa, largo


def cegar_todo(entregas, salida, cfg_anclas, semilla, claves_conocidas=()):
    """entregas: {encargo: (dir_A, dir_B)}. Escribe salida/presentaciones/<cod>.txt, salida/MAPA_PRIVADO.json, salida/largos.json."""
    mk = marcas(cfg_anclas)
    os.makedirs(os.path.join(salida, "presentaciones"), exist_ok=True)
    mapa_all, largos = {}, {}
    for enc, (da, db) in sorted(entregas.items()):
        pres, mapa, largo = cegar_encargo(enc, da, db, mk, semilla, claves_conocidas)
        for cod, t in pres.items():
            with open(os.path.join(salida, "presentaciones", cod + ".txt"), "w", encoding="utf-8") as f:
                f.write(t)
        mapa_all.update(mapa); largos[enc] = largo
    json.dump(mapa_all, open(os.path.join(salida, "MAPA_PRIVADO.json"), "w"), indent=1)
    json.dump(largos, open(os.path.join(salida, "largos.json"), "w"), indent=1)
    return mapa_all, largos
