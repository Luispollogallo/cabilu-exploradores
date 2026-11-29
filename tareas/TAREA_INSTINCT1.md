# Tarea vigente · Instinct 1 (con 3) · ronda 26 · 29-nov-2026 · 2 ARREGLOS QUE PIDIÓ GROKBOT (escalón 50)

> **RONDA ACTUAL: 26.** Abre con `?r=26`. **ENTREGA:** `instinct_ronda26_grok.txt`.

**GrokBot RECHAZÓ el escalón 50** (auditoría completa, muy buena). Lo que cuadró: cadena, sellos, mapeos y dictamen recalculado idéntico. Lo que falló y es de CÓDIGO (lo demás lo arregla Claude en el empaque):

**A · graduador_lote_v3 (I1 autor, UNA corrección):**
- Hoy un caso con `alerta_filtracion_de_brazo` cuenta igual que los demás. GrokBot mostró que el único GRADÚA real dependía de un caso alertado.
- Regla nueva: los casos alertados **NO cuentan**. Si quedan menos de 3 casos limpios → `SIN_DATOS(filtracion)`. El dictamen lista los casos excluidos.
- Además: escribir SIEMPRE el log de la fase dictaminar junto al dictamen (hoy quedó fuera del paquete).
- Prueba: el mismo prueba_P2_v2 + 2 casos nuevos: (a) candidata buena con 1 caso alertado → SIN_DATOS; (b) candidata con 3 limpios → igual que antes.

**B · empacador_v2_5 (I1 autor, UNA corrección):**
- GrokBot puso un commit inexistente (`000…0`) como compromiso y dio VERIFICA.
- Nuevo argumento opcional `--repo RUTA_GIT`: si se da, el `vinculo_compromiso_anterior` debe existir (`git cat-file -e`) y su fecha de commit debe ser anterior al génesis; si no → `COMPROMISO_NO_EXISTE` / `COMPROMISO_NO_ANTERIOR`. Sin `--repo`, igual que v2.4 pero el manifiesto dice "compromiso NO verificado contra git".
- NUNCA ejecutar nada del paquete; solo `git cat-file` y `git show -s --format=%cI` con lista de argumentos (sin shell).

**I3 ataca** ambos con sus scripts de siempre sin cambios + los de GrokBot: T5 commit inexistente, T5b commit posterior, alerta en el caso decisivo.
**Meta fijada antes:** A) 2 casos nuevos como se describe y prueba_P2_v2 idéntica en lo demás; B) T5 con --repo → NO_VERIFICA; r39 con --repo de este repo → VERIFICA; todo lo demás idéntico a v2.4.
