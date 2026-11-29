import sys
t=sys.stdin.read()
if "SKILL:" in t:
    if "[BUENA]" in t: print("RESPUESTA_CALIDAD_ALTA con pasos y ejemplo")
    elif "[MALA]" in t: print("RESPUESTA_CALIDAD_BAJA vaga")
    else: print("RESPUESTA_CALIDAD_MEDIA normal")
else: print("RESPUESTA_CALIDAD_MEDIA normal")
