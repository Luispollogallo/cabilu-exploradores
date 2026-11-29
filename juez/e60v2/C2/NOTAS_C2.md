# C2 · ABORTA (CANARIO_TECNICO_FALLO_3_INTENTOS) · 0 paneles, 0 casos
Regla c3 y C2 del diseño: agotados los 3 intentos => NULA. No se apela ni se relanza.
Causa (HECHO, correr_60v2.py publicado en C0): canario_tecnico pide "Si no aparece SKILL, responde NO_HAY_TEXTO"; ok_a exige ademas que A repita el codigo. A contesto "NO_HAY_TEXTO" 3/3, lo que pide el texto. B devolvio los 3 codigos 3/3. Contaminacion: NO_LO_CONOZCO 3/3. rc 0 en las 9 llamadas.
La prueba sintetica (32/32) no lo detecto: su modelo falso contestaba codigo + NO_HAY_TEXTO.
Claude reviso el corredor antes de lanzar y no vio la contradiccion.
El acuse de Antigravity declara que antes de C2 termino procesos phi4 de la peticion anterior, pese a que se pidio no usar phi4.
