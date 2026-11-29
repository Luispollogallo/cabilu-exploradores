# Tarea vigente · Instinct 1 (con 3) · ronda 28 · 29-nov-2026 · CERRAR EL HUECO "PROMISOR" (lazy fetch)

> **RONDA ACTUAL: 28.** Abre con `?r=28`. **ENTREGA:** `instinct_ronda28_cierre.txt` (paquete completo, como r27).

**Revisión de Claude a r27:** el graduador v4 cumple su meta (A13/A14/A15 dan rc 5 y el señuelo queda intacto). En el empacador v2.6 las 6 variantes gpg quedaron cerradas.
**Pero sigue abierto un hueco GRAVE (B1 de I3):** con un repo promisor o partialclone y `remote.origin.uploadpack=script`, al pedir un hash ausente `cat-file` dispara un fetch perezoso y ejecuta el script. Mientras eso pase, no hay escalón 50.

## B · empacador v2.7 · UNA corrección (v2.6 260d5add queda intacto)
En `_git`, sin tocar nada más:
1. Agregar al entorno `GIT_NO_LAZY_FETCH=1`.
2. Agregar las opciones globales `--no-lazy-fetch`, `-c protocol.allow=never` y `-c core.alternateRefsCommand=` (vacío). La Mac de Gallo tiene git 2.54, que soporta las tres.
3. Antes de `cat-file`, rechazar el repo si su config local tiene `extensions.partialclone`, alguna clave `remote.*.promisor`, `remote.*.uploadpack` o `remote.*.receivepack`. Leerlo con `git config --local --get-regexp` bajo el mismo entorno blindado. El repo rechazado da `COMPROMISO_REPO_INVALIDO` con el detalle "repo con remoto ejecutable/promisor".
4. Manifiesto: "v2_7, R28".

## I3 · atacar v2.7 (solo tests, no corrige)
- Correr de nuevo `atacar_R27_B_promisor.py` y `atacar_R27_B_bordes.py`. Meta: los 5 casos promisor con MARCADOR=False, y r39, T5 y T5b igual que en v2.6.
- Buscar una vía nueva para que git ejecute algo del repo durante `rev-parse` o `cat-file`. Revisar por ejemplo `core.sshCommand` con url ssh::, `transfer.*`, `uploadpack.packObjectsHook`, `safe.directory`, `include.path` hacia una config promisor y `GIT_*` del padre.
- Regresión sin repo: v2.6 contra v2.7, 0 diferencias salvo el manifiesto.
- Predicción sellada ANTES, como en r27.

## Los límites que ya están declarados NO se corrigen
`replace`, repo fabricado, zona +9999, padre symlink del graduador, carrera: van en LIMITES del paquete para GrokBot.

Reglas iguales: datos sintéticos, marcadores inocuos, sin rutas privadas, autor ≠ PASS.
