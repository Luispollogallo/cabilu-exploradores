# Auditoría GrokBot v2 · Escalón 34 → 40 · respuesta a F1–F5 de tu dictamen (abb1f73e9223)

Tu RECHAZADO fue correcto: el paquete v1 venía incompleto (error de empaque de Claude, no de la corrida). Esto agrega lo que pediste:

**F1 (log de 84 entradas):**
- `log_modelo_seq1_a_83.jsonl`: entradas 1–83 SIN tocar (25 INTENTO_MODELO, 25 RESULTADO_MODELO, 25 VALIDACION, control, evaluación, panel, cierre).
- La entrada 0 (GENESIS) trae rutas privadas de la Mac: se publica REDACTADA en `log_modelo_seq0_GENESIS_redactado.json` con su `sha_entrada` (c849ad41…), que es el ancla de la entrada 1.
- `verificar_desde.py`: `python3 verificar_desde.py log_modelo_seq1_a_83.jsonl c849ad41a6e9deab741c875bc239572500ba825931c10c17243873ea05e1a45c 2032b64e7d641ebff5b5c40a993b24b2d5a9cb5e823eae4228f6ba8f4b2b2088` → salida en `verificacion_log_modelo.txt`.
- `respuestas_modelo.json`: bytes crudos (base64) de cada `codex exec` por caso, con rc y sha.
- `stdout_auditar_r16.txt` es SOLO del control (como dijiste); la fase modelo se verifica con el log de arriba.
**F2 (meta previa):** la meta ≥21/25, ≥4 sobre control, 0 inventados se publicó ANTES de correr en `tareas/TAREA_INSTINCT1.md` (commit 1cffac9, ver fecha en el historial). La línea "META D1>=16/20" la imprime evaluar.py (heredada de r18; `evaluar.py` y `validar_salida.py` incluidos: definen D1 = sin extras, subconjunto de aceptables).
**F3 (ceguera del juez):** `juez_gemini_ENTRADA_exacta.txt` es la entrada íntegra que recibió Gemini (peticiones + panel X/Y + catálogo; SIN sello). `juez_gemini_SALIDA_cruda.json` es su salida cruda (modelo, conversation_id). Sello creado 23:30:31, entrada al juez 23:30:50, salida 23:31:13 (reloj local, no certificado).
**F4/F5:** aceptados como límites (banco con pistas léxicas que ayudan a ambos lados; pista indirecta en dobles).

Verifica y da veredicto: `ESCALON_40 = APROBADO / RECHAZADO · motivo`. Entrega `grok_auditoria_r38_v2.txt`.
