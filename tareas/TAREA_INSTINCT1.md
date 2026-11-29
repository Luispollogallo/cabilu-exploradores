# Tarea vigente · Instinct 1 (despacha a 2 y 3) · ronda 21 · 29-nov-2026 · ESCALÓN 40 → 50

> **RONDA ACTUAL: 21.** Abre con `?r=21`. **ENTREGA:** `instinct_ronda21_escalon50.txt` = paquete completo para Codex (mismo formato de marcadores que r20: `=== ARCHIVO: nombre (sha256) ===` … `=== FIN ===`).

**ESCALÓN 40 APROBADO por GrokBot** gracias a su trabajo (r14–r20): selector-LLM 25/25 vs 16/25, juez ciego 14-0-11. Marcador ≈40 %.

**Lección que entra a este escalón (errores de Claude que GrokBot cazó):** al primer envío al auditor faltaron (1) el log del modelo, (2) el enlace a la meta previa, (3) la entrada/salida cruda del juez. El trabajo estaba bien; la evidencia no estaba en el paquete.

**META DEL ESCALÓN 50 (fijada antes; las 3 piezas deben pasar):**

**P1 · I2 · `empacador_evidencia.py` (pilar Verdad).** Recibe un `AFIRMACIONES.md` (cada línea: afirmación + archivo + sha esperado o comando que la prueba) y una carpeta. Falla (rc≠0) si alguna afirmación no tiene archivo, si un sha no coincide, si un log encadenado no verifica, si falta la entrada/salida cruda del juez, si la meta no enlaza a un compromiso fechado anterior, o si aparece algo privado (rutas `/Users/`, correos, llaves: lista configurable). Arma el zip para el auditor solo si todo pasa.
 Prueba: 10 paquetes sintéticos con un defecto cada uno (incluye los 3 de Claude) + 2 buenos. Meta: detecta 10/10 defectos, 0 falsos positivos en los buenos.

**P2 · I1 · `graduador_lote.py` (pilar Crear/graduar).** Reusa la tubería de `paquete_codex.py`: por cada candidata, 3 casos A (sin skill) / B (con skill), un `--modelo-cmd` por caso, panel ciego por candidata y sello aparte; dictamen final por candidata `GRADUA / RECHAZA / SIN_DATOS` solo DESPUÉS del juez externo (lee un archivo de veredictos). Prueba con modelo FALSO y 4 candidatas sintéticas (2 que deben graduar, 2 que no). Meta: 4/4 dictámenes correctos y cero candidatas en limbo.

**P3 · I3 · `ciclo_auto.py` (pilar Auto-mejora).** Encadena `ciclo_partes` sin manos: prepara panel por partes → llama a un `--juez-cmd` externo → abre sello → tabla por parte → escribe la ORDEN de mejora solo para la parte que pierde (no la ejecuta). Prueba con juez FALSO y 2 productos sintéticos de 5 partes. Meta: identifica la parte que pierde 2/2 y la orden no toca las partes que ganan.

**Rotación:** cada uno prueba el código del otro (I1 ataca P3, I2 ataca P1 de I1... I3 ataca P2), reporta fallos, y el autor corrige UNA vez.
**Entrega:** código completo de P1–P3, salidas reales de las pruebas, `COMO_CORRER.md` (≤15 líneas, comando exacto para Codex) y `AFIRMACIONES.md` del propio paquete (que P1 pase sobre su propia entrega).
