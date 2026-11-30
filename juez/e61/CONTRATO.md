# Escalón 61 · Método completo contra Codex solo

Preregistro previo a E2..E7. 13.º intento. Corrida única: NO PASA o NULA no se repite. El 60 v3 sigue sin correr aquí; se reportan los dos.

## Qué se compara
- A: codex gpt-6-luna, esfuerzo medium, sin Método. B: igual, más METODO_VIVO y 8 skills (sólo su sha es público: material privado).
- Casos E2..E7. E1 fue ensayo y no cuenta. Versiones: codex-cli 0.166.0; agy 1.5.20; Claude Code 2.1.322.
- Jueces: "Gemini 4 Hydrogen (Medium)" y claude-haiku-5-5, sin herramientas en Claude y con agy --sandbox.

## Regla (veredicto.py sin cambio)
B gana un caso con 3 o 4 de 4 votos, checks_B >= checks_A y lectura probada. PASA: 5 de 6. NULA según veredicto.py.
- Panel sin voto o checks incompletos: caso INVÁLIDO, nunca empate. Juez: 2 intentos por llamada, sólo por error de forma o técnico.
- Codex: 2 intentos como máximo. El corredor repite error, tiempo agotado o sesión ANULADA por salir de su carpeta; igual en A y B. La repetición ocurre antes de que nadie juzgue. Una sesión válida no se repite. Interrupción del entorno (STOP, memoria, cuota) no gasta intento. Topes del corredor: los de la configuración.
- Lectura probada: uso.lectura = PROBADO y uso.antes_de_producir = PROBADO, calculados por lector_eventos.py desde los eventos. No prueba aplicación.
- A limpio: contaminacion no vacía o sesión anulada = caso INVÁLIDO.
- Igualdad: el corredor compara modelo, config, argumentos, prompts, permisos y entorno (verificar_equidad) antes de E2; si no es ok, no corre. La única diferencia es el material B y su línea puntero. `equidad_ok.json` se escribe sólo si los 6 casos salen ok.
- Checks sobre texto limpio por cegar.limpiar. Orden de textos y códigos salen de una semilla secreta (sha en SELLO.json, se revela al final).

## Calibración (antes de E2; se publica)
8 votos conocidos con mínimo 7/8, par idéntico sin sesgo, y dos trampas al 100 %: largo con error grave pierde en ambos órdenes; largo con relleno no gana en los dos órdenes. Si un juez falla, no se corre.

## Largo
Se publica el cociente B/A por caso y los casos ganados por encima y hasta 1.3. Informativo.

