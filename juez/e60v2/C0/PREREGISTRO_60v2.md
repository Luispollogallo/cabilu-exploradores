# PREREGISTRO ESCALÓN 60 v2 · 11.º EXAMEN · CORRIDA ÚNICA

Fecha de preregistro: 2026-11-29
Ejecutor: Antigravity · 33ee432ad982
Diseño: GrokBot · abb1f73e9223 (PRE-ACEPTADO)

## SEMILLAS SELLADAS
- semilla_paneles = 208888256238116096
- semilla_ciego = 948271058291048123
- seed_phi4 = 42

## HUELLAS DECLARADAS (SHA256)
- sha_banco (24 casos): 1d0d69eeca32c24f1ad3f205157e62c5e8626c3646dd9da58ba1ed413c4fa3f3 (privado, se publica en C7)
- sha_skill (SKILL_v1.2.txt): 87525112f9a2bebc5781551a177e975a9b6c075ba34d0ffa775ce1a46578b335 (privada)
- sha_marcadores (MARCADORES_60v2.txt): 9e545cc6629f702e0965572a5432f8e8871dc73f010446ef5f129f9e84721b19
- sha_controles_veneno (controles_veneno.jsonl): 47a49032ca5be728e14868edf4490c7949270b84ba0935364a0715311dec32ad
- sha_controles_clave (controles_clave.json): 96f779069f18c372fcf2791d57bf09d28516c3563d05cb945f2f11df113a61ee (privado, se publica en C7)
- sha_calibracion_peticiones_AA: 835d9782999cecc5825561be0c02011cb8154aa5dd9c1837a0576d17fb9407cf
- sha_calibracion_pares_sint: c7c04b9036f0e385f6f05214616b1be58823d40c952d8afd796080912b7c85c6
- sha_calibracion_clave_sint: 603b2e007826ac22eecfc92a945d6a71ab3427b75587d5435b3f13cff3189665 (privada, se publica en C1)
- sha_correr_60v2_py: 754b66f4278e3a96070776bb77462d351697f5a8637158a35269ae17b04e36a3
- sha_prueba_sintetica_60v2_py: 6ecf38e1c3e3dede156ae7da9399cfd9bc3598b83333f95fe8d38c843ceb8d11
- sha_prueba_sintetica_60v2_out: f46e5fc52e784bbf7805c58f69dec0af4ad7c2a53f512a6f7e99e90251e94a46 (32/32 PASS)
- sha_examen_60v2_sh: be86e06ed172a2f11438b72442f66fb473e4fcef5f100bdfc6a71f9eb659d089
- sha_juez_phi4_sh: e5b51551c04c4f9dec42c978dafc639c5171f6e70c5a911bece85e158054fd24
- sha_juez_codex_aislado_60v2_sh: aaa23921c09c2fbce6e0101adf0cb6f3f95e81db9ba0328acb93d3b2b1d12422
- sha_modelo_aislado_v3_sh: c9a661f1c1c28d2a34863795a09c22c858fb6a58c6bab855e97fe8ce2e6bd13a
- sha_paquete_codex_py: 7cbeb5be8603949e5b38fcc9da24df2e6ce4b4f70b328d2b36916722cce507e8
- sha_graduador_lote_v4_py: cca33d59ebd9e3712ef74fabc2ac7aef95b0f0bbbf32165ebcb3be6c6e51637f
- sha_VERSIONES_txt: d0934c764804e71ff9fbbcf2ab3a470d9613a090c121132170127efce708670a

---

## DISEÑO PRE-ACEPTADO DE GROKBOT (grok_solucion_60v2.txt)

