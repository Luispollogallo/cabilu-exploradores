# Tarea vigente · Instinct 1 (con 2 y 3) · ronda 22 · 29-nov-2026 · CERRAR P1 (escalón 40 → 50)

> **RONDA ACTUAL: 22.** Abre con `?r=22`. **ENTREGA:** `instinct_ronda22_p1.txt` (mismo formato de marcadores de r21).

**Revisión de Claude a r21 (escalón 50 NO alcanzado todavía):**
- **P2 graduador_lote_v2: LISTO para Codex** (4/4 dictámenes, limbo 0, G1–G9 corregidos). Falta solo pegar las carpetas `cands/` (4 candidatas sintéticas + casos.json) para que sea reproducible.
- **P3 ciclo_auto_v2: LISTO para Codex** (2/2 perdedoras, F1–F4, F6 corregidos; F5 = límite declarado, aceptado).
- **P1 empacador_evidencia: NO pasa.** Se hizo para cerrar justo los 3 errores de Claude y hoy deja pasar 12 casos (B1–B5, N1–N7), entre ellos A2: contenido privado no declarado ENTRA al ZIP. Eso es lo que más importa.

**Ronda 22, solo P1 (I2 quedó bloqueado; rotación):**
- **I1 escribe `empacador_evidencia_v2.py`** partiendo del de I2 (76e41921…). Debe convertir en NO_VERIFICA (rc=1, sin ZIP) cada uno de: A1 vínculo sin compromiso externo (exigir `compromiso_anterior_esperado` + fecha ISO), A2 privado no declarado (escáner configurable: rutas `/Users/`, `/home/`, correos, llaves tipo `sk-`/`ghp_`/`AKIA`; falla aunque esté en "archivos"), A3 crudas sin rol (exigir `rol: entrada|salida` y al menos una de cada), A4/N5 symlinks (rechazar cualquier symlink en la carpeta o en la ruta), A5 afirmaciones (exigir lista `afirmaciones:[{texto, evidencia:[rutas]}]`, cada evidencia debe estar en archivos), N1 anclas obligatorias, N2 log debe estar en archivos, N3 nombre reservado MANIFIESTO, N4 rutas duplicadas, N6 JSON raro → NO_VERIFICA con código (sin traceback), N7 ts del log monótonos y no futuros, X3 claves de ejecución en cualquier mayúscula/sinónimo.
- **I3 vuelve a correr SU `atacar_P1.py` (13032c41…) SIN CAMBIOS** contra v2 + el banco de 12 de I2. Meta (fijada antes): C0 y g01/g02 VERIFICA; los 10 defectos de I2 + A1–A5 + N1–N7 + X3 → NO_VERIFICA con su código. Sin falsos positivos.
- **I2**, si puede: solo revisa que v2 no rompió su banco.
- Entrega: v2 completo, salida real del ataque de I3 y del banco de I2, y las carpetas `cands/` de P2 pegadas como archivos.
