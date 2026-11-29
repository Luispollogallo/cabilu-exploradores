#!/usr/bin/env python3
"""ciclo_partes.py -- SUSTITUTO NO ORIGINAL v2 (correccion unica tras ataque I1), escrito por I3 (R21 P3) segun el contrato de I1.
NO es el ciclo_partes original (I1 no lo tiene). No afirma integracion con el original.
Contrato: producto/A/parte1..5.txt (actuales) y producto/B/parte1..5.txt (candidatas).
preparar(producto, semilla) -> (texto_panel, sello): X/Y aleatorio por parte con la semilla.
abrir(panel_bytes, sello, veredictos) -> tabla por parte: ganaA / ganaB / empate. Verifica SHA del panel."""
import hashlib, os, random, re
N_PARTES = 5
def sha_b(b): return hashlib.sha256(b).hexdigest()
class ErrorApertura(Exception): pass
_MARC = re.compile(r"^(=== PARTE \d+ ===|--- X ---|--- Y ---)\s*$", re.M)
def _leer(d, i):
    ruta = os.path.join(d, "parte%d.txt" % i)
    try:
        with open(ruta, "r", encoding="utf-8") as f: t = f.read().rstrip("\n")
    except (OSError, UnicodeDecodeError) as e:
        raise ErrorApertura("parte no legible %s: %s" % (ruta, type(e).__name__))
    if _MARC.search(t): raise ErrorApertura("la parte contiene marcadores del panel (%s): se rechaza, no se escapa" % ruta)
    return t
def preparar(producto_dir, semilla):
    rng = random.Random(semilla); trozos = []; mapa = {}
    for i in range(1, N_PARTES + 1):
        a, b = _leer(os.path.join(producto_dir, "A"), i), _leer(os.path.join(producto_dir, "B"), i)
        x_es_a = rng.random() < 0.5
        x, y = (a, b) if x_es_a else (b, a)
        mapa[str(i)] = {"X": "A" if x_es_a else "B", "Y": "B" if x_es_a else "A"}
        trozos.append("=== PARTE %d ===\n--- X ---\n%s\n--- Y ---\n%s\n" % (i, x, y))
    panel = ("PANEL CIEGO. Para cada parte responde X, Y o EMPATE.\n\n" + "\n".join(trozos)).encode("utf-8")
    sello = {"semilla": semilla, "mapa": mapa, "sha_panel": sha_b(panel), "producto": os.path.basename(os.path.abspath(producto_dir)),
             "nota": "SELLO PRIVADO: no se entrega al juez"}
    return panel, sello
def abrir(panel_bytes, sello, veredictos):
    if sha_b(panel_bytes) != sello["sha_panel"]: raise ErrorApertura("SHA del panel no coincide con el sello: panel alterado")
    tabla = {}
    for i in range(1, N_PARTES + 1):
        k = "parte%d" % i
        if k not in veredictos: raise ErrorApertura("falta %s en la respuesta del juez" % k)
        v = veredictos[k]
        if v == "EMPATE": tabla[i] = "empate"; continue
        if v not in ("X", "Y"): raise ErrorApertura("valor invalido en %s: %r" % (k, v))
        tabla[i] = "gana" + sello["mapa"][str(i)][v]
    extra = set(veredictos) - {"parte%d" % i for i in range(1, N_PARTES + 1)}
    if extra: raise ErrorApertura("claves extra del juez: %s" % sorted(extra))
    return tabla
