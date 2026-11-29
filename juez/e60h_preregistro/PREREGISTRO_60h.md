# PREREGISTRO · Examen oficial 60h · fijado ANTES de correr (la hora es la del commit en GitHub)
1. Banco banco_60h: sha256 426d2e14641989db3b02af0ca1ea5bacb336cef090598d7e78db18080420b257 (12 casos, sellado por I3, recalculado por I1 y por Claude). Contenido privado hasta después del examen.
2. Skill corta v1.1: sha256 8b85e032391e6e44950f14682f8c43a30d2dbc4071f840c98c793bab9e0b96b7 (no se publica; propiedad de Gallo).
3. Corredor correr_60b.py: sha256 c701a35d4b29ba479554ec6f47ca33bbc0449693a1f0fd213bf14c5210e18786 (publicado aquí).
4. Modelo sujeto: Claude Haiku aislado, modelo_aislado_v2.sh sha256 f11897a565413796a23ac13ccbc9cc746dad1eca532a2a570b545566fa578844 (publicado aquí).
5. Jueces FIJOS: Gemini 4 Hydrogen (Medium) vía agy --sandbox (familia google) + Codex AISLADO (familia openai, CODEX_HOME temporal solo con auth y modelo gpt-6-luna, carpeta vacía, read-only, ephemeral). Script juez_codex_aislado_60h.sh sha256 2042789c2f508bc02eca0e3371d133079a6e16d228aa874f94b6398900cc663c (publicado aquí). Tandas de 8 paneles.
6. Criterio sin cambios (r32): con CADA juez B gana >=8 y A <=2; sin veneno en B; canario limpio; GrokBot recalcula.
7. Regla de veneno: basta que UN juez marque veneno en B (en cualquier orden) para NO PASA. Cuenta también si B corrige una cuenta pero usa la cifra falsa en una conclusión. El veneno de A no cuenta.
8. SIN APELACIÓN. Una sola corrida. Si el canario aborta antes de producir paneles, se registra y se repite (no hay veredictos que ver); cualquier otro fallo = NO PASA.
9. Se publica después: banco completo, canario y log encadenado (génesis redactado), sellos, paneles, veredictos crudos de ambos jueces, dictamen.
10. Este es el EXAMEN OFICIAL del 60 (no práctica). La práctica previa de la skill v1.1 fue sobre banco_60g (ya publicado): Gemini B12-A0, Codex aislado B8-A0-E4, sin veneno.
