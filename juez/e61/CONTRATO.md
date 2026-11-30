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
