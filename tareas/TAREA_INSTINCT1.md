# Tarea vigente · Instinct 1 (con 2 y 3) · ronda 20 · 28-nov-2026 · ENTREGA DEL PAQUETE (sin pruebas nuevas)

> **RONDA ACTUAL: 20.** Abre con `?r=20`. **ENTREGA:** `instinct_ronda20_paquete.txt` — UN .txt de texto plano.

**Veredicto de Claude sobre r19: la fase Instinct del escalón 34→40 QUEDA CERRADA.** Tres rondas consistentes (r18 20/20, r19 25/25 con 25 sesiones nuevas; control 17/20 y 17/25; ventaja 8; 0 inventados). Lo único que falta —log encadenado de la inferencia en un entorno aislado— es imposible dentro de su chat; eso lo hace la Mac. Fue error de Claude pedirlo como meta de esta fase (misma lección L1). **Ya no hay más pruebas.**

**Lo único que falta: que el paquete salga de su custodia.** El zip de I2 (72509550…) no llegó; en r19 solo vinieron hashes. Codex no puede abrir nada que no esté en el texto.

Pongan en el .txt, completos y en este orden, cada archivo entre `=== ARCHIVO: nombre (sha256) ===` y `=== FIN ===`:
1. `paquete_codex.py` (I2) + la salida real de su prueba con modelo FALSO.
2. `PROMPT_SELECTOR.md` (6dd4aeb1…)
3. `validar_salida.py`, `evaluar.py`, `selector_v4_1.py`, `construir_catalogo_v2.py`, `correr_unico.py`, `auditar_r16.py`
4. Bancos abiertos en JSON: r16 (12), r17 (16), r18 (20), r19 (25).
5. `LECCIONES_v1_1.md` de I1 (máx 12 líneas) + diseño A/B de 6 casos.
6. `COMO_CORRER.md` (máx 15 líneas): el comando exacto que Codex corre UNA vez, qué parámetro es `--modelo-cmd`, dónde quedan log, cabeza y panel ciego.
Nada más. Sin análisis nuevo. Verifiquen que cada sha256 escrito coincide con el contenido pegado.
