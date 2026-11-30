"""combina(). Punto por pregunta solo si Gemini y Claude dan SI valido. Contrato veredicto.py (sha 508e7cd4...): el encargo
usa checks_A, checks_B (0..10), valido, votos (4 votos A/B, flujo distinto de jueces.py) y uso_B. Aqui solo se producen valido/checks;
votos y uso_B NO se producen: FALTA, quedan en None (no se inventan) y encargo_gana NO es llamable hasta que otro flujo los aporte."""
JUECES = ("gemini", "claude")

def combina(eval_por_brazo, ids):
    """eval_por_brazo: {"A": {"gemini": ev|None, "claude": ev|None}, "B": {...}}; ev = salida de comprobador.evaluar; None = caso invalido
    (JSON roto dos veces). Devuelve dict con checks_A, checks_B, valido, acuerdo por pregunta e invalidas aparte."""
    res = {"valido": True, "checks_A": 0, "checks_B": 0, "acuerdo": {"A": {}, "B": {}}, "invalidas": {"A": {}, "B": {}}, "casos_invalidos": []}
    for b in ("A", "B"):
        for j in JUECES:
            if eval_por_brazo[b].get(j) is None: res["valido"] = False; res["casos_invalidos"].append(f"{b}/{j}")
    if not res["valido"]:
        res["checks_A"] = res["checks_B"] = None; return res
    for b in ("A", "B"):
        pts = 0
        for i in ids:
            e = {j: eval_por_brazo[b][j][i] for j in JUECES}
            res["invalidas"][b][i] = [j for j in JUECES if not e[j]["valida"]]
            punto = all(e[j]["valida"] and e[j]["r"] == "SI" for j in JUECES)
            res["acuerdo"][b][i] = {"gemini": e["gemini"]["r"], "claude": e["claude"]["r"], "ambos_validos": not res["invalidas"][b][i],
                                    "coinciden": e["gemini"]["r"] == e["claude"]["r"], "punto": punto}
            pts += punto
        res["checks_" + b] = pts
    return res

def a_encargo(c, votos=None, uso_B=None):
    """Forma de veredicto.encargo_gana. votos/uso_B None = FALTA (no los produce este modulo)."""
    return {"valido": c["valido"], "votos": votos, "checks_A": c["checks_A"], "checks_B": c["checks_B"], "uso_B": uso_B}
