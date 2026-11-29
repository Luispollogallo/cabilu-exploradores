# Límites declarados (no cuentan como hueco)

1. **Compromiso por GitHub:** solo prueba que el hash existe en GitHub. La fecha del commit la escribe quien hace el commit, y un repo fabricado por el autor pasa.
2. **Red de forks:** la API de GitHub responde 200 para commits de la red de forks. Lo señaló Antigravity como MEDIA. Mitigación: solo se usa nuestro repo, y el veredicto en ese caso es igual.
3. **r38** es de antes del ancla en git: su vínculo es el sha256 de un archivo meta, no un commit. Con `--github` da COMPROMISO_NO_EXISTE (es lo correcto) y sin `--github` da VERIFICA (`salidas/P1_r38_R1_sin_github.json`).
4. **Génesis redactado:** la ruta privada en `modelo_cmd` está redactada. El `sha_entrada` es el original y no se puede recomputar a propósito.
5. **Graduador:** si el padre de `--dictamen` o `privado/` es un symlink, escribe a través. Una carrera entre el chequeo y la escritura deja un estado parcial. Un log reescrito por completo y vuelto a encadenar pasa, porque no hay ancla externa.
6. **Alerta de filtración por patrones:** no detecta variantes (`skill:` en minúscula, espacio de ancho cero) y puede dar falsas alarmas.
7. **Modelo aislado** (Haiku sin herramientas, carpeta vacía): no lee el disco, pero sí recibe el `CLAUDE.md` global del usuario. Lo recibe igual en ambos brazos; si acaso, ayuda al brazo SIN skill.
8. **P3:** el script de prueba original buscaba los nombres viejos (`panel_ciego_alfa`), mientras que ciclo_auto v2 los nombra `panel_ciego_01_alfa`. Se adaptó con un shim que solo resuelve ese nombre (`p3/diff_probar_P3_adaptacion.txt`). Resultado: 19 OK y 2 FALLA del harness.
   - La falla T8a solo existe porque el nombre trae el índice.
   - La falla T8b es `__CF_USER_TEXT_ENCODING`, que macOS agrega solo.
   - Las tablas y las ÓRDENES (perdedoras 2/2) son las correctas.
9. **Pruebas:** las de la Mac las corrió Claude, que no es independiente. Antigravity auditó el diff de la v3.0 y APROBÓ (`ataques/antigravity_auditoria_v3_0.json`). Codex solo instaló.
