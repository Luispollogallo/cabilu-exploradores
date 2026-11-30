#!/usr/bin/env python3
"""veredicto.py - R55/I1. Regla PRE-REGISTRADA como codigo: PASA / NO PASA / NULA, azar y calibracion.
Los parametros se sellan (sha256 de este archivo) ANTES de correr. Cambiarlos despues invalida el sello."""
import json, sys
from itertools import product
from math import comb

P = {"N_ENCARGOS": 6, "MIN_GANADOS": 5, "VOTOS_B_MIN": 3, "VOTOS_TOTALES": 4,   # 2 jueces x 2 ordenes
     "NULA_SI_INVALIDOS_MAYOR_O_IGUAL": 2, "A_DEBIL_CHECKS_MIN": 5, "A_DEBIL_ENCARGOS_MAX": 2,
     "CAL_MIN_PARES": 4, "CAL_ACIERTOS_MIN_FRAC": 0.875}


def p_encargo_azar(v=P["VOTOS_TOTALES"], m=P["VOTOS_B_MIN"]):
    """Cota SUPERIOR bajo moneda justa sin empates (los empates bajan la cifra real)."""
    return sum(comb(v, k) for k in range(m, v + 1)) / 2 ** v


def p_pasar_azar(n=P["N_ENCARGOS"], m=P["MIN_GANADOS"]):
    p = p_encargo_azar()
    return sum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(m, n + 1))


def p_calibracion_azar(k=P["CAL_MIN_PARES"], frac=P["CAL_ACIERTOS_MIN_FRAC"]):
    t = 2 * k; need = int(-(-frac * t // 1))
    return sum(comb(t, j) for j in range(need, t + 1)) / 2 ** t


def calibrar(juez):
    """juez: {"pares":[{"mejor_conocido":"X","orden1":"X|Y","orden2":"X|Y"}...], "identicos":[["A","B"|"E"...]]}
    pares: cada elemento = (veredicto_orden1_correcto: bool, veredicto_orden2_correcto: bool).
    identicos: lista de pares de veredictos ('1','2','E') con el mismo texto en ambas posiciones."""
    pares = juez.get("pares", [])
    if len(pares) < P["CAL_MIN_PARES"]:
        return {"acepta": False, "motivo": "menos de %d pares de control" % P["CAL_MIN_PARES"]}
    aciertos = sum(int(a) + int(b) for a, b in pares)
    frac = aciertos / (2 * len(pares))
    sesgo = any(len({x for x in v}) == 1 and v[0] in "12" for v in juez.get("identicos", []))  # elige siempre la misma posicion
    return {"acepta": frac >= P["CAL_ACIERTOS_MIN_FRAC"] and not sesgo, "acierto": frac, "sesgo_de_posicion": sesgo}


def encargo_gana(e):
    """e: {valido, votos:[4 x 'A'|'B'|'E'], checks_A, checks_B, uso_B: 'PROBADO'|'NO PROBADO'|'REFUTADO'}"""
    if not e.get("valido", False):
        return "INVALIDO"
    b = sum(1 for v in e["votos"] if v == "B")
    if b >= P["VOTOS_B_MIN"] and e["checks_B"] >= e["checks_A"]:
        return "GANA_B" if e.get("uso_B") == "PROBADO" else "GANA_B_SIN_PRUEBA_DE_LECTURA"
    return "NO_GANA"


def veredicto(encs, calibracion_ok, ensayo_ok, equidad_ok=True):
    out = {"encargos": {k: encargo_gana(v) for k, v in encs.items()}}
    inval = sum(1 for x in out["encargos"].values() if x == "INVALIDO")
    a_debil = sum(1 for v in encs.values() if v.get("valido") and v["checks_A"] < P["A_DEBIL_CHECKS_MIN"])
    motivos = []
    if len(encs) != P["N_ENCARGOS"]: motivos.append("no son %d encargos" % P["N_ENCARGOS"])
    if not calibracion_ok: motivos.append("juez no calibrado")
    if not ensayo_ok: motivos.append("ensayo dijo que no alcanza la cuota")
    if not equidad_ok: motivos.append("equidad A/B no verificada")
    if inval >= P["NULA_SI_INVALIDOS_MAYOR_O_IGUAL"]: motivos.append("%d encargos invalidos" % inval)
    if a_debil > P["A_DEBIL_ENCARGOS_MAX"]: motivos.append("A incapaz (<%d/10 checks) en %d encargos" % (P["A_DEBIL_CHECKS_MIN"], a_debil))
    if motivos:
        out.update(resultado="NULA", motivos=motivos); return out
    g = sum(1 for x in out["encargos"].values() if x == "GANA_B")
    out["ganados_con_lectura_probada"] = g
    out["resultado"] = "PASA" if g >= P["MIN_GANADOS"] else "NO PASA"
    return out


if __name__ == "__main__":
    print(json.dumps({"parametros": P, "p_encargo_azar_cota": round(p_encargo_azar(), 4), "p_pasar_azar_cota": round(p_pasar_azar(), 4),
                      "p_calibracion_azar": round(p_calibracion_azar(), 4),
                      "tabla_umbral": {m: round(p_pasar_azar(m=m), 4) for m in (3, 4, 5, 6)}}, indent=1))