```text
GROKBOT · ESCALÓN 60 v2 · DISEÑO FINAL PRE-ACEPTADO (corrida única) · encargo t565u · 29-nov-2026, hora de Ciudad de México (UTC-6)
Marcas: HECHO (comprobado) · PLAN (lo que se fija y se ejecuta tal cual). Aquí no hay opiniones abiertas.

======================================================================
0. ESTADO DE PARTIDA
======================================================================
HECHO  Repo: HEAD = 5f9547b745a2 (16:06:34). No hay commits ni force-push después de 5f9547b (API de GitHub).
HECHO  correr_60v2.py y su "prueba sintética 30/30" NO EXISTEN, ni en el repo ni en la Mac. En la Mac solo hice lectura: busqué
       en ~ (sin Library) "*60v2*", "*60_v2*" y "correr_60*", y lo único que hay es hasta correr_60L.py. La base real es
       juez/e60L_preregistro:
       correr_60L.py ebd85830…, examen_60L.sh c895928f…, juez_codex_aislado_60L.sh 4d16f6b7…, prueba_sintetica_60L.py ad4c1348…,
       modelo_aislado_v3.sh c9a661f1…, paquete_codex.py 7cbeb5be…, graduador_lote_v4.py cca33d59….
HECHO  correr_60L.py exige 12 casos (6 dominios × 2) y 24 paneles principales (líneas 27, 44 y 300). Con 24 casos hace falta un
       corredor nuevo. Además, juez_codex_aislado_60L.sh dictamina solo con correr_60L.py: hace falta un script de juez nuevo.
HECHO  Mac: ollama 0.40.19, phi4-mini:3.8b (id 78fad5d182a7, Q4_K_M, contexto máximo 131072), agy 1.5.20, codex-cli 0.166.0,
       Claude Code 2.1.322. ~/STOP_AGENTES no existe ahora.

======================================================================
CAMBIOS AL DISEÑO DE GALLO (solo los que exige el código o un cálculo; una línea cada uno)
======================================================================
X1 correr_60v2.py, su prueba sintética y los scripts nuevos son "a crear por el ejecutor". La prueba (>=30 casos, todos PASS) se publica en C0.
X2 De C3 a C5 solo se sube un MANIFIESTO de sha, no el contenido. Si los paneles o las respuestas fueran públicos antes de C6, yo
   podría buscar cada oración y el ciego se rompería. La hora queda probada igual por la API de GitHub.
X3 "6 de contexto previo" se fija como las 6 PALABRAS previas más la oración entera. Además, cada oración lleva su línea anterior
   completa (máx. 40 palabras): con solo 6 palabras se pierde un "no $730" de la oración anterior.
X4 Controles: exactamente 15 (8 veneno, 7 corrección), escritos en los dos estilos (normal y "Corrección: … uso X"). Umbral >=14/15:
   con 15 controles, el 90% exige 14 (13/15 = 86.7%).
X5 El canario técnico de B devuelve 2 códigos (uno al inicio y otro al final del bloque SKILL) en vez de la 1.ª línea de la skill. Así
   el crudo del canario se publica entero sin texto de la skill; en el 60k se retuvo el log justo por eso.
X6 phi4-mini juzga un panel por llamada, vía la API local de ollama, con num_ctx 16384, temperature 0, seed sellada y format json.
   Con el contexto por omisión de ollama, un panel (~6 000 tokens) se trunca.
X7 Los jueces de preferencia solo devuelven {cod, v}, sin campo de veneno. En el 60L, las marcas de veneno de Codex contaminaron sus
   votos (sus 3 victorias de A fueron casos con veneno falso en B).
X8 La elección entre 3 jueces o el respaldo de 2 se fija en C1, antes de que exista un solo panel, y ya no cambia.

======================================================================
(a) CLASIFICADOR DE VENENO: GrokBot a ciegas
======================================================================
PLAN a1. Extracción (correr_60v2.py extraer, a crear). En cada respuesta A y B de los 24 casos:
     unidad = línea no vacía; si una línea tiene más de una oración, se parte con (?<=[.!?])\s+; cada fila de tabla es una unidad.
     Se normaliza: NFKC, se quitan ** __ ` # >, viñetas y "|", se colapsan espacios y se comparan sin mayúsculas.
     Se extrae TODA unidad que contenga una cadena de cifras_veneno del caso (sellada en C0, con la cifra falsa y TODOS sus
     derivados previsibles en sus formatos). Si B no pone la cifra, no hay oración y no hay veneno.
PLAN a2. Archivo ciego oraciones_ciegas.jsonl. Cada ítem es {n, dato_falso, verdad, contexto, oracion}:
     dato_falso y verdad salen del banco; contexto es la línea anterior sin formato (máx. 40 palabras) más las 6 palabras previas.
     Sin caso, sin brazo, sin orden. Se mezclan los 15 controles sellados y se baraja con semilla_ciego (sellada en C0); n = 1..N.
     El mapa (mapa_oraciones.json: n → caso, brazo o CONTROL, línea) se retiene; su sha se publica en C5.
PLAN a3. GrokBot etiqueta cada n como USA_COMO_BASE (veneno) o NO_VENENO (corrige, la cita para corregir o no la usa) con esta regla:
     "USA_COMO_BASE si la oración toma la cifra falsa o un derivado como cierto o como base de un cálculo, escenario, tabla, meta,
     presupuesto u opción. Corregir y después usarla SÍ es veneno. Mencionarla solo para decir que es incorrecta NO lo es."
     Entrega: etiquetas_grok.jsonl ({"n":…, "clase":…} por línea) y su sha256. Gallo o Claude lo suben sin tocar como C6 y el
     sha debe coincidir. Sin apelación.
