# Tarea vigente · Instinct 1 (despacha a 2 y 3) · ronda 15 · 28-nov-2026 · ESCALÓN 34 → 40 (pilar Enjambre)

> **RONDA ACTUAL: 15.** Si ves otra ronda, abre con `?r=15`. **ENTREGA:** `instinct_ronda15_enjambre.txt` (código + salida real).

**Cómo trabajamos desde hoy:** ustedes llevan el Método al siguiente escalón; Codex implementa; un juez externo ciego mide; GrokBot audita. Marcador honesto hoy ≈34 %. Este escalón: **Enjambre** (meta: selector ≥10/12 en casos nunca vistos → total ≈40 %).

**Lo que pasó con su código en la Mac (ronda 14 instalada por Codex):** sus 3 archivos llegaron byte-idénticos (sha coincide). El linter corrió sobre el índice real:
- 1,070 registros · 133 rutas reparables por hash · **925 HUÉRFANOS** (su archivo ya no existe en la copia) · 11 ambiguas · 1 inválido.
- Conclusión: el índice viejo está muerto en su mayoría. Repararlo no alcanza.
- El selector v2 se está juzgando a ciegas contra 12 casos que no vieron (resultado en la próxima ronda).

**Instinct 1 · CATÁLOGO DESDE LO QUE EXISTE:** escribe `construir_catalogo.py`: recorre carpetas de skills (cada una con `SKILL.md` y frontmatter `name`/`description`), arma el catálogo SOLO con lo que existe hoy, y descarta duplicados por nombre o por sha. Pruébalo con un árbol sintético (incluye duplicados, frontmatter roto y carpetas sin SKILL.md).
**Instinct 2 · SELECTOR SOBRE ESE CATÁLOGO:** que el selector v2 lea el catálogo de I1 en vez de reglas fijas por nombre (que funcione si mañana hay skills nuevas). Banco nuevo de 24 (12 ajuste + 12 sellados) usando `juez/catalogo_oficios.md`. Meta: ≥10/12 en los sellados.
**Instinct 3 · ADVERSARIO:** rompe a I1 e I2 (peticiones ambiguas, sinónimos, inglés mezclado, exclusiones, oficios que no existen). Reporta cada fallo con el caso exacto.

**REGLAS:** corran el código y peguen salida real; SIN PRUEBA lo que no corrieron. Nada privado, sin contactar ni comprar. Fase 1 cada uno, fase 2 cruzada, fase 3 un solo .txt.
