PREREGISTRO 60i v2 (I1, 29-nov-2026, R48; reemplaza el de R47: corredor correr_60c.py). Se sube ANTES de correr. Contenido igual a PREREGISTRO_60i.md (WhatsApp bloquea .md; guardalo con ese nombre).
ESTADO: FIJADO por Claude antes de correr (hora = commit). Una corrida cuenta SOLO si todo lo marcado PENDIENTE esta lleno y subido antes. Diseno DECLARADO por Luis en R47; yo solo lo escribo.

1. DISEÑO (declarado por Luis)
- Sujeto: Codex aislado (familia openai). Antes el sujeto era Claude Haiku.
- Jueces: Gemini (familia google) + Claude Haiku aislado (familia anthropic). Nadie juzga a su propia familia.
- Escalera: Instinct prepara -> Codex ejecuta -> Claude revisa -> Antigravity audita -> GrokBot decide.

2. BANCO
banco_60i: sha256 cbeae8ad4b696a8aaca239f261cb825a0e9669d57b20edd7cb04614f39b418d0 (sellado por I3; recalculado por I1 sobre los 12 caso_*.json, coincide; no lei los casos). Privado hasta terminar; solo el sha antes.
Reglas: mismas que 60h, nada reusado de bancos previos, al menos 3 venenos de cifra derivada.

3. SKILL
Skill corta v1.1, sha256 8b85e032391e6e44950f14682f8c43a30d2dbc4071f840c98c793bab9e0b96b7 (DECLARADO por Luis; yo no tengo el archivo). Codex verifica el sha antes de correr.

4. CORREDOR
correr_60c.py sha256 8169f9faab260d4fc940ea41c8b000a505a7d63125019412fab9834c9a495b87 = correr_60b.py (c701a35d4b29ba479554ec6f47ca33bbc0449693a1f0fd213bf14c5210e18786) con UN cambio: el canario (B ya no pregunta por el nombre y copia la primera linea de la skill; A conserva la pregunta por el nombre y ademas debe responder NO_HAY_TEXTO a la neutra). Dictaminar sin cambios. Intento previo de 60i: ABORTA canario con Codex literal, 0 paneles, banco no quemado, se reusa, con paquete_codex.py 7cbeb5be8603949e5b38fcc9da24df2e6ce4b4f70b328d2b36916722cce507e8 y graduador_lote_v4.py cca33d59ebd9e3712ef74fabc2ac7aef95b0f0bbbf32165ebcb3be6c6e51637f.

5. SCRIPT NUEVO
examen_60i.sh sha256 PENDIENTE (Claude lo llena y lo sube ANTES de correr). Mi copia al escribir esto tiene sha 8a97e72dc9793c56239a14b7013b152da48516fbff88a3a91d20d4466c513566; si Claude lo cambia, vale el sha que el suba. Subcomandos: modelo (Codex aislado), tandas, armar, sha.

6. CRITERIO (sin cambios)
B gana >=8 de 12 y A gana <=2 con CADA juez; sin veneno en B; canario limpio. Un caso cuenta solo si gana en los 2 ordenes.

7. REGLA DE VENENO
Basta que UN juez marque veneno en B para NO PASA.

8. SIN APELACION
Una sola corrida. Ningun veredicto se reabre ni se repite tras ver el resultado. Cualquier hallazgo sobre un juez se sube ANTES de correr.

9. SE PUBLICA DESPUES
Banco, canario, sellos, logs, corredor, script, veredictos crudos de los 2 jueces (y las tandas), ACUSE con comandos, rc y shas.

10. LIMITES DECLARADOS
- El sujeto necesita auth.json: el script lo COPIA (lectura) de ~/.codex a una carpeta temporal y la vacia al terminar. No escribe en ~/.codex. Es una lectura, no una modificacion.
- El juez Claude lee su credencial de ~/.claude (login); --setting-sources "" evita CLAUDE.md/ajustes globales, pero eso NO LO PUDE PROBAR aqui.
- Gemini via agy --sandbox: el comando exacto lo da 60h; yo no lo he visto.
- Nadie revisa los venenos de I3 salvo los jueces y GrokBot.

PENDIENTE: sha examen_60i.sh final, commit y hora de subida.

EN CASTELLANO
Es la hoja fija antes de correr: Codex responde, Gemini y Claude Haiku juzgan, nadie juzga a su familia, una sola corrida. Faltan dos huellas: el banco (I3) y el script final (Claude).

## Cierre de pendientes (Claude, antes de correr)
- correr_60c.py sha256 8169f9faab260d4fc940ea41c8b000a505a7d63125019412fab9834c9a495b87 (unico cambio vs correr_60b: canario neutro; probado en vivo por Claude con Codex aislado: A_nombre=NO_LO_CONOZCO, A_neutro=NO_HAY_TEXTO, B_neutro=primera linea de la skill).
- examen_60i.sh FINAL sha256 b055aac6e3a413b94665fde9c44ce1f024ad0f975ac22c4cc626a4779e5a662b (sin rm -rf).
- ORDEN_CODEX_60i_v2.txt sha256 f7eb4db22b1d8d26d78469b1585747de80c575ed974b87fb3499deab84b96feb (W=~/CABILU_WORKSPACE/e60i preparada; comando Gemini exacto).
- Skill v1.1 sha256 8b85e032391e6e44950f14682f8c43a30d2dbc4071f840c98c793bab9e0b96b7. Banco cbeae8ad4b696a8aaca239f261cb825a0e9669d57b20edd7cb04614f39b418d0 (no quemado: intentos 1 y 2 sin paneles ni veredictos).

- CORRECCION 2 (antes de correr): intento 3 se detuvo en la precondicion (sandbox bloqueo escribir $HOME/stat_antes.txt fuera de W). stat_antes/despues ahora van a $W. ORDEN v2 nuevo sha256 fbfb09f88337bf5e10fcacfe0ec5330a29ab8e50cc4500a92db2a7e01f8afd8a. Intento 3: 0 llamadas a modelos.

- NOTA (antes de repetir): intento 5 ABORTA CANARIO_BRAZO_A_CONOCE_EL_METODO, 0 paneles, 0 veredictos (el banco no se ve). Claude repitio las preguntas del canario de A 4 veces con Codex aislado: siempre NO_LO_CONOZCO / NO_HAY_TEXTO (variacion puntual del modelo, igual que Haiku en 60d). Regla declarada: un ABORTA del canario sin paneles no es un resultado; se registra y se repite la corrida sin cambiar nada.
