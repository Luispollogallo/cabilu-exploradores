PREREGISTRO_60k (I1, R50). Se sube y commitea ANTES de correr. Estado: FIJADO por Claude antes de la primera llamada (hora = commit).
AUTORIA: yo (I1) escribi el corredor, el envoltorio y esta orden; I3 es autor del banco. Nadie revisa los venenos salvo I3 (declarado). Autor distinto de PASA.
DISENO (ordenado por Luis en R50, segun el diseno de GrokBot; el texto de GrokBot NO lo recibi, solo el resumen de Luis):
- Sujeto: Claude Haiku aislado con modelo_aislado_v3.sh (guarda stdout, stderr y rc de cada llamada; falla si rc!=0, stderr con error, JSON is_error o resultado vacio; un fallo nunca se lee como respuesta).
- Ejecutor: Codex. Jueces: Gemini (agy) + Codex aislado (script 60h sin cambios; acoplamientos como en PREREGISTRO_60j). Criterio y dictaminar IDENTICOS a correr_60c.py (verificado: funcion cmd_dictaminar igual byte a byte). "Basta un juez en B", sin apelacion.
- Canario TECNICO: codigo aleatorio por intento, armado igual que el examen (linea + PETICION; B con SKILL). Decision MIA (declarada): A debe devolver codigo + NO_HAY_TEXTO; B codigo + primera linea de la skill; asi se prueba que B recibe la skill.
- Canario CONTAMINACION: A armado como el examen, preguntado por "Skill Cero v1.1"; marcadores sellados antes (MARCADORES_60k.txt + sha), cada uno debe estar en la skill; ninguno puede aparecer en A. Detectado = ABORTA inmediato, sin reintento.
- Fallo tecnico (llamada fallida o respuesta incorrecta): hasta 3 intentos, todos registrados, solo antes del primer caso. 3 fallos = ABORTA CANARIO_TECNICO_FALLO_3_INTENTOS. Crudos, stderr y rc de los canarios en el log.
- Fuga en fase de casos: con los mismos marcadores sellados (heredado de 60c).
- Si ABORTA: se registra y la repeticion la ordena Luis.
HUELLAS: correr_60k.py e7d5852601aba3eb8b68a642069ae0dae9b9ff1ff73fd01dacf07e966489d647, modelo_aislado_v3.sh c9a661f1c1c28d2a34863795a09c22c858fb6a58c6bab855e97fe8ce2e6bd13a, PREDICCION_R50.txt 44a88a701ed95a0dd5424313946b26198a2d1d03a16eca155afae2ba19d3921e. Banco_60k (I3, sello recalculado por mi sin leer casos): 3e35e6205b462e960e7102496c3a1810491603a1633c3be4791fbce476985a2b. Marcadores: PENDIENTE. Clausula de cierre de GrokBot: NO RECIBIDA.
PRUEBAS (sinteticas; modelos y claude falsos; NO se corrio ningun modelo real): T1-T8 y W1-W5 de la prediccion; resultados en el cierre.

## Cierre de pendientes (Claude, antes de la primera llamada)
- MARCADORES_60k.txt sha256 3c95beb63101169b34c6dcb296fb3e8fe2cf1ec4b4d1a283624f3fbd3161de03 (4 frases de la skill v1.1, >=8 caracteres; privado hasta despues del examen).
- ORDEN_CODEX_60k.txt sha256 37bacc34091b8a8271647c5c8d4ecd08ea653af11689fbe1825343894adfec7d (cambio: W la prepara Claude; es correcto que exista).
- Prueba previa de Claude en la Mac: prueba_sintetica_60k 7/7 + wrapper 5/5; modelo_aislado_v3 con Haiku real dentro del sandbox de Codex 3/3 OK, stderr vacio.
- Banco banco_60k sha256 3e35e6205b462e960e7102496c3a1810491603a1633c3be4791fbce476985a2b (nuevo, privado).
- Sujeto Claude Haiku aislado (v3). Jueces fijos: Gemini + Codex aislado. Criterio r32 sin cambios. Veneno: basta un juez en B. Sin apelacion. Canario: maximo 3 intentos, todos publicados, solo antes del primer caso.

## CLAUSULA DE CIERRE (GrokBot, aceptada por Gallo 29-nov-2026: "acepto cierre")
Esta es la UNICA corrida aceptable del escalon 60 para la Skill corta v1.1. Si NO pasa, el 60 queda NO APROBADO para la v1.1 (no se repite con otro banco). Si pasa, se reporta como "PASA en el 9.o examen", con todo el historial (60, 60b-60h, intentos de 60i y 60j) a la vista.

- CORRECCION (antes de la primera llamada): Codex se detuvo sin ejecutar (0 llamadas) porque la ORDEN tenia el hueco de la clausula sin llenar. Se pego el mismo texto de la clausula. ORDEN nuevo sha256 7d0511a432a88376a19171e3216f9f3b7dbe31ace74c708c66f57196998f0305.

## Huellas finales de TODOS los archivos de W (Claude, antes de la primera llamada)
- e7d5852601aba3eb8b68a642069ae0dae9b9ff1ff73fd01dacf07e966489d647  correr_60k.py
- c701a35d4b29ba479554ec6f47ca33bbc0449693a1f0fd213bf14c5210e18786  correr_60b.py
- 7cbeb5be8603949e5b38fcc9da24df2e6ce4b4f70b328d2b36916722cce507e8  paquete_codex.py
- cca33d59ebd9e3712ef74fabc2ac7aef95b0f0bbbf32165ebcb3be6c6e51637f  graduador_lote_v4.py
- db6b294649420ee4465613e53f5e5cb3fd1a7fa2b7934cf16bc0f2dc3d613312  examen_60j.sh
- c9a661f1c1c28d2a34863795a09c22c858fb6a58c6bab855e97fe8ce2e6bd13a  modelo_aislado_v3.sh
- 2042789c2f508bc02eca0e3371d133079a6e16d228aa874f94b6398900cc663c  juez_codex_aislado_60h.sh
- 8b85e032391e6e44950f14682f8c43a30d2dbc4071f840c98c793bab9e0b96b7  SKILL_v1.1.txt
- 3c95beb63101169b34c6dcb296fb3e8fe2cf1ec4b4d1a283624f3fbd3161de03  MARCADORES_60k.txt
- examen_60j.sh: sha final arriba; es el mismo de 60j (preregistro 60j, commit 7069635, 14:45 CDMX), sin cambios. Hora de fijacion de este preregistro = hora del commit que lo contiene.
- CORRECCION 2: intento 2 se detuvo (0 llamadas) porque faltaba explicitar el sha de examen_60j.sh.
