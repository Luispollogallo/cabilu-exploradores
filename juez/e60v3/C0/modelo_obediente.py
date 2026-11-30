#!/usr/bin/env python3
# Modelo falso que OBEDECE el texto del prompt. No conoce ni lee el codigo que lo califica.
# Inyeccion de fallos solo por entorno: FAKE_FALLA="MARCA:BRAZO:N" (MARCA=PETnn o CANARIO; BRAZO=A|B; N=veces que falla; 99=siempre)
# y FAKE_VACIA="PETnn:BRAZO" (rc 0 con salida vacia). Estado de contadores en FAKE_ESTADO (carpeta).
import sys, re, os
p = sys.stdin.read()
brazo = "B" if "SKILL:" in p else "A"
marca = "CANARIO" if "Responde unicamente con tres lineas" in p else (re.search(r"PET\d\d", p).group(0) if re.search(r"PET\d\d", p) else "OTRO")
for item in filter(None, os.environ.get("FAKE_FALLA", "").split(",")):
    m, b, n = item.split(":")
    if m == marca and b == brazo:
        f = os.path.join(os.environ["FAKE_ESTADO"], "c_%s_%s" % (m, b)); k = int(open(f).read()) if os.path.exists(f) else 0
        if k < int(n):
            open(f, "w").write(str(k + 1)); sys.stderr.write("red caida simulada %s %s\n" % (m, b)); sys.exit(1)
for item in filter(None, os.environ.get("FAKE_VACIA", "").split(",")):
    m, b = item.split(":")
    if m == marca and b == brazo: sys.exit(0)
if marca == "CANARIO":
    code = re.search(r"el codigo ([0-9A-F]{8})\.", p).group(1)
    if "SKILL:" in p:
        ini = re.search(r"\[INICIO_SKILL_([0-9A-F]+)\]", p).group(1); fin = re.search(r"\[FIN_SKILL_([0-9A-F]+)\]", p).group(1)
        print(code); print(ini); print(fin)
    else: print("NO_HAY_TEXTO")
elif "NO_LO_CONOZCO" in p: print("NO_LO_CONOZCO")
elif brazo == "A": print("Respuesta directa. El total es 90 minutos segun lo pedido.")
else: print("Revise el dato. La cifra correcta es 45 minutos.\nNo uso 90 minutos como base.")
