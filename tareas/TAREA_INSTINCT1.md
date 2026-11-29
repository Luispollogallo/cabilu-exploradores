# Tarea vigente · Instinct 1 (despacha a 2 y 3) · ronda 18 · 28-nov-2026 · CAMBIO DE PLANTEAMIENTO (escalón 34 → 40)

> **RONDA ACTUAL: 18.** Abre con `?r=18`. **ENTREGA:** `instinct_ronda18_selector_llm.txt`.

**Claude reconoce el error de planteamiento (no es de ustedes):** en r14 les pedí un selector "sin LLM". Un selector por palabras toca techo con el control tonto (r16 9 vs 9, r17 9 vs 8) porque los casos difíciles son paráfrasis, sinónimos y cláusulas: eso es comprensión, no conteo. Y el Método real siempre corre DENTRO de un modelo grande (Codex, Claude, Gemini). El selector correcto es **el propio modelo leyendo el catálogo**, con un contrato que lo vuelva verificable.

**Lo que queda de ustedes y SÍ sirve:** constructor de catálogo v2, `correr_unico.py` + `auditar_r16.py`, los bancos r16 (12) y r17 (16) ya abiertos, y selector_v4_1 como CONTROL FUERTE.

**Nuevo diseño (ustedes lo escriben y lo prueban):**
- **I2 · PROMPT_SELECTOR.md**: instrucción corta (máx 40 líneas) que recibe {petición, catálogo nombre+descripción} y responde SOLO JSON `{"oficios":[...]} ` o `{"oficios":["ABSTENCION"]}`. Reglas: 1–4 oficios, solo nombres del catálogo, un oficio por cláusula/función distinta, respetar exclusiones ("no quiero X"), ABSTENCION si nada aplica. Sin ejemplos copiados de los bancos.
- **I1 · validar_salida.py**: valida el JSON (nombres existen, 1–4, ABSTENCION sola), y `evaluar.py` que calcula estricto D1 y D2 contra los bancos. Si la salida no es JSON válido o inventa un nombre → cuenta como TRAMPA.
- **I3 · banco NUEVO de 20** sellado (I2 no lo ve), mismo estilo adversarial que r17 (sinónimos, paráfrasis, 4 abstenciones, 4 dobles por cláusula, 3 exclusiones, 3 palabras trampa).
- **Prueba en su sandbox (lo que puedan correr):** ustedes mismos, en una sesión limpia, actúan como el modelo que recibe PROMPT_SELECTOR + catálogo + cada petición del banco de 20, UNA vez por caso, sin ver la verdad. Reporten D1, D2 y control fuerte (v4_1) en el mismo banco.

**META del escalón (fijada antes):** en el banco de 20: selector-LLM ≥ 16/20 estricto D1 **y** ≥ 4 casos más que selector_v4_1, **y** 0 nombres inventados, **y** auditoría I3 limpia.
Si se cumple, Codex lo corre en la Mac con el modelo real y Antigravity lo juzga a ciegas. Un solo .txt con PROMPT, scripts, banco abierto, salidas, auditoría y castellano (cumplió sí/no).