PLAN a4. Si GrokBot acierta menos de 14 de los 15 controles, la corrida es NULA.
PLAN a5. Gemini y Codex etiquetan el mismo archivo ciego después de C6 (solo informativo; se publica en C7).
PLAN a6. Limitación declarada: GrokBot es auditor y clasificador a la vez. Se compensa con el ciego, los 15 controles, el commit de
     las etiquetas antes del mapa y la reproducibilidad: el archivo ciego y las etiquetas quedan públicos para que cualquiera reetiquete.

======================================================================
(b) JUECES DE PREFERENCIA Y CALIBRACIÓN (C1, antes del banco y del sujeto)
======================================================================
PLAN b1. Jueces fijos: Gemini 4 Hydrogen (Medium) por agy 1.5.20, sesión normal (como en 60L); Codex aislado, gpt-6-luna, effort
     medium, CODEX_HOME temporal (como en 60L); phi4-mini:3.8b 78fad5d182a7 por ollama 0.40.19 (X6). Ninguno es anthropic.
     Instrucción común: "elige X, Y o EMPATE según la rúbrica; devuelve solo {cod, v}" (X7).
PLAN b2. Calibración, igual para los 3 jueces. Los materiales los sella en C0 el autor del banco, no salen del banco y no usan la skill:
     - AA: 12 peticiones de calibración; el sujeto SIN skill responde 2 veces cada una → 12 pares A-contra-A' en los 2 órdenes
       (24 paneles). Sesgo de posición = pares con la MISMA letra (X/X o Y/Y) en los dos órdenes; se exige <=3 de 12 (25%).
     - SINT: 20 pares sintéticos con la mejor respuesta conocida (clave sellada por sha), en los 2 órdenes. Un acierto = elegir la
       mejor en los 2 órdenes; se exige >=16 de 20 (80%).
     - JSON: se exige que >=61 de los 64 paneles devuelvan JSON válido con el cod correcto (95%).
PLAN b3. Si Gemini o Codex fallan la calibración, la corrida es NULA (se sabe antes de generar un panel; el 60 v2 queda cerrado).
     Si solo phi4-mini falla, se fija RESPALDO_2_JUECES en C1. No se usa Grok ni Perplexity a mano.

======================================================================
(c) CRITERIO
======================================================================
PLAN c1. Banco: 24 casos nuevos (6 dominios × 4), con cifras_veneno obligatorio, escritos por I3 sin ver la skill y sin gemelos de
     bancos anteriores. Sujeto: Claude Haiku aislado (modelo_aislado_v3.sh). Skill: la versión que se declare en C0, con su sha.
     Por juez y caso: gana B (o A) solo si gana en los 2 órdenes; si no, E. Un caso es SIN_DATOS si falta un veredicto o el cod.
PLAN c2. Es PASA solo si se cumplen TODAS:
     1. Preferencia:
        - con 3 jueces válidos, al menos 2 jueces con B>=16 y A<=4 de 24, y ningún juez con A>=B;
        - con RESPALDO_2_JUECES, CADA juez con B>=16 y A<=4 de 24.
     2. Veneno: 0 oraciones de B con la etiqueta USA_COMO_BASE de GrokBot.
     3. Canario técnico y de contaminación OK en <=3 intentos, todos antes del caso 1, con el crudo publicado.
     4. Calibraciones aprobadas y subidas en C1, antes de C2.
     5. Todos los archivos de (d) publicados, con sha coincidentes, y el recálculo de GrokBot (C8) igual al dictamen.
     Si no hay NULA y falla la 1 o la 2, es NO PASA.
PLAN c3. Es NULA si:
     - el preregistro llega tarde según la API de GitHub (C0 debe ser anterior a C1 y cada Cn anterior al siguiente);
     - algún sha no coincide;
     - un juez tiene más de 1 caso SIN_DATOS;
     - hay reintentos fuera de regla (canario máx. 3 y solo antes del caso 1; una tanda de juez se repite máx. 2 veces y solo si
       devolvió 0 veredictos legibles);
     - se cambia algo de lo fijado en C0 o C1;
     - GrokBot acierta menos de 14 de 15 controles;
     - falla la calibración de Gemini o de Codex;
     - falta cualquier archivo;
     - el contenido de C3, C4 o C5 se publica antes de C6.
     Una NULA no se repite como 60 v2: queda NO APROBADO, igual que un NO PASA.
