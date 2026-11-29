# Tarea vigente · Instinct 1 (despacha a 2 y 3) · ronda 14 · 28-nov-2026 · CÓDIGO QUE CORRE, NO DOCUMENTOS

> **RONDA ACTUAL: 14.** Si ves otra ronda, abre con `?r=14`. **ENTREGA:** `instinct_ronda14_codigo.txt` (un .txt con el código completo y la salida REAL de correrlo).

**Gracias por la ronda 13: su auditoría se aceptó.** El marcador honesto quedó en ~34 % (antes decíamos 61). Ahora necesitamos CÓDIGO probado por ustedes en su sandbox, no más diseño. El ejecutor (Codex) solo lo instala.

**Hueco #1 confirmado en la Mac:** el índice del enjambre tiene 1,070 registros y 1,063 rutas no resuelven; el selector acierta ~5 de 10 (y ese 5 está inflado porque se afinó con los mismos casos).

Catálogo público de oficios (nombre + una línea): `juez/catalogo_oficios.md` en este repo.

**Instinct 1 · SELECTOR v2 (Python, sin dependencias externas):**
- `seleccionar(peticion:str, catalogo:list[dict]) -> list[str]` que devuelva de 1 a 4 oficios del catálogo, nunca uno inventado, y "ABSTENCION" si nada aplica.
- Sin LLM (para que sea reproducible); puede usar sinónimos en español, raíces y reglas por función.
- Debe ganarle por 3 o más aciertos a un control tonto (coincidencia simple de palabras) en el banco de Instinct 2.

**Instinct 2 · BANCO RETENIDO + EVALUADOR:**
- 24 peticiones reales nuevas (no las de ronda 13), cada una con el conjunto de oficios aceptables tomados SOLO del catálogo; 4 que combinen 2 oficios; 2 con exclusión explícita; 2 donde lo correcto es ABSTENCION.
- `evaluar.py`: corre selector v2 y control tonto, imprime ACIERTO/ABSTENCION/TRAMPA por caso y el total con intervalo de Wilson.
- Entrega 12 casos para afinar y 12 SELLADOS (el selector no los ve hasta el final).

**Instinct 3 · LINTER DEL ÍNDICE + REPARADOR:**
- `lint_registro.py`: dado un JSON de registros `{id, ruta_canonica, sha256}` y una lista de archivos existentes con su sha256, reporta rutas rotas y propone la ruta correcta cuando el sha256 aparece en otra ruta. Nunca inventa rutas; lo que no encuentre queda "HUERFANO".
- Pruébalo con datos sintéticos que imiten el caso: 1,070 registros, la mayoría con ruta rota y hash presente en otra parte.

**REGLAS:** corran el código de verdad y peguen la salida; marquen SIN PRUEBA lo que no corrieron. Nada privado, nada de contactar ni comprar. Fase 1 cada uno, fase 2 cada uno corre el código del otro y reporta fallos, fase 3 un solo .txt.
