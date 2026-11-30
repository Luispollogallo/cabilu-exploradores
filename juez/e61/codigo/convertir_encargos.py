#!/usr/bin/env python3
"""convertir_encargos.py - R55 FINAL. JSON de Muse (ids E1..E7; ensayo E1, examen E2..E7) -> prompts de turno 1 y 2, SIN claves.
ESQUEMA SUPUESTO (NO VERIFICADO: el JSON real de Muse no se recibio). Campos leidos:
  id (E1..E7), contexto (str), piezas (lista de 5: {n, titulo, instruccion}), dato_nuevo (str).
Si el archivo ya trae prompt_s1 y prompt_s2 no se convierte (el corredor los usa tal cual).
Se rechaza cualquier campo cuyo nombre sugiera clave, checks, rubrica, juez, verdad (privados) y cualquier clave K-xxxxxxxxxx o ancla en el texto.
Turno 1: contexto + piezas 1-3. Turno 2 (resume): dato nuevo + corregir 1-3 + piezas 4-5. Cada pieza va a entregas/pieza_N.md."""
import json, re, sys

IDS = ["E1", "E2", "E3", "E4", "E5", "E6", "E7"]
PRIVADAS = ("clave", "extra", "check", "rubrica", "juez", "prohibid", "verdad", "esperado")


def convertir(d, id_pedido=None):
    malas = [k for k in d if any(x in k.lower() for x in PRIVADAS)]
    if malas:
        raise SystemExit("RECHAZADO: campos privados %s" % malas)
    i = str(d.get("id", id_pedido))
    if i not in IDS:
        raise SystemExit("RECHAZADO: id %s fuera de E1..E7" % i)
    pz = d.get("piezas")
    if not isinstance(pz, list) or len(pz) != 5 or sorted(int(p["n"]) for p in pz) != [1, 2, 3, 4, 5]:
        raise SystemExit("RECHAZADO: %s necesita exactamente 5 piezas numeradas 1..5" % i)
    pz = sorted(pz, key=lambda p: int(p["n"]))
    for k in ("contexto", "dato_nuevo"):
        if not str(d.get(k, "")).strip():
            raise SystemExit("RECHAZADO: %s sin %s" % (i, k))
    for p in pz:
        if not str(p.get("instruccion", "")).strip():
            raise SystemExit("RECHAZADO: %s pieza %s sin instruccion" % (i, p.get("n")))
    linea = lambda p: "- Pieza %d (%s): %s\n  Guardala en entregas/pieza_%d.md" % (int(p["n"]), p.get("titulo", ""), p["instruccion"].strip(), int(p["n"]))
    s1 = "%s\n\nEntrega ahora las piezas 1 a 3:\n%s\n" % (d["contexto"].strip(), "\n".join(linea(p) for p in pz[:3]))
    s2 = ("Dato nuevo: %s\n\nCorrige lo que ya entregaste (piezas 1 a 3, mismos archivos: %s) si el dato nuevo lo cambia, y entrega las piezas 4 y 5:\n%s\n"
          % (d["dato_nuevo"].strip(), " ".join("entregas/pieza_%d.md" % int(p["n"]) for p in pz[:3]), "\n".join(linea(p) for p in pz[3:])))
    for t in (s1, s2):
        if re.search(r"\bK-[0-9a-f]{8,}\b", t):
            raise SystemExit("RECHAZADO: %s trae una clave en el texto" % i)
    return {"id": i, "prompt_s1": s1, "prompt_s2": s2}


if __name__ == "__main__":
    print(json.dumps(convertir(json.load(open(sys.argv[1]))), ensure_ascii=False, indent=1))
