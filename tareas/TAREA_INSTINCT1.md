# Tarea vigente · Instinct 1 (con 3) · ronda 29 · 29-nov-2026 · empacador v2.8 (lo que encontró el auditor Antigravity)

> **RONDA ACTUAL: 29.** Abre con `?r=29`. **ENTREGA:** `instinct_ronda29_cierre.txt` (paquete completo).

**Revisión de Claude a r28:** la v2.7 cierra el hueco promisor. La probó Claude en la Mac con git 2.54 y 7 ataques: 0 marcadores. Codex la instaló.
**El auditor Antigravity la RECHAZÓ por lo siguiente:**
- **GRAVE:** `git config --local --get-regexp` NO sigue `[include]`/`[includeIf]`, mientras que `rev-parse`/`cat-file` sí. Por eso el filtro no ve la config prohibida que llega incluida desde otro archivo. Hoy no se ejecuta nada porque la descarga perezosa está apagada, pero el filtro queda ciego.
- **MEDIA:** el repo puede hacer que git lea fuera de él mediante `.git/objects/info/alternates`, un archivo `.git` con `gitdir:`, `.git/commondir` o symlinks dentro de `.git/`.
- **BAJA:** un nombre de remoto con salto de línea esquiva el regex.

## B · empacador v2.8 · UNA corrección (v2.7 4c78f7c2 queda intacto)
1. Consultar la config con `git config --local --includes --get-regexp` y además rechazar si hay alguna clave `include.*` o `includeif.*`.
2. Rechazar con `COMPROMISO_REPO_INVALIDO` si se cumple cualquiera de estas condiciones:
   - `.git` es un archivo o un symlink;
   - existe `objects/info/alternates` u `objects/info/http-alternates`;
   - existe `commondir`;
   - hay cualquier symlink dentro del git-dir (`os.walk` con `followlinks=False`).
   Repo bare: aplicar lo mismo sobre la carpeta misma.
3. Regex con flag DOTALL (o comparar por prefijo y sufijo en Python) para cubrir nombres con salto de línea.
4. Manifiesto: "v2_8, R29".

## I3 (si el puente falla, entrégalo sin ataque: Claude ataca en la Mac)
Los 7 casos de `atacar_promisor_mac.py` más un caso por cada condición del punto 2, y r39/T5/T5b sin regresión. Predicción sellada antes.

Reglas iguales: datos sintéticos, marcadores inocuos, sin rutas privadas, autor ≠ PASS.
