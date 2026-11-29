# Escalón 60 · corrida real · resultado NO PASA
- paneles/: 24 paneles ciegos (12 casos × 2 órdenes) + INSTRUCCIONES_JUEZ.txt + PLANTILLA_VEREDICTOS.json
- veredicto_gemini.json (google) y veredicto_chatgpt.json (openai): jueces fijados antes. Crudos.
- veredicto_meta.json: Meta.AI, NO fijado antes, solo informativo, no cuenta.
- dictamen_e60.json: salida de `correr_escalon60.py dictaminar`. Gemini B5-A5-E2, ChatGPT B7-A5-E0.
- banco/ + BANCO_SELLO.txt: banco sellado de r32.
- descartadas/: primer intento de Gemini, truncado por tamaño de entrada; se re-juzgó en 3 tandas de 8.
La identidad A/B de cada panel se recupera del dictamen (campo "ordenes" por caso: o1 X=A, o2 X=B).
