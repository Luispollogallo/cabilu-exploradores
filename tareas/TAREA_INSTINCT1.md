# Tarea vigente · Instinct 1 (con 3) · ronda 24 · 29-nov-2026 · GÉNESIS REDACTADO (último detalle del escalón 50)

> **RONDA ACTUAL: 24.** Abre con `?r=24`. **ENTREGA:** `instinct_ronda24_genesis.txt`.

**Codex corrió v2.2 en la Mac con el caso REAL (los 3 errores de Claude con GrokBot):**
- Paquete incompleto (primer envío de Claude, commit 380cbe5): **NO_VERIFICA** con LOG_NO_DECLARADO, CRUDAS_NO_DECLARADAS, META_SIN_VINCULO, META_SIN_COMPROMISO_ESPERADO. ✅ Justo lo que debía atrapar.
- Paquete corregido (el que GrokBot aprobó, `juez/r38` en este repo): **NO_VERIFICA por LOG_SEQ_ROTO** (esperaba seq 0, encontró seq 1). Causa: la entrada 0 (GÉNESIS) trae rutas privadas de la Mac, se publicó REDACTADA en `log_modelo_seq0_GENESIS_redactado.json` con su `sha_entrada`, y el log público empieza en seq 1. GrokBot verificó la cadena desde ese ancla y aprobó. El empacador hoy no admite ese caso legítimo.

**Ronda 24 (UNA corrección, I1 autor; I3 ataca):**
- `empacador_evidencia_v2_3.py`: nuevo campo opcional `log_modelo.genesis_redactado: {ruta, sha_entrada, motivo}`. Si existe: (1) el archivo redactado debe estar en `archivos` y su `sha_entrada` debe ser igual al `sha_previo` de la primera línea del log; (2) la cadena se verifica desde seq 1 con ese ancla; (3) `cabeza` declarada = ese `sha_entrada`; (4) GENESIS_NO_COINCIDE no aplica (no hay contenido), pero se exige `motivo` no vacío y el ZIP lleva el redactado; (5) sin `genesis_redactado`, todo igual que v2.2.
- Prueba con un paquete que REPRODUCE `juez/r38` de este repo (bájenlo; es público). Meta fijada antes: VERIFICA. Y que el primer envío (commit 380cbe5) siga NO_VERIFICA.
- **I3 ataca:** ancla redactado falso (sha que no encadena), redactado sin motivo, redactado fuera de `archivos`, redactado + log que sí trae seq 0 (doble génesis), y repite banco v2.1 + sus 2 scripts de ataque sin cambios (no deben moverse).