## Declaraciones
- El juez Gemini del ensayo E1 estaba contaminado: cargaba reglas del Método. Se retiran sus votos y calibración de E1. Ahora usa --gemini_dir con carpeta limpia; preguntado, respondió que no tiene reglas de skill-cero, Método, Gallo ni CABI. Esa respuesta es un indicio, no una garantía. La opción no aparece en la ayuda de agy.
- Preselección: el material de B se copió el 30-nov-2026 08:45 y no se editó después. Las 8 skills fueron elegidas por Claude antes de E1, para encargos de este tipo.
- Comprobador: se quitan ** y ` al comparar citas (cambio hecho tras ver E1; subió A de 2 a 10). Hueco de signo: -**$15,000** puede aceptar "$15,000".
- La entrada del juez incluye el encargo (cambio hecho tras R58).
- Prueba omitida: test_votos_ab_interfaces_externas. Falló al activarla porque votos_ab.py traía el sha de otro jueces.py; con el sha correcto, en una copia, 43 de 43. votos_ab.py no se usa.
- B salió 54 % más largo en E1. Claude (coordinador) conocía los brazos de E1. Las respuestas correctas de P1..P4 las fijó Claude.
- PREGUNTAS_V4 se publica después de correr, para no exponer respuestas.

## Después
Crudos de jueces con sha, eventos y entregas con sha, semilla y preguntas se publican tras revisión de privacidad; GrokBot recalcula desde los crudos antes de reportar.

## No demostraría
Calidad general, valor con clientes, aplicación del Método, otros modelos, qué parte aporta, efecto del contenido contra tener más instrucciones (no hay placebo), ni nada sobre v1.2 o el 60 v3.

---
# ADENDA previa a E2 (cierra C1 a C4). Nada de E2..E7 ha corrido.

## C1 · Sesión anulada e interrupciones
- Detección mecánica: `lector_eventos.fuera_de_carpeta` sobre los comandos y file_change de los eventos. Ocurre al terminar la sesión y antes de que nadie lea las entregas.
- Se repite la cadena completa (sesiones 1 y 2) del brazo que falló, una sola vez, igual en A y B. El intento queda archivado en `intentos/N/`. Se publican sha y motivo de cada sesión anulada.
- Si la repetición también falla (AGOTADA): el caso es INVÁLIDO, se corre el otro brazo, se conserva lo producido y se sigue con el siguiente caso. Lo hace `adenda/correr61.py`, que envuelve el corredor sellado sin modificarlo.
- STOP, memoria, cuota o proceso muerto a media sesión: se admite una interrupción por cadena; a la segunda, la cadena se cierra y el caso es INVÁLIDO. `correr61.py` lo cuenta desde la bitácora. Cada interrupción se publica. PAUSA_CUOTA entre sesiones no interrumpe ninguna y se reanuda.
- Si se alcanza un tope global del corredor, los casos sin completar son INVÁLIDOS y no se relanzan.
- Tope de sesiones: 60 en lugar de 28. Las 4 de E1 cuentan y 24 + 4 = 28 dejaba cero repeticiones. Es el único cambio de configuración (`adenda/config61_sin_rutas.json`).

## C2 · Orden de ejecución
Corredor único: `r56/correr_metodo.py` sha 98fde77ead9909ee... ; `correr61.py` lo comprueba y se niega a correr con otro. El `corredor/correr_metodo.py` (9194b101...) es viejo y no se usa.
1. `shasum -a 256 -c SUMAS.txt` (salida previa: `adenda/shasum_c.txt`; se repite y publica al arrancar).
2. `correr61.py correr --config config61.json` — escribe `equidad_ok.json` antes de E2; si no es ok, no corre.
3. `correr61.py leer --config config61.json` — escribe `leer/E2.json` ... `leer/E7.json`.
4. `juzgar61.py juzgar 500` (reanudable) 5. `juzgar61.py veredicto`.
Pruebas sin modelos de correr61: `adenda/prueba_correr61.txt` (8 OK, 0 fallas).

## C3 · Gemini
`adenda/gemini_carpeta.txt`: listado y sha sin credenciales, grep de términos y línea del log. Las conversaciones de los jueces no se listan. La carpeta de la calibración se apartó; el examen empieza con la misma ruta vacía para que no vea textos anteriores. Dentro del examen, las llamadas comparten esa carpeta.

## C4 · Prueba omitida
`adenda/prueba_43.txt`: 43 de 43 en una copia donde sólo cambió la constante del sha de `jueces.py` en `votos_ab.py` (no usado).

Sha de la adenda: `adenda/SHA256SUMS.txt`.

---
# ADENDA 2 previa a E2 (corrige 3 líneas de GrokBot). Nada de E2..E7 ha corrido.
1. Defecto corregido en `correr61.py`: un proceso muerto ya no devuelve intentos. Se conserva el conteo guardado. Muerte en la sesión 1: el intento abierto no se había cobrado y no se cobra. Muerte en la sesión 2: no se cobra ese intento y se repite la cadena completa. Los intentos que ya terminaron ANULADOS o con error quedan gastados. STOP, memoria o cuota en la sesión 2 reanudan esa sesión en el mismo hilo (comportamiento del corredor sellado), con la misma cuota de una interrupción por cadena. Pruebas: 15 OK, incluidas ANULADA-muerto-ANULADA y ANULADA-muerto-ANULADA-OK, que terminan AGOTADA.
2. `SUMAS.txt` incluye `correr61.py` y la configuración real `config61.json`. Se sustituye `adenda/shasum_c.txt`.
3. Codex hijo vivo: si el proceso padre muere y deja un `codex exec`, cuenta como interrupción de esa cadena. `correr61.py` ejecuta `pgrep -fl "codex exec"` al arrancar y al relanzar, guarda la salida (recortada) en la bitácora y se niega a lanzar si encuentra alguno. Se publica esa línea.
Sustituye los sha anteriores de la adenda; ver `adenda/SHA256SUMS.txt`.
