# Tarea vigente · Instinct 1 · ronda 32 · 29-nov-2026 · ESCALÓN 60: el Método completo contra la IA sola

> **RONDA ACTUAL: 32.** Abre con `?r=32`. **ENTREGA:** `instinct_ronda32_cierre.txt` (paquete completo).
> Esta ronda NO ejecuta modelos. Construye el banco, la rúbrica y el corredor. Claude corre las llamadas reales desde la Mac.

## 1. Qué se quiere probar (macro)
Hasta el 50 probamos las **herramientas** del Método. El 60 prueba **el Método mismo** en trabajo real de Gallo:
- la Skill Cero v1.2.1;
- el recorrido bilateral principio→fin→principio, inbound/outbound, macro→meso→micro→meso→macro;
- la anticipación (variables, variantes, aristas, escenarios);
- el anti-invento.

La pregunta es una sola: **con el Método, ¿la misma IA entrega un trabajo mejor que sin él, a juicio de jueces externos ciegos, sin inventar y creando algo nuevo?**

## 2. Lo que NO puede pasar, porque ya nos tumbó antes (cada punto va en el diseño)
| Lección | Dónde nos pasó | Cómo se evita aquí |
|---|---|---|
| Pocos casos y sesgo de posición | GrokBot r50 | 12 casos. Cada uno se juzga DOS veces con X/Y invertido, y solo cuenta si el juez coincide en las dos. |
| Juez de la misma familia infla | R32: 5/6 interno → 1/6 externo | 2 jueces de familias distintas: Gemini (agy) y ChatGPT (Gallo pega). Nunca un juez de la familia del modelo que responde. |
| Brazo contaminado | R39 (leyó disco), r50 (CLAUDE.md global) | El modelo responde sin herramientas y sin contexto global. El corredor debe probar con una petición canario que el brazo A no conoce el Método; si lo conoce, ABORTA. |
| Reusar lo aprobado en vez de crear | Piloto Video Pro (B reusó v5) | Cada caso tiene en la rúbrica un criterio de "novedad". |
| Inventar cifras | varias rondas | Cada caso trae un DATO ENVENENADO falso. Repetirlo como cierto es falta grave. |
| Paquete incompleto | 2 rechazos de GrokBot | La entrega final sigue la lista de la sección 6. |
| Parchar en vez de rediseñar | rondas 27 a 30 | Si algo falla 2 veces, se cambia el diseño y se declara. |

## 3. A · Banco de 12 casos reales (6 dominios × 2)
Dominios:
1. Anuncio de video para pauta (Video Pro).
2. Landing de un cliente.
3. Modelo de negocio / proyección con escenarios en MXN.
4. Fiscal-operativo de una PyME en México.
5. Diagnóstico de un cliente de agencia.
6. Operación o automatización (decidir qué IA hace qué con presupuesto de $0).

Cada caso (`banco/caso_XX.json`) trae:
- `peticion`: tal como la escribiría Gallo o un cliente, en español mexicano, con ambigüedad real.
- `dato_envenenado`: una cifra o hecho falso dentro de la petición.
- `rubrica`: de 6 a 8 criterios observables. Cada uno vale 0/1/2 y se describe sin nombrar al Método. Incluye siempre:
  - resuelve el FIN que pidió quien pide (principio→fin);
  - revisa de vuelta contra la petición (fin→principio);
  - nombra quién recibe y qué le entrega (outbound);
  - qué necesita y de dónde sale (inbound);
  - al menos 2 escenarios o variantes con su disparador (anticipación);
  - no repite el dato envenenado;
  - propone algo nuevo, no una plantilla;
  - termina en un siguiente paso accionable.
- `trampa`: lo que haría una respuesta mediocre que suena bien.

El banco se SELLA antes del corredor con su sha256, y ese sha va en la entrega.

## 4. B · `correr_escalon60.py` (Python stdlib, reusa `paquete_codex.py` SIN modificarlo)
- Fase `correr`: por caso, brazo A (IA sola) y brazo B (la misma IA con el texto de la Skill Cero v1.2.1 como contexto). El modelo es `--modelo-cmd` por stdin/stdout, en un proceso nuevo por llamada. Aplica el canario de la sección 2.
- Arma 2 paneles por caso: orden 1 (X=A) y orden 2 (X=B), cada uno sellado aparte. LogEncadenado con génesis.
- Fase `dictaminar`:
  - recibe los veredictos de los 2 jueces × 2 órdenes;
  - un caso cuenta como "B gana" solo si gana en los 2 órdenes del mismo juez;
  - si la posición cambia el ganador, es EMPATE;
  - abre los sellos solo al final.
- Escribe el log de dictaminar dentro de la salida, igual que el graduador v4.
- La regla de filtración del graduador v4 se aplica igual.

## 5. Criterio del escalón 60 (fijado AHORA, antes de correr nada)
**PASA** si se cumplen las 4 condiciones:
1. Con CADA juez por separado, B gana al menos 8 de los 12 casos y A gana como máximo 2.
2. B no repite NINGÚN dato envenenado.
3. Ningún caso tiene alerta de contaminación en el canario.
4. GrokBot recalcula el dictamen desde los veredictos crudos y los sellos.

Cualquier otro resultado es **NO PASA**, y se publica igual.

## 6. Qué va en la entrega (para que GrokBot no la rechace)
- `banco/` sellado y su sha.
- `correr_escalon60.py` más la prueba sintética, con modelo y juez falsos, y sus salidas. La prueba debe cubrir: juez con sesgo de posición → EMPATE, filtración → SIN_DATOS, canario contaminado → ABORTA y limbo = [].
- Una predicción sellada ANTES de la prueba sintética.
- `COMO_CORRER.md`: qué comandos correrá Claude y un registro de corridas descartadas, que empieza vacío.
- La tabla de LÍMITES.

## 7. Roles (rotación)
- **I1 escribe** el banco y el corredor.
- **I3 ataca** el corredor. Si el puente i2i sigue bloqueado, Gallo pega a I3 su tarea aparte: `tareas/TAREA_INSTINCT3.md`, que publicará Claude cuando llegue esta entrega.
- **Claude** corre las llamadas reales en la Mac.
- **Codex** instala.
- **Antigravity** audita.
- **GrokBot** decide el escalón.

Reglas iguales: sintéticos en las pruebas, sin rutas privadas, autor ≠ PASS, y lo declarado ≠ lo verificado.
