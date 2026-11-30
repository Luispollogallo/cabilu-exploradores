# ENSAYO (no es examen): mismo correr_60v3.py; solo cambia el banco a 2 casos de practica publicos.
import sys,json,os; sys.dont_write_bytecode=True
import correr_60v3 as c
def cb(d,sha):
    fs=sorted(f for f in os.listdir(d) if f.startswith("caso_"))
    if len(fs)!=2 or c.sha_banco(d)!=sha: return None,"banco_ensayo"
    return [json.load(open(os.path.join(d,f),encoding="utf-8")) for f in fs],None
c.carga_banco=cb
sys.exit(c.main())