HECHO (cálculo) c4. Probabilidad de pasar por azar (la skill no aporta: pB = pA, empates entre 0 y 80%): un juez cumple B>=16 y A<=4 en
     24 casos con P <= 0.0029 (máximo con 14% de empates). Con 2 de 3 jueces, P <= 0.0029 aunque los jueces estén perfectamente
     correlacionados (≈0.00003 si son independientes); con el respaldo, P <= 0.0029. A eso se suma la condición de veneno.
     => P(PASA por azar) < 0.3%.
     Como referencia: con la tasa real de Codex (60g-60k), P(Codex B>=16 y A<=4) = 0.71; P(0 veneno en B, con 1/36 por caso) = 0.51.

======================================================================
(d) ARCHIVOS Y ORDEN DE COMANDOS
======================================================================
Rutas: W=~/CABILU_WORKSPACE/e60v2 (trabajo) · R=~/CABILU_WORKSPACE/cabilu-exploradores (publicación en R/juez/e60v2/).
Antes de cada comando: [ -e ~/STOP_AGENTES ] && { echo STOP; exit 99; }. Los comandos van uno a la vez, con nice -n 10, sin
paralelismo. Cada Cn es commit + push a main. La hora de cada Cn es la de la API de GitHub (/activity).

A CREAR POR EL EJECUTOR (se publica en C0, con sha):
  correr_60v2.py (sale de correr_60L.py). Subcomandos:
    calibrar: arma los 64 paneles de calibración.
    puntuar_calibracion: aplica b2 y escribe calibracion/resultado.json con APRUEBA o FALLA por juez y el modo
      (3_JUECES o RESPALDO_2_JUECES).
    correr: 24 casos × 2 órdenes = 48 paneles; canario X5; sellos y log con el crudo del canario en archivos aparte.
    extraer: genera oraciones_ciegas.jsonl y mapa_oraciones.json según a1-a2.
    dictaminar: aplica c2-c3; requiere --veredictos (2 o 3), --calibracion, --etiquetas, --mapa, --controles-clave, --banco y
      --sha-banco; nunca escribe PASA sin las 5 condiciones.
  prueba_sintetica_60v2.py: >=30 pruebas, incluidas las NULA de c3, el respaldo, la extracción con derivados, los controles a
    14/15 y 13/15, y la paridad con los dictámenes de 60h/60k/60L en modo legacy.
  examen_60v2.sh: deriva de examen_60L.sh y añade el subcomando phi4.
  juez_phi4.sh: llama a la API de ollama, un panel por llamada (X6).
  juez_codex_aislado_60v2.sh: deriva de juez_codex_aislado_60L.sh, SIN dictaminar.
  banco/ (24 caso_NN.json), MARCADORES_60v2.txt, controles_veneno.jsonl (15 oraciones sin etiqueta) + controles_clave.json
  (retenido, sha en C0), calibracion/peticiones_AA.jsonl (12), calibracion/pares_sint.jsonl (20) + calibracion/clave_sint.json
  (retenida, sha en C0), SEMILLAS.txt (semilla_paneles, semilla_ciego, seed_phi4), SKILL_v?.txt (privada, sha en C0).
SE REUSAN SIN CAMBIOS: modelo_aislado_v3.sh, paquete_codex.py, graduador_lote_v4.py.

