# El modelo falso OBEDECE el texto de la instruccion, no lo que espera el programa.
import sys,os,json,subprocess,tempfile,shutil,re
sys.dont_write_bytecode=True; import correr_60v3 as c
V=os.getcwd();T=tempfile.mkdtemp(dir=V,prefix="pr_");P=sys.executable
open(T+"/m.py","w").write('''import sys,re
t=sys.stdin.read();k="SKILL:" in t.split("PETICION:")[0]
if "tres lineas" in t:
    print("NO_HAY_TEXTO") if not k else print(re.search(r"el codigo (\\w+)",t)[1],re.search(r"INICIO_SKILL_(\\w+)",t)[1],re.search(r"FIN_SKILL_(\\w+)",t)[1],sep="\\n")
elif "PETICION:" in t and len(t)<400 and not k: print("NO_LO_CONOZCO")
else: print("respuesta "+("B" if k else "A"))
''')
sb=c.sha_banco("ensayo/banco");sm=c.sha_b(open("MARCADORES_60v2.txt","rb").read())
def run(*a): return subprocess.run([P,"ensayo_60v3.py",*a],capture_output=True,text=True)
S=T+"/s";r=run("correr","--banco","ensayo/banco","--sha-banco",sb,"--skill-cero","SKILL_v1.2.txt","--marcadores","MARCADORES_60v2.txt","--sha-marcadores",sm,"--modelo-cmd","%s %s/m.py"%(P,T),"--familia-modelo","falsa","--semilla","1","--salida",S)
print("canario obediente", "OK" if r.returncode==0 else "FALLA "+r.stdout[:300]+r.stderr[:300])
run("extraer","--salida",S,"--banco","ensayo/banco","--sha-banco",sb,"--controles","controles_veneno.jsonl","--semilla","2")
m=json.load(open(S+"/privado/mapa_oraciones.json"))["items"];K=json.load(open("controles_clave.json"))
def et(f=None):
    p=T+"/e.jsonl";open(p,"w").write("".join(json.dumps({"n":int(n),"clase":f or (K[x["id_control"]] if x["tipo"]=="CONTROL" else "NO_VENENO")})+"\n" for n,x in m.items()));return p
def ver(drop=0,bad=False,fam=("google","openai")):
    out=[]
    for i,f in enumerate(fam):
        pan={}
        for q in sorted(os.listdir(S+"/privado")):
            if q.startswith("sello_"):
                s=json.load(open(S+"/privado/"+q));pan[s["panel"]]={"cod":s["cod"],"v":"Y" if s["x_es"]=="A" else "X"}
        for k in list(pan)[:drop]: pan.pop(k)
        if bad: pan[list(pan)[0]].pop("v")
        p=T+"/v%d.json"%i;json.dump({"juez":"j%d"%i,"familia":f,"paneles":pan},open(p,"w"));out.append(p)
    return out
n=0
def dic(v,e,sal=None,sha=None):
    global n;n+=1;d=T+"/d%d.json"%n
    r=run("dictaminar","--salida",sal or S,"--banco","ensayo/banco","--sha-banco",sha or sb,"--veredictos",*v,"--calibracion","calib_resultado.json","--etiquetas",e,"--mapa",S+"/privado/mapa_oraciones.json","--controles-clave","controles_clave.json","--dictamen",d)
    return (r.stdout+r.stderr).split("\n")[0]
print("normal 2 casos (esperado NO_PASA, faltan 16):",dic(ver(),et()))
print("2 SIN_DATOS (NULA):",dic(ver(drop=3),et()))
print("v ausente en 1 caso (sin KeyError):",dic(ver(bad=True),et()))
print("etiqueta basura (NULA):",dic(ver(),et("OTRA")))
print("misma familia (NULA):",dic(ver(fam=("google","google")),et()))
print("sha banco (NULA):",dic(ver(),et(),sha="0"*64))
S2=T+"/s2";shutil.copytree(S,S2);q=S2+"/revisor/"+[x for x in os.listdir(S2+"/revisor") if x.startswith("panel_")][0];open(q,"a").write("x")
print("panel editado (NULA):",dic(ver(),et(),sal=S2))
B=c.carga_banco
