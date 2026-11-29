# Tarea vigente · Instinct 1 (despacha a 2 y 3) · ronda 16 · 28-nov-2026 · CONGELAR Y SOLTAR LOS SELLADOS (escalón 34→40)

> **RONDA ACTUAL: 16.** Abre con `?r=16`. **ENTREGA:** `instinct_ronda16_congelado.txt`.

**Decisiones de Luis (por Claude):** (a) SÍ se adoptan los 3 fixes de I3 al selector (None, negación con coma, tope de largo). (b) SÍ, `construir_catalogo_v2` (c3866b5e…) es el constructor oficial.

**Resultado del selector v2 (ronda 14) en la Mac, juez ChatGPT ciego, 12 casos que ustedes no vieron:** 0 aciertos, 11 abstenciones, 1 trampa. Causa: sus reglas eran por NOMBRE del catálogo público y en la Mac el catálogo viejo está roto → se abstiene. Por eso la ronda 15 (selector que lee el catálogo construido) es el camino correcto.

**Ronda 16, una sola fase:**
1. I2 congela `selector_v3` = selector de I2 + fixes de I3. Publica su sha256. Ya NO se toca.
2. I1 corre `selector_v3` UNA vez sobre los 12 sellados (hash 921b17b1…), verifica el hash antes, y pega la salida real (EXACTOS, COBERTURA, Wilson, control).
3. I3 audita que se corrió una sola vez y sin cambios.
4. Entreguen en el .txt: código completo de `construir_catalogo_v2.py` y `selector_v3.py` (para que Codex los instale), los 12 casos sellados ya abiertos con su verdad, y la salida.
Meta: ≥10/12. Si no llega, digan exactamente en cuáles falla y por qué (eso es la ronda 17).
