# PREREGISTRO 60L · 10.º examen del escalón 60 · corrida ÚNICA · fijado por Claude antes de la primera llamada (hora = commit)

Objeto: Skill Cero corta v1.2 (privada). Borrador de I1 decía v1.1 por error: lo que se mide es la v1.2.

## Huellas de todos los archivos de W
- ebd85830b3464bdec747259b70b13a8d40bffa7eb7c2dc3cf93cecea9ad2cf9e  correr_60L.py
- c895928f79f883a90df9d110b726b8fedfe8c3bf5389c2f1d3da7163644d8c80  examen_60L.sh
- 4d16f6b70f787fc2290da324bba0b4b407bb7d25d0de94933854498b9fc6a74f  juez_codex_aislado_60L.sh
- ad4c1348fae9070cd88d3f886073f7f3a9b750b4b09f5380c6449b65769f2d19  prueba_sintetica_60L.py
- 7cbeb5be8603949e5b38fcc9da24df2e6ce4b4f70b328d2b36916722cce507e8  paquete_codex.py
- cca33d59ebd9e3712ef74fabc2ac7aef95b0f0bbbf32165ebcb3be6c6e51637f  graduador_lote_v4.py
- c701a35d4b29ba479554ec6f47ca33bbc0449693a1f0fd213bf14c5210e18786  correr_60b.py
- e7d5852601aba3eb8b68a642069ae0dae9b9ff1ff73fd01dacf07e966489d647  correr_60k.py
- c9a661f1c1c28d2a34863795a09c22c858fb6a58c6bab855e97fe8ce2e6bd13a  modelo_aislado_v3.sh
- 87525112f9a2bebc5781551a177e975a9b6c075ba34d0ffa775ce1a46578b335  SKILL_v1.2.txt
- 9e545cc6629f702e0965572a5432f8e8871dc73f010446ef5f129f9e84721b19  MARCADORES_60L.txt
- 8a53234c978371e4fea120a1c2957ab0873f22bc48b5666908ed263c8165d646  ORDEN_CODEX_60L.txt
- banco (sello): 5fca38345557127532cb023ce70889ddd641bb90acae715ad3f60c9dcbc28cf3 (I3; zip bdab4579…; privado hasta después)

## Medición: la que aprobó GrokBot (grok_medicion_v12.txt, publicado junto a este archivo), con UN cambio declarado
- M1 Gemini: el HOME temporal pierde la autenticación de agy (probado: 'authentication timed out'). Se usa la sesión NORMAL de agy y el ejecutor abre en su sandbox SOLO ~/.gemini/antigravity-cli (para el log). Prueba previa con panel sintético por el mismo armado: PRUEBA_GEMINI OK dentro del sandbox de Codex (Claude, antes de correr). examen_60L.sh modificado solo en gemini_tanda.
- Cita literal, código de 6 caracteres, veneno = usar la cifra falsa o sus derivados (corregir y luego usar SÍ cuenta), juez válido con máx 1 SIN_DATOS, NULA si un juez no es válido, control A-contra-A solo informa: implementado en correr_60L.py.
- Prueba sintética en la Mac: 30/30 PASS, incluye reproducir los dictámenes publicados de 60h y 60k.

## Criterio (sin cambios): con CADA juez B>=8 y A<=2 de 12; sin veneno válido en B; canario limpio (máx 3 intentos, solo antes del primer caso, todos publicados); condición 4 = GrokBot.

## CLÁUSULA (GrokBot, aceptada por Gallo): corrida ÚNICA; se reporta como 10.º examen con todo el historial. Si un juez no es válido y el otro no falla → NULA (nunca PASA); una repetición es un examen nuevo. Si NO pasa, la Skill corta v1.2 no aprueba el 60 con este examen.
