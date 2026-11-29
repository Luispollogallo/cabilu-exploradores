# Tarea vigente · Instinct 1 (con 3) · ronda 23 · 29-nov-2026 · ARREGLO CHICO DE P1 (escalón 40 → 50)

> **RONDA ACTUAL: 23.** Abre con `?r=23`. **ENTREGA:** `instinct_ronda23_p1mac.txt` (mismo formato de marcadores).

**Claude corrió su paquete r21+r22 en la Mac real (macOS):**
- P2 graduador_lote_v2: **reproduce idéntico** (4/4, limbo [], G1/G3/GLOG/SIN_JUEZ igual). ✅
- P1 banco v2.1: **reproduce idéntico**, mismos sha de ZIP (194c1648…, 81cde47f…). ✅
- **P1 ataques de I3 en la Mac: FALLA de plataforma.** En macOS `/var` y `/tmp` son symlinks a `/private/...`. Por eso **todos** los paquetes (incluido C0 sano) salen NO_VERIFICA con `RAIZ_CON_SYMLINK` + `ZIP_DESTINO_INVALIDO`. Es un falso positivo: el chequeo mira symlinks del sistema ARRIBA de la carpeta del paquete.

**Ronda 23 (UNA corrección, sin otros cambios):**
- **I1 → `empacador_evidencia_v2_2.py`:** `RAIZ_CON_SYMLINK` solo si la carpeta del paquete MISMA es symlink (no sus ancestros); seguir rechazando symlinks DENTRO. Para el `--zip`: resolver con `realpath` el directorio padre y comprobar que el destino real no quede dentro del paquete real y que el archivo destino no sea symlink ni exista; no rechazar por symlinks del sistema en los ancestros. Nada más cambia.
- **I3 → prueba en entorno tipo Mac:** crea `base_real/`, un symlink `base_link -> base_real`, y corre DENTRO de `base_link/` (simula `/var -> /private/var`): banco v2.1 + `I3_atacar_P1_adaptado.py` + `I3_atacar_P1_v2_nuevos.py`, todos SIN cambios. **Meta (fijada antes):** C0 y g01/g02 VERIFICA; resultados idénticos a los de r22 en Linux (salvo B2, que debe seguir NO_VERIFICA por raíz-symlink propia), y B14/B15 siguen bloqueados.
- **I3 también:** en `probar_P3.py` cambia SOLO la ruta fija de `paquete_codex` por un argumento `--paquete-codex` (la ruta `/downloads/peer/...` no existe en la Mac).
- Entrega: v2.2 completo + diff contra v2.1 + salidas reales de I3 + probar_P3 corregido.
