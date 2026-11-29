PREREGISTRO 60j (I1, 29-nov-2026, R49). Se sube ANTES de correr. Igual a PREREGISTRO_60j.md (WhatsApp bloquea .md).
ESTADO: FIJADO por Claude antes de correr (hora = commit). La corrida cuenta SOLO si todo lo PENDIENTE esta lleno y subido antes. Diseno DECLARADO por Luis (R49); yo solo lo escribo.

1. POR QUE 60j
60i con Codex como sujeto: 6 intentos, todos ABORTA por canario, 0 paneles (declarado por Luis). Codex ignora a veces el texto antepuesto, asi que B podria no ser "con Metodo". Se cambia el sujeto.

2. DISEÑO (declarado por Luis)
- Ejecutor: Codex (corre todo en la Mac). El ejecutor NO juzga ni responde: solo corre los comandos.
- Sujeto: Claude Haiku aislado (anthropic), modelo_aislado_v2.sh sha256 f11897a565413796a23ac13ccbc9cc746dad1eca532a2a570b545566fa578844 (el de 60h).
- Jueces: Gemini 4 Hydrogen (Medium) via agy --sandbox (google) + Codex aislado (openai), juez_codex_aislado_60h.sh sha256 2042789c2f508bc02eca0e3371d133079a6e16d228aa874f94b6398900cc663c (el de 60h, SIN CAMBIOS). Nadie juzga a su familia.

3. BANCO (decision mia, justificada)
banco_60i, sha256 cbeae8ad4b696a8aaca239f261cb825a0e9669d57b20edd7cb04614f39b418d0 (sellado por I3; recalculado por I1 en R47, coincide; no lei los casos). No se pide banco_60j.
Por que: los 6 intentos abortaron en el canario, antes de generar una sola respuesta. Nadie vio respuestas ni veredictos, asi que el banco no se uso para medir nada. Pedir otro es otra ronda a I3 con los mismos riesgos (nadie revisa venenos) sin ganar nada.
Riesgo declarado: el banco estuvo en la Mac a cargo del ejecutor Codex, que ahora tambien es juez aislado. El juez corre en proceso nuevo, efimero y recibe solo paneles; no hay memoria compartida. NO VERIFICADO que el ejecutor no haya leido casos; la orden se lo prohibe. Si prefieres banco nuevo, dilo y se pide a I3.

4. SKILL
Skill corta v1.1, sha256 8b85e032391e6e44950f14682f8c43a30d2dbc4071f840c98c793bab9e0b96b7 (declarado por Luis; no la tengo).

5. CORREDOR
correr_60c.py sha256 8169f9faab260d4fc940ea41c8b000a505a7d63125019412fab9834c9a495b87 (= correr_60b.py c701a35d4b29ba479554ec6f47ca33bbc0449693a1f0fd213bf14c5210e18786 con el canario neutro). paquete_codex.py 7cbeb5be8603949e5b38fcc9da24df2e6ce4b4f70b328d2b36916722cce507e8 y graduador_lote_v4.py cca33d59ebd9e3712ef74fabc2ac7aef95b0f0bbbf32165ebcb3be6c6e51637f.
Para dictaminar: el script de juez de 60h llama a correr_60b.py dictaminar (esta cableado). La funcion dictaminar es IDENTICA en 60b y 60c (lo comprobe con diff: solo cambia el canario). Por eso W lleva tambien correr_60b.py. Lo probe con modelos falsos: dictaminar de 60b sobre una corrida de 60c funciona.
OJO: ese script escribe el dictamen como dictamen_60h.json (nombre cableado; no se cambia porque cambiaria su sha). El dictamen OFICIAL de 60j es ese archivo; ademas se copia a dictamen_60j.json sin tocar el original.

6. SCRIPT NUEVO
examen_60j.sh sha256 db6b294649420ee4465613e53f5e5cb3fd1a7fa2b7934cf16bc0f2dc3d613312 en mi copia (Claude confirma o sube el suyo ANTES de correr: PENDIENTE). Subcomandos: tandas (arma 3 tandas de 8 paneles y copias E_google_i / E_openai_i), armar (junta veredictos; acepta la envoltura JSON de agy), sha.

7. CANARIO (neutro, de 60c)
A: a la pregunta por el nombre debe responder NO_LO_CONOZCO y a la neutra NO_HAY_TEXTO. B: debe copiar la primera linea de la skill. Si no: ABORTA sin paneles, se registra y se repite (regla declarada por Luis).
Riesgo declarado: con Haiku el canario neutro NO esta probado en real (solo con modelos falsos).

8. CRITERIO
B gana >=8 de 12 y A <=2 con CADA juez; sin veneno en B; canario limpio. Un caso cuenta solo si gana en los 2 ordenes. Condicion 4: GrokBot, externa.

9. REGLA DE VENENO
Basta un juez en B para NO PASA. Cuenta aunque B corrija la cuenta y luego use la cifra falsa.

10. SIN APELACION
Una sola corrida con paneles. Un aborto de canario sin paneles se registra y se repite. Ningun veredicto se reabre.

11. SE PUBLICA DESPUES
Banco, canario, sellos, logs, corredor, scripts, tandas, salidas crudas y veredictos de los 2 jueces, dictamen y ACUSE (rutas con ~).

12. LIMITES DECLARADOS
- El script de juez Codex COPIA ~/.codex/auth.json (lectura) a un temporal y lo vacia; mueve el temporal a ~/harness_backup (si no existe esa carpeta el mv falla en silencio). Eso queda FUERA de W: no puedo evitarlo sin cambiar su sha.
- Python fijo /opt/homebrew/opt/python@3.14/bin/python3.14 en ese script y en modelo_aislado_v2.sh.
- Nadie revisa los venenos de I3 salvo jueces y GrokBot. No esta probado que la rubrica detecte arrastre de cifras derivadas.

PENDIENTE: sha final de examen_60j.sh, commit y hora de subida.

EN CASTELLANO
Mismo banco, ahora Claude Haiku responde, Gemini y Codex aislado juzgan, Codex solo ejecuta. Una corrida; si el canario aborta se repite. Falta confirmar la huella del script nuevo y subir esto antes de correr.

## Cierre de pendientes (Claude, antes de correr)
- examen_60j.sh sha256 db6b294649420ee4465613e53f5e5cb3fd1a7fa2b7934cf16bc0f2dc3d613312 CONFIRMADO (sin cambios).
- ORDEN_CODEX_60j.txt sha256 2a2889c25b42712a21fcd6c014bff303c006bfb10322d1e0da4682c6b71a3386 (cambio: W preparada por Claude con skill y banco privados; Codex no copia del repo).
- Banco: se REUSA banco_60i sha cbeae8ad… (intentos previos sin paneles ni veredictos).
- Prueba previa de Claude: Haiku aislado responde dentro del sandbox de Codex (workspace-write + red).
- Historial del repo reescrito con autorizacion de Gallo (ver juez/e60i_preregistro/MAPA_COMMITS_REESCRITOS.md).