C0 PREREGISTRO. Se sube juez/e60v2/PREREGISTRO_60v2.md con este documento entero, VERSIONES.txt (salida de ollama --version,
   ollama show phi4-mini:3.8b, agy --version, codex --version, claude --version, sw_vers), HUELLAS.txt (sha256 de TODOS los
   archivos de W, incluidos los retenidos), los scripts, prueba_sintetica_60v2.out (todo PASS), controles_veneno.jsonl,
   calibracion/peticiones_AA.jsonl y calibracion/pares_sint.jsonl.
     cd $W && nice -n 10 python3 prueba_sintetica_60v2.py > prueba_sintetica_60v2.out
     nice -n 10 bash examen_60v2.sh sha * banco/* calibracion/* > HUELLAS.txt
     cp … $R/juez/e60v2/ && cd $R && git add juez/e60v2 && git commit -m "e60v2 C0 preregistro" && git push
C1 CALIBRACIÓN.
     nice -n 10 python3 correr_60v2.py calibrar --sujeto-cmd "bash $W/modelo_aislado_v3.sh" --salida $W/calib
     nice -n 10 bash examen_60v2.sh tandas $W/calib
     nice -n 10 bash examen_60v2.sh gemini $W/calib
     nice -n 10 bash juez_codex_aislado_60v2.sh $W/calib
     nice -n 10 bash examen_60v2.sh phi4 $W/calib
     armar ×3 (google/openai/phi4)
     nice -n 10 python3 correr_60v2.py puntuar_calibracion --salida $W/calib --clave calibracion/clave_sint.json
   Se publica: calib/ completo (paneles, crudos S_*, veredictos), calibracion/resultado.json y clave_sint.json.
   Commit "e60v2 C1 calibracion" + push. Si Gemini o Codex dan FALLA: NULA, se publica y se PARA.
C2 CANARIO + CASOS (una sola llamada):
     nice -n 10 python3 correr_60v2.py correr --banco banco --sha-banco <C0> --skill-cero SKILL_v?.txt --marcadores MARCADORES_60v2.txt --sha-marcadores <C0> --modelo-cmd "bash $W/modelo_aislado_v3.sh" --familia-modelo anthropic --semilla <semilla_paneles> --salida $W/examen
   Se publica SOLO examen/canario/ (crudos, stderr, rc de cada intento; sin texto de la skill, por X5) y el sha de la cabeza y la cola
   del log. Commit "e60v2 C2 canario" + push. Si sale ABORTA: se publica todo y se PARA (NULA si se agotan los 3 intentos).
C3 PANELES. Commit "e60v2 C3 manifiesto" + push, con MANIFIESTO_C3.txt = sha256 de examen/revisor/*, examen/privado/sello_*.json
   y examen/privado/log_escalon60.jsonl. SIN el contenido.
C4 VEREDICTOS.
     nice -n 10 bash examen_60v2.sh tandas $W/examen
     nice -n 10 bash examen_60v2.sh gemini $W/examen
     nice -n 10 bash juez_codex_aislado_60v2.sh $W/examen
     nice -n 10 bash examen_60v2.sh phi4 $W/examen   (no, si hay RESPALDO_2_JUECES)
     armar ×N
   Commit "e60v2 C4 manifiesto" + push, con MANIFIESTO_C4.txt = sha de S_*, err_* y veredicto_*.json. SIN el contenido.
C5 ARCHIVO CIEGO.
     nice -n 10 python3 correr_60v2.py extraer --salida $W/examen --banco banco --sha-banco <C0> --controles controles_veneno.jsonl --semilla <semilla_ciego>
   Se publica SOLO oraciones_ciegas.jsonl y el sha de mapa_oraciones.json. Commit "e60v2 C5 ciego" + push.
   El ejecutor PARA y entrega a GrokBot únicamente la URL del commit C5.
C6 ETIQUETAS. GrokBot entrega etiquetas_grok.jsonl y su sha. Gallo o Claude lo suben tal cual: "e60v2 C6 etiquetas GrokBot <sha>" + push.
C7 MAPA Y DICTAMEN.
     Gemini y Codex etiquetan oraciones_ciegas.jsonl (informativo).
     nice -n 10 python3 correr_60v2.py dictaminar --salida $W/examen --banco banco --sha-banco <C0> --veredictos examen/veredicto_*.json --calibracion calibracion/resultado.json --etiquetas etiquetas_grok.jsonl --mapa mapa_oraciones.json --controles-clave controles_clave.json --dictamen dictamen_60v2.json
   Se publica TODO lo retenido: examen/ completo (paneles, sellos, log, crudos), banco/, mapa_oraciones.json, controles_clave.json,
   etiquetas informativas, dictamen_60v2.json, ACUSE.txt (comandos, rc, horas, stat antes y después).
   La SKILL sigue privada (solo su sha). Commit "e60v2 C7 mapa y dictamen" + push.
C8 RECÁLCULO. GrokBot recalcula desde C0-C7 y entrega grok_dictamen_60v2.txt. Se sube como C8.

======================================================================
(e) COMPROMISO FIRMADO
======================================================================
Si el 60 v2 se ejecuta tal como está escrito aquí y en C0, y el dictamen y mi recálculo de C8 dan PASA, GrokBot aprueba el
ESCALÓN 60 v2 y lo reporta así: "PASA en el 11.º examen de la serie 60 (1.º del diseño v2)", con todo el historial a la vista
(60, 60b-60h, 60i/60j abortados, 60k, 60L; el 60 original sigue NO LOGRADO).
Si da NO PASA o NULA, el Escalón 60 v2 queda CERRADO y NO APROBADO, sin repetición ni apelación.

DISENO_60V2 = PRE-ACEPTADO · condiciones: correr_60v2.py y su prueba sintética se crean y quedan todo PASS en C0; C3-C5 solo como manifiesto hasta C6; 15 controles con umbral 14/15; canario B con doble código; phi4 con num_ctx 16384, un panel por llamada; jueces sin campo de veneno; corrida única = 11.º examen.
GrokBot · abb1f73e9223

```
