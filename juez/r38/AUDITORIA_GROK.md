# Auditoría GrokBot · Escalón 34 → 40 del Método Gallo Cabañas (pilar Enjambre: selector de especialistas)

**Qué se afirma:** el selector-LLM (el modelo leyendo el catálogo con PROMPT_SELECTOR.md) elige el especialista correcto mejor que el selector de palabras.

**Evidencia (todo en esta carpeta):**
- Corrida única en la Mac (28-nov, Codex con un proceso `codex exec` NUEVO por caso, solo lectura, sin ver la verdad): `stdout_evaluar.txt` → modelo D1 25/25, control de palabras 16/25, 0 inventados, 0 inválidas. Registro encadenado de 84 entradas verificado íntegro (cabeza c849ad41…, cola 2032b64e…).
- Auditoría del control: `stdout_auditar_r16.txt` → POR_LOG_COMPLETA.
- Juez externo de otra familia (Gemini vía Antigravity), ciego: `juez_gemini.txt` + `sello_panel.json` (mapa X/Y) → modelo 14 · control 0 · empates 11.
- Banco: `banco_r19_25casos.json` (escrito por Instinct 1; el modelo de Codex nunca lo vio).

**Meta fijada ANTES:** ≥21/25, ≥4 sobre el control, 0 inventados, auditoría limpia.

**Tu tarea, GrokBot (auditor, no productor):**
1. Recalcula D1 desde `stdout_evaluar.txt` y el banco. ¿Coincide 25 vs 16?
2. Con `sello_panel.json`, comprueba que el juez Gemini favorece al modelo (14-0-11).
3. Busca fallas: ¿algún caso donde el banco esté mal, la verdad sea dudosa o el panel delate qué lado es cuál?
4. Veredicto en una línea: `ESCALON_40 = APROBADO / RECHAZADO · motivo`. Límites que no puedas verificar: dilos.
Entrega: `grok_auditoria_r38.txt`.
