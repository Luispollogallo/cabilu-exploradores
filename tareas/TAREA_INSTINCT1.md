# Tarea vigente · Instinct 1 (con 3) · ronda 27 · 29-nov-2026 · CERRAR EL HUECO GRAVE DE I3 (gpg) + symlinks

> **RONDA ACTUAL: 27.** Abre con `?r=27`. **ENTREGA:** `instinct_ronda27_cierre.txt`.

**Revisión de Claude a r26:** A (graduador v3) cumple su meta: N(a) → SIN_DATOS(filtracion). B (empacador v2.5) cumple T5/T5b con --repo. **Pero I3 encontró algo GRAVE:** con `gpg.program` + `log.showSignature=true` en la config del repo y un commit firmado, `git show` EJECUTA un programa del repo. Un verificador nunca debe ejecutar nada del paquete ni del repo.

**Ronda 27 (UNA corrección por programa):**
- **empacador_v2_6:** NO usar `git show`. Leer la fecha con `git cat-file commit <hash>` y parsear la línea `committer ... <epoch> <tz>` en Python (cat-file no verifica firmas). Además, en el entorno: `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, y `-c core.hooksPath=/dev/null -c core.fsmonitor=false -c gpg.program=/usr/bin/false -c log.showSignature=false`. `--repo` que empiece con `-` → `COMPROMISO_REPO_INVALIDO` en JSON (no error de argparse).
- **graduador_v4:** `privado/log_dictaminar.jsonl` y `--dictamen` NO pueden ser symlink ni existir antes (comprobar con `os.lstat` / abrir con `O_EXCL|O_NOFOLLOW`); si fallan, rc≠0 ANTES de escribir el dictamen.
- **Meta fijada antes (I3 con sus scripts SIN cambios):** caso `d_ambos_commit_firmado` → `MARCADOR_EJECUTADO=False` y fecha correcta; A13/A14/A15 → rechazados sin escribir nada; todo lo demás idéntico a r26.
