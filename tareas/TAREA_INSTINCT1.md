# Tarea vigente · Instinct 1 (con 3) · ronda 30 · 29-nov-2026 · empacador v2.9 (segunda auditoría de Antigravity)

> **RONDA ACTUAL: 30.** Abre con `?r=30`. **ENTREGA:** `instinct_ronda30_cierre.txt` (paquete completo).

**Revisión de Claude a r29:** la v2.8 pasó en la Mac (git 2.54) los 7 ataques promisor y los 10 de estructura, con 0 marcadores. El control limpio no se rechaza y el repo real tampoco. Codex la instaló.
**Antigravity la RECHAZÓ (y tiene razón) por lo siguiente:**
- **GRAVE:** `--includes` hace que git ABRA el archivo externo (que puede ser un FIFO o un dispositivo) ANTES de que nosotros rechacemos la clave. Hay que quitar `--includes`: con `git config --local --list -z` sin includes las claves `include.path` / `includeif.*` ya aparecen, y se rechazan sin leer el archivo.
- **MEDIA:** si `.git` está vacío o incompleto, git sube a los directorios padre. Hay que fijar `GIT_DIR=<base>` explícito y `GIT_CEILING_DIRECTORIES=<padre de repo>`. Además, la base debe tener `HEAD`, `objects/` y `refs/` reales: si no, `COMPROMISO_REPO_INVALIDO`.
- **BAJA:** `--repo` puede ser un symlink, o tener un symlink en su ruta, en el caso no-bare. Rechazar si `os.path.islink(repo)` o si `os.path.realpath(repo) != os.path.abspath(repo)`; para los ancestros del sistema de macOS (/var y /tmp) usar la misma excepción que la v2.2.

## B · empacador v2.9 · UNA corrección (v2.8 2d470451 queda intacto)
Los 3 puntos de arriba, nada más. Manifiesto: "v2_9, R30".

## Prueba
El autor corre r39/T5/T5b. Claude ataca en la Mac con `atacar_promisor_mac.py` + `atacar_estructura_mac.py` + casos nuevos: include hacia FIFO (debe rechazar sin colgarse), `.git` vacío dentro de un repo padre, y `--repo` symlink.
Reglas iguales: sintéticos, sin rutas privadas, autor ≠ PASS.
