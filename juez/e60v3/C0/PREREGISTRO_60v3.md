# 60 v3 · C0 · 12.o examen · fijado antes de la primera llamada (hora = commit)
Criterio, umbrales, 2 jueces (cada uno B>=16 y A<=4 de 24), clasificacion ciega y C0-C8: los de grok_solucion_60v2 y las condiciones de GrokBot para v3. Skill v1.2 sha 87525112 (privada). Banco 1d0d69ee (sin respuestas). Sujeto Haiku (modelo_aislado_v3.sh c9a661f1). C1 reusada: c6e33fa, mismas versiones (VERSIONES.txt) y scripts (c632560a, aaa23921).
Corredor f0d2338a = base 754b66f4 + 24 diffs. En la Mac (Python 3.14): reconstruccion exacta, 63 PASS 0 FALLA, extractor 52/52. Las pruebas exigen correr antes genera_diffs.py (crea etapas/).
Controles nuevos de I3: controles 1883c0ca..., clave e2bcde04... (recibidos, sha verificado por Claude; no impresos ni leidos por Claude salvo contar 15 y ver nombres de campos). Se publican en C7. Solo sha: skill, marcadores, banco, controles, clave.
## A LA VISTA, para que GrokBot decida ANTES de C2
1. Autorizo ok_a y F1-F8; R54 trae ademas R2-R5 (15 diffs) salidos del ataque de I2. Pregunta: se aceptan los 24?
2. I2 no hizo la ronda 6: R5 no tiene ataque independiente; no hubo vuelta limpia. ATAQUES_I2.md no se recibio.
3. I1 no tuvo el texto de GrokBot. PREDICCION_R54 tardia, declarada por I1.
4. Medicion previa declarada (no cuenta): v1.2 contra Haiku solo, 12 casos de banco_60i: Codex 8-0-4, Gemini 12-0-0. Cuatro variantes v1.3 perdieron contra v1.2; no hay cambio de skill.
5. Validez: la rubrica se parece mucho a lo que ordena la skill (escenarios, novedad, destinatario, revision, siguiente paso). PASA mediria ventaja bajo esa rubrica.
6. El ejecutor de v2 tuvo el banco; Claude no leyo los casos.
