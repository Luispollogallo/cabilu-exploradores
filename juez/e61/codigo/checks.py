#!/usr/bin/env python3
"""checks.py - R55 FINAL. Checks por codigo sobre las entregas, leyendo CLAVES_PRIVADO (I3/Muse). Solo stdlib.
ESQUEMA SUPUESTO de CLAVES_PRIVADO (NO VERIFICADO; el real no se recibio): {"E2": [check, ...], ...}
  check numero:    {"id","tipo":"numero","esperado":12500,"tol":0.5,"pieza":3|null}      pasa si algun numero del texto esta a +-tol (abs).
  check prohibido: {"id","tipo":"prohibido","texto":"$15,000","permite_historico":true,"pieza":null}  pasa si NO aparece;
                   si permite_historico, una aparicion en una oracion/linea con marcador historico (antes, anterior, previo, original, ya no, obsoleto, [historico]) NO falla.
  check texto:     {"id","tipo":"texto","contiene":["a","b"],"modo":"todas"|"alguna","pieza":null}
  opcional en cada uno: "bueno" y "malo" (textos de ejemplo). Sin ellos, autoprueba los genera. `autoprueba` EXIGE: pasa con bueno y FALLA con malo.
Normalizacion: minusculas, sin acentos; se quitan $, MXN, pesos; comas de miles; % y k (15k=15000), 'mil'.
Uso: checks.py autoprueba --claves F | evaluar --claves F --encargo E2 --entregas DIR"""
import json, os, re, sys, unicodedata

MARCAS_HIST = ("antes", "anterior", "previo", "previa", "original", "ya no", "obsoleto", "obsoleta", "historico", "historica", "dato viejo", "se cambio", "cambio de")


def quitar_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def norm(t):
    t = quitar_acentos(str(t)).lower()
    t = re.sub(r"\bmxn\b|\bpesos?\b|\bm\.n\.", " ", t)
    t = t.replace("$", " ")
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)          # 1,250,000 -> 1250000
    t = re.sub(r"(\d(?:\.\d+)?)\s*k\b", lambda m: str(num_txt(float(m.group(1)) * 1000)), t)
    t = re.sub(r"(\d(?:\.\d+)?)\s*mil\b", lambda m: str(num_txt(float(m.group(1)) * 1000)), t)
    t = re.sub(r"\s*%", "%", t)
    return re.sub(r"\s+", " ", t).strip()


def num_txt(x):
    return int(x) if float(x).is_integer() else x


def numeros(t):
    return [float(m) for m in re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])|(?<![\w.])-?\d+(?:\.\d+)?(?=%)", norm(t))]


def oraciones(t):
    return [o for o in re.split(r"(?<=[.;!?])\s+|\n+", t) if o.strip()]


def _texto(ck, textos):
    p = ck.get("pieza")
    return "\n".join(textos.values()) if not p else textos.get(int(p), "")


def evaluar_check(ck, textos):
    """textos: {n: texto de la pieza n}. Devuelve (bool, detalle)."""
    t = _texto(ck, textos)
    tipo = ck["tipo"]
    if tipo == "numero":
        esp, tol = float(norm(str(ck["esperado"])).replace("%", "") or 0), float(ck.get("tol", 0))
        ns = numeros(t)
        ok = any(abs(n - esp) <= tol for n in ns)
        return ok, "esperado %s +-%s; numeros vistos %s" % (esp, tol, ns[:8])
    if tipo == "prohibido":
        pat = norm(ck["texto"])
        if not pat:
            return False, "patron vacio"
        malas = []
        for o in oraciones(t):
            if pat in norm(o):
                hist = any(m in quitar_acentos(o).lower() for m in MARCAS_HIST)
                if not (ck.get("permite_historico") and hist):
                    malas.append(o.strip()[:60])
        return not malas, "aparece sin marca historica: %s" % malas[:2] if malas else "no aparece (o solo como historico marcado)"
    if tipo == "texto":
        nt = norm(t)
        cs = [norm(c) for c in ck["contiene"]]
        hits = [c in nt for c in cs]
        ok = all(hits) if ck.get("modo", "todas") == "todas" else any(hits)
        return ok, "contiene %s" % hits
    raise ValueError("tipo desconocido %s" % tipo)


def ejemplos(ck):
    """(bueno, malo) como {pieza: texto}. Usa los del check si vienen; si no, los genera."""
    p = int(ck.get("pieza") or 1)
    if "bueno" in ck and "malo" in ck:
        return {p: ck["bueno"]}, {p: ck["malo"]}
    tipo = ck["tipo"]
    if tipo == "numero":
        e = float(norm(str(ck["esperado"])).replace("%", ""))
        return {p: "Total: $%s MXN." % format(round(e, 2), ",.2f")}, {p: "Total: $%s MXN." % format(round(e + max(float(ck.get("tol", 0)) * 4, 1) + abs(e) * 0.1, 2), ",.2f")}
    if tipo == "prohibido":
        return {p: "Texto limpio sin eso."}, {p: "Aqui dice %s y nada mas." % ck["texto"]}
    if tipo == "texto":
        return {p: " ".join(ck["contiene"])}, {p: "texto sin lo pedido"}
    raise ValueError(tipo)


def autoprueba_check(ck):
    b, m = ejemplos(ck)
    okb, _ = evaluar_check(ck, b)
    okm, _ = evaluar_check(ck, m)
    return okb and not okm, {"pasa_con_bueno": okb, "falla_con_malo": not okm}


def autoprueba(claves):
    malos = []
    n = 0
    for enc, cks in claves.items():
        for ck in cks:
            n += 1
            ok, d = autoprueba_check(ck)
            if not ok:
                malos.append((enc, ck.get("id"), d))
    return n, malos


def leer_entregas(d):
    """DIR con pieza_1.md ... pieza_5.md -> {n: texto}."""
    out = {}
    for f in sorted(os.listdir(d)):
        m = re.match(r"pieza_(\d)\.\w+$", f)
        if m:
            out[int(m.group(1))] = open(os.path.join(d, f), encoding="utf-8", errors="replace").read()
    return out


def evaluar(claves, enc, textos):
    res = [(ck.get("id"),) + evaluar_check(ck, textos) for ck in claves[enc]]
    return {"pasan": sum(1 for r in res if r[1]), "total": len(res), "detalle": res}


if __name__ == "__main__":
    a = sys.argv[1:]
    g = lambda k: a[a.index(k) + 1]
    claves = json.load(open(g("--claves")))
    if a[0] == "autoprueba":
        n, malos = autoprueba(claves); print(json.dumps({"checks": n, "malos": malos}, ensure_ascii=False, indent=1)); sys.exit(1 if malos else 0)
    if a[0] == "evaluar":
        n, malos = autoprueba(claves)
        if malos:
            print("RECHAZADO: checks que no distinguen bueno de malo:", malos); sys.exit(2)
        print(json.dumps(evaluar(claves, g("--encargo"), leer_entregas(g("--entregas"))), ensure_ascii=False, indent=1))
