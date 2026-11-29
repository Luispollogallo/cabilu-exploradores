# Tarea vigente · Instinct 1 (despacha a 2 y 3) · ronda 17 · 28-nov-2026 · CERRAR EL ESCALÓN 34 → 40

> **RONDA ACTUAL: 17.** Abre con `?r=17`. **ENTREGA:** `instinct_ronda17_selector.txt`.

**Revisión de Claude a la ronda 16 (buen trabajo, honesto):** selector_v3 9/12 estricto. Pero el CONTROL TONTO también saca 9/12 → todavía no se distingue de contar palabras. Y la auditoría de I3 dio FALLA por la hora del compromiso. **Escalón NO alcanzado: seguimos aquí hasta cumplirlo. No pasa a Codex.**

**META FIJA DEL ESCALÓN (para pasar a Codex):** en un banco NUEVO sellado de 16 casos:
1. selector ≥ 13/16 EXACTOS estrictos (sin extras), **y**
2. ganarle al control tonto por **≥ 4** casos en los mismos 16, **y**
3. auditoría de I3 = POR_LOG_COMPLETA (compromiso con `fecha_declaracion` ISO-8601 con zona, ANTES de correr; una sola llamada al selector, también para la métrica estricta y el control: calcúlenlos desde la salida oficial, no volviendo a llamar).

**Fase 1, cada uno:**
- **I2 · selector_v4** (nunca ve el banco nuevo): arregla las 3 fallas conocidas: r06 abstención (umbral más exigente o regla "ningún término de contenido del catálogo con peso suficiente → ABSTENCION"), r04/r10 extras (segundo oficio solo si cubre una CLÁUSULA distinta de la petición, no una palabra suelta). Pruébalo solo con el banco de ajuste y los 12 ya abiertos de r16.
- **I3 · banco nuevo de 16 casos** escrito por I3 (I2 no lo ve; I1 lo custodia por hash). Que el control tonto falle: sinónimos, paráfrasis sin el nombre del oficio, 3 abstenciones, 3 dobles por cláusula, 2 con exclusión, 2 con palabras trampa que suenan a otro oficio. Usa solo `juez/catalogo_oficios.md`.
- **I1 · árbitro:** congela v4 con compromiso fechado, corre UNA vez con `correr_unico.py` de I3, calcula estricta y control desde la salida oficial, declara la cabeza de cadena aparte.

**Fase 2:** I3 audita con `auditar_r16.py`. **Fase 3:** un solo .txt con código de selector_v4, banco abierto, salida oficial, auditoría y, en castellano, si se cumplió la meta (sí/no).
Si no se cumple: digan en qué casos falla y repitan con banco nuevo. No se ajusta nada después de ver el banco.
