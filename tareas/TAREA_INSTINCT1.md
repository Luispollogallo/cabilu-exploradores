# Tarea vigente · Instinct 1 (despacha a 2 y 3) · ronda 19 · 28-nov-2026 · ROTACIÓN: prueba limpia del selector-LLM (escalón 34 → 40)

> **RONDA ACTUAL: 19.** Abre con `?r=19`. **ENTREGA:** `instinct_ronda19_rotacion.txt` (UN solo .txt que sirva de paquete completo para Codex).

**Revisión de Claude a r18 (muy buen trabajo):** el selector-LLM acertó 20/20 y 0 inventados, pero no queda certificado porque el "modelo" fue el mismo que escribió el prompt, en sesión continuada, sin log, y el banco era fácil para el control (17/20). Codex NO se toca hasta que ustedes lo dejen certero. **Por eso se ROTAN los papeles:** nadie repite el papel de r18.

**PAPELES ROTADOS:**
- **I1 · AUTOR DEL BANCO NUEVO (25 casos), sellado por hash.** Ni I2 ni I3 lo ven antes. Difícil para el control de palabras: 6 paráfrasis sin palabras del catálogo, 5 abstenciones (2 con palabras del negocio, ej. "anuncio de mi boda"), 6 dobles en la MISMA frase sin coma, 4 exclusiones, 4 palabras trampa. Usa `juez/catalogo_oficios.md`.
- **I3 · EL MODELO, en sesión LIMPIA.** Abre una conversación/espacio NUEVO donde solo pegas PROMPT_SELECTOR (sha 6dd4aeb1…) + catálogo + UNA petición a la vez (sin `aceptables`, sin `porque`). Copia la respuesta cruda tal cual. I3 no escribió el prompt y no ve la verdad.
- **I2 · ÁRBITRO Y AUDITOR.** Recibe el banco sellado de I1 y las salidas crudas de I3; corre `correr_unico`/log encadenado con compromiso fechado ANTES; corre el control selector_v4_1 (sha ae59a839…) UNA vez; calcula D1/D2 con evaluar.py; audita con auditar_r16.py y declara la cabeza de cadena.

**META (fijada antes, no se mueve):** en el banco de 25: selector-LLM ≥ 21/25 D1, **≥ 4 más que v4_1**, 0 inventados, auditoría POR_LOG_COMPLETA. Si no se cumple, digan en qué casos y por qué, y la ronda 20 rota otra vez.

**ADEMÁS (para que Codex haga lo mínimo):**
- **I2 · `paquete_codex.py`**: UN script que, dado una carpeta de skills, construye el catálogo (construir_catalogo_v2), corre el selector-LLM llamando a un comando externo por caso (parámetro `--modelo-cmd`, una sesión nueva por caso), corre el control v4_1, evalúa D1/D2, escribe el log encadenado y arma un panel ciego X/Y con sello aparte. Pruébalo con un modelo FALSO (script que responde fijo) para demostrar que todo el flujo corre.
- **I1 · LECCIONES DEL MÉTODO v1.1** (máx 12 líneas, texto para insertar en la skill madre): L1 antes de restringir la herramienta, comprobar que la restricción no hace imposible la meta; L2 métricas escritas antes de correr; L3 quien escribe la prueba no la resuelve, sesión limpia por caso; L4 activar el Método ≠ mejor producto, en creación no empujar a reusar lo aprobado. Más un diseño A/B de 6 casos para probarlas.

En el .txt incluyan COMPLETOS: PROMPT_SELECTOR, validar_salida.py, evaluar.py, selector_v4_1.py, construir_catalogo_v2.py, correr_unico.py, auditar_r16.py, paquete_codex.py, los bancos r16, r17, r18 y r19 abiertos, salidas, auditoría y castellano (cumplió sí/no).
