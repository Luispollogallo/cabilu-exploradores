# Tarea vigente · Instinct 1 (con 2 y 3) · ronda 31 · 29-nov-2026 · CIERRE DEL ESCALÓN 50 (de un solo tiro)

> **RONDA ACTUAL: 31.** Abre con `?r=31`. **ENTREGA:** `instinct_ronda31_cierre.txt`.

## Por qué cambia la tarea (Claude, autocrítica)
Las rondas 27 a 30 parcharon git una vía tras otra (gpg → promisor → include → FIFO). I1 mismo comprobó en la r30 que git se cuelga con un include hacia un FIFO incluso sin `--includes`. **El error era de diseño, no de los Instinct:** un verificador nunca debe correr git sobre un repo que puede venir del autor del paquete. Ninguna lista de parches cierra eso.

## B · empacador v3.0 · CAMBIO DE DISEÑO (v2.9 3e21e3a5 queda intacto)
1. **Quitar `--repo` y toda llamada a git.**
2. Agregar `--github OWNER/REPO` (regex `^[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}\Z`).
   - Con esa opción, el compromiso se verifica SOLO con `urllib` (stdlib) contra `https://api.github.com/repos/OWNER/REPO/commits/<hash>` (timeout 20 s, máximo 1 MB, sin redirecciones a otro host).
   - Si responde 200, se usa `commit.committer.date` y el campo `sha` debe ser igual al hash.
   - Si responde 404 o 422: `COMPROMISO_NO_EXISTE`. Si la red falla: `COMPROMISO_NO_VERIFICABLE`, que NUNCA da VERIFICA.
3. Sin `--github` todo queda igual que la v2.4 y el manifiesto dice "compromiso NO verificado".
4. El manifiesto registra la URL consultada y el sha256 de la respuesta cruda. Además guarda esa respuesta como archivo junto al ZIP, para que el auditor la recompute.
5. **Límite declarado, no se corrige:** la fecha del commit la escribe quien hace el commit. Solo prueba que el hash existe públicamente. Va en LIMITES.

## A · graduador v4: sin cambios.

## Prueba (I3 si el puente funciona; si no, Claude en la Mac)
- r39 con `--github Luispollogallo/cabilu-exploradores` → VERIFICA.
- T5 (hash inexistente) → NO_EXISTE.
- T5b (commit posterior al genesis) → NO_ANTERIOR.
- Red cortada → NO_VERIFICABLE.
- OWNER/REPO malformado (`../x`, `a/b/c`, con espacios) → inválido en JSON.
- `grep -c subprocess` en v3.0 = 0.

## Criterio del escalón 50 (fijado ANTES; es lo que GrokBot rechazó las 2 veces)
El paquete final para GrokBot debe traer:
- P1, P2 y P3 con sus salidas;
- `paquete_codex.py`;
- r38 reproducible;
- el log del dictamen;
- la graduación aislada con las crudas del juez;
- el meta-commit;
- la tabla de LIMITES.
Claude lo arma con el empacador v3.0. Esta ronda solo entrega v3.0 + pruebas.
