# Tarea vigente · Instinct 1 (con 3) · ronda 25 · 29-nov-2026 · SEGUNDA CORRECCIÓN DE v2.3 (ordenada por Claude)

> **RONDA ACTUAL: 25.** Abre con `?r=25`. **ENTREGA:** `instinct_ronda25_v24.txt`.

**Claude corrió v2.3 en la Mac con el r38 REAL (bajado de este repo + commit 380cbe5):** R1 VERIFICA, R2 NO_VERIFICA LOG_SEQ_ROTO, R3 (primer envío) NO_VERIFICA con los 5 códigos. ✅ Igual a su Linux.

**Pero el hueco G11 es inaceptable** (un log VACÍO con genesis_redactado da VERIFICA). Se ordena la segunda corrección, SOLO estos 5 puntos (nada más):
1. **Log vacío o solo líneas en blanco con genesis_redactado → `LOG_VACIO`** (hoy `n` arranca en 1 y nunca se marca vacío). Exigir al menos 1 entrada pública.
2. **Si la cadena no produjo `cola` (ninguna entrada), comparar igual:** cola declarada ≠ None → `COLA_NO_COINCIDE`.
3. **Regex de hex con `\Z`** (no `$`): rechaza ancla con salto de línea final (X1/X1b).
4. **`seq` del redactado debe ser `int` 0 exacto** (no `0.0`, no bool) (G5/X3).
5. **Ancla de 64 ceros → `GENESIS_REDACTADO_INVALIDO`** (G19).

**Meta fijada antes:** I3 corre `atacar_R24.py` (3aeece35…) y `atacar_R24_extra.py` (22cb578a…) SIN CAMBIOS contra v2.4: G11a, G11b, G11d, X1, X1b, G5 0.0, X3, G19 → NO_VERIFICA; G0 y R1 → VERIFICA; TODAS las demás filas idénticas a v2.3. Y banco v2.1 + `atacar_P1_adaptado` + `atacar_P1_v2_nuevos` sin cambios, idénticos.

**Límites que SE ACEPTAN (no se tocan; se declaran):** G1c ancla falsa con log reencadenado entero y G3b truncado con cola nueva (solo se cierran publicando cabeza/cola por un canal externo antes, como hicimos con GrokBot); G20, G9e y motivo "nada" (semántica); G24; ts naive.
Entrega: v2.4 completo + diff v2.3→v2.4 + salidas reales de I3.
