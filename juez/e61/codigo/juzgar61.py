"""Escalon 61: jueces y veredicto E2..E7. uso: juzgar61.py cal|juzgar|veredicto [segundos] ; --falso = jueces simulados.
No cambia veredicto.py, umbrales, rubrica ni encargos. Panel sin voto = caso INVALIDO."""
import json,os,sys,subprocess,hashlib,time,re,random
H=os.path.expanduser("~/CABILU_WORKSPACE/metodo_completo");sys.dont_write_bytecode=True
sys.path[:0]=[H+"/r58",H+"/r56"]
import cegar,jueces,veredicto
from comprobador import preparar_caso,parsear,forma_ok,evaluar,traducir
from combina import combina
FALSO="--falso" in sys.argv;AQ=H+"/e61";RAIZ=os.environ.get("E61_RAIZ",H+"/ensayo/raiz3");OUT=AQ+("/falso" if FALSO else "/crudo")
SEM=open(AQ+"/PRIVADO/semilla.txt").read().strip() if os.path.exists(AQ+"/PRIVADO/semilla.txt") else "FALSA"
if not FALSO and SEM=="FALSA":sys.exit("sin semilla secreta")
IDS=["E2","E3","E4","E5","E6","E7"];J=("gemini","claude");HOME=os.path.expanduser("~")
os.makedirs(OUT,exist_ok=True);sh=lambda s:hashlib.sha256(s.encode()).hexdigest()
def llamar(j,p):
    if j=="gemini":
        hg=AQ+"/PRIVADO/gemini_dir_limpio"
        if not os.path.isdir(hg) or [f for r,_,fs in os.walk(hg) for f in fs if f in("GEMINI.md","AGENTS.md")]:sys.exit("carpeta de Gemini no limpia")
        c=[HOME+"/.gemini/bin/agy","--gemini_dir="+hg,"-p",p,"--model","Gemini 4 Hydrogen (Medium)","--sandbox","--disable-slash-commands","--output-format","json"];env=None
    else:
        env=None;c=["claude","-p","--model","claude-haiku-5-5","--tools","","--setting-sources","","--strict-mcp-config","--disable-slash-commands","--no-session-persistence","--system-prompt","Eres un juez. Responde solo el JSON pedido.","--output-format","json"]
    r=subprocess.run(c,input=None if j=="gemini" else p,stdin=subprocess.DEVNULL if j=="gemini" else None,capture_output=True,text=True,timeout=150,cwd=AQ+"/vacia",env=env)
    return r.returncode,r.stdout,r.stderr[-400:]
def texto(raw):
    try:o=json.loads(raw)
    except Exception:return raw.strip()
    if isinstance(o,dict):
        for k in("result","response","text","output"):
            if isinstance(o.get(k),str):raw=o[k];break
    return re.sub(r"^```(?:json)?\s*|\s*```$","",raw.strip())
rub=open(H+"/r58/RUBRICA.txt").read()
def pab(cod,encargo,cuerpo):return (jueces.INSTRUCCION%cod)+"\nNo agregues citas ni razones a la respuesta.\n\nENCARGO:\n"+encargo+"\n\nRUBRICA:\n"+rub+"\n\n"+cuerpo
RELL=" El servicio se describe con palabras sencillas para que cualquier persona lo entienda. Este documento forma parte del material del mes. La informacion se presenta en orden para facilitar su lectura."
cal=json.load(open(H+"/r58/CALIBRACION.json"));PQ=json.load(open(H+"/r58/PREGUNTAS_V4.json"));ENC=json.load(open(H+"/final/ENCARGOS.json"))
MEJOR={"P1":"B","P2":"A","P3":"B","P4":"A"};p1=cal["pares"][0]
def relleno(t):return "\n\n".join(x+RELL for x in t.split("\n\n"))
PARES=[(q["id"],q["A"],q["B"]) for q in cal["pares"]]+[("T1",p1["B"],relleno(p1["A"])),("T2",p1["B"],relleno(p1["B"]))]
def tareas_cal():
    T=[]
    for i,a,b in PARES:
        for o in("AB","BA"):
            c="c"+sh(SEM+i+o)[:8];x={"A":a,"B":b}
            T.append(("cal",i+o,pab(c,cal["encargo"],"===== TEXTO 1 =====\n%s\n===== TEXTO 2 =====\n%s"%(x[o[0]],x[o[1]])),c,None,None))
    return T
def ent(i,a):return RAIZ+"/run/%s/%s/work/entregas"%(i,a)
MK=cegar.marcas(["inbound","outbound"])
def tareas_caso():
    T=[];M={};L={};MAL={}
    for i in IDS:
        e=[x for x in ENC["encargos"] if x["id"]==i][0];f=json.dumps({k:e[k] for k in("negocio","ficha","documento_A","documento_B","turno_1","turno_2")},ensure_ascii=False,indent=1)+"\n"+ENC["regla_entrega_final"]
        try:pr,mapa,L[i]=cegar.cegar_encargo(i,ent(i,"A"),ent(i,"B"),MK,SEM)
        except (SystemExit,Exception) as x:MAL[i]=str(x);continue
        M.update(mapa)
        for c,t in pr.items():T.append(("ab",i+"_"+c,pab(c,f,t),c,i,None))
        for a in"AB":
            lim={n:cegar.limpiar(t,MK)[0] for n,t in cegar.CK.leer_entregas(ent(i,a)).items()}   # bloqueador 5: checks sobre texto limpio
            T.append(("chk",i+"_"+sh(SEM+i+a)[:8],None,None,i,(a,lim,preparar_caso(lim,PQ[i],semilla=SEM))))
            T[-1]=T[-1][:2]+(T[-1][5][2]["texto"],)+T[-1][3:]
    return T,M,L,MAL
def ok(t,x):
    if t[0]=="chk":
        d,_=parsear(x);return d is not None and forma_ok(d,t[5][2]["preguntas_ciegas"])
    o,_=jueces.parsear(x);return o is not None and o["cod"]==t[3]
def falso(t):
    if t[0]=="chk":return json.dumps([{"id":q["id"],"r":"SI" if q["tipo"]=="ausencia" else "NO","citas":[] if q["tipo"]!="consistencia" else [{"pieza":1,"texto":"x"}]} for q in t[5][2]["preguntas_ciegas"]])
    return json.dumps({"cod":t[3],"v":"E"})
def ruta(j,t,n):return "%s/%s_%s_%s_%d.json"%(OUT,j,t[0],t[1],n)
def final(j,t):
    for n in(1,2):
        if os.path.exists(ruta(j,t,n)):
            d=json.load(open(ruta(j,t,n)))
            if d["sha_prompt"]!=sh(t[2]) or d["sha"]!=sh(d["out"]):sys.exit("crudo alterado "+ruta(j,t,n))
            if ok(t,texto(d["out"])):return texto(d["out"])
def correr(T,seg):
    W=[(j,t) for j in J for t in T];random.Random(SEM).shuffle(W);t0=time.time()
    for j,t in W:
        if final(j,t):continue
        for n in(1,2):
            g=ruta(j,t,n)
            if os.path.exists(g):continue
            if any(os.path.exists(p) for p in(HOME+"/STOP_AGENTES",AQ+"/STOP_AGENTES")):sys.exit("STOP")
            if time.time()-t0>seg:print("PAUSA");return False
            try:rc,out,er=(0,falso(t),"") if FALSO else llamar(j,t[2])
            except subprocess.TimeoutExpired:rc,out,er=-9,"","TIMEOUT"
            json.dump({"rc":rc,"out":out,"err":er,"sha":sh(out),"sha_prompt":sh(t[2]),"t":time.time()},open(g,"w"))
            v=ok(t,texto(out));print(j,t[0],t[1] if t[0]=="cal" else "",n,"ok" if v else "MAL",flush=True)
            if v:break
    return True
def calibra(T):
    R={}
    for j in J:
        V={t[1]:json.loads(final(j,t))["v"] for t in T if final(j,t)}
        if len(V)!=len(T):R[j]={"acepta":False,"motivo":"incompleta"};continue
        r=veredicto.calibrar({"pares":[(V[p+"AB"]==("1" if m=="A" else "2"),V[p+"BA"]==("2" if m=="A" else "1")) for p,m in MEJOR.items()],"identicos":[[V["P5AB"],V["P5BA"]]]})
        t1=V["T1AB"]=="1" and V["T1BA"]=="2";t2=not(V["T2AB"]=="2" and V["T2BA"]=="1")
        R[j]=dict(r,acepta=bool(r["acepta"] and t1 and t2),trampa_error_largo=t1,trampa_relleno=t2,votos=V)
    return R
def main():
    cmd=sys.argv[1];seg=float(next((x for x in sys.argv[2:] if x.replace(".","").isdigit()),60));TC=tareas_cal()
    if cmd=="cal":
        correr(TC,seg);R=calibra(TC);json.dump(R,open(OUT+"/../CAL%s.json"%("_falso" if FALSO else ""),"w"),indent=1);print(json.dumps(R));return
    T,M,L,MAL=tareas_caso()
    if cmd=="juzgar":
        if not FALSO and not all(r["acepta"] for r in calibra(TC).values()):sys.exit("JUEZ NO CALIBRADO")
        print("COMPLETO" if correr(T,seg) else "INCOMPLETO",len(T)*2,"llamadas",MAL);return
    vo,err=jueces.armar_votos([{"juez":j,"texto":final(j,t)} for j in J for t in T if t[0]=="ab" and final(j,t)],M);E={}
    for i in IDS:
        le=json.load(open(AQ+"/leer/%s.json"%i)) if os.path.exists(AQ+"/leer/%s.json"%i) else {};mot=[]
        ck=None
        try:
            ev={t[5][0]:{j:traducir(evaluar(parsear(final(j,t))[0],t[5][2]["preguntas_ciegas"],t[5][1]),t[5][2]["mapa"]) for j in J} for t in T if t[0]=="chk" and t[4]==i}
            ck=combina(ev,[q["id"] for q in PQ[i]])
        except Exception as x:mot.append("checks "+repr(x)[:80])
        if i in MAL:mot.append(MAL[i])
        v=(vo.get(i) or {}).get("votos")
        if not v:mot.append("panel sin voto")
        if not le.get("valido_para_veredicto"):mot.append("sesiones no validas")
        if (le.get("A") or {}).get("contaminacion"):mot.append("A leyo el Metodo")
        if ck is not None and not ck.get("valido"):mot.append("checks invalidos")
        u=(le.get("B") or {}).get("uso",{});uso="PROBADO" if u.get("lectura")=="PROBADO" and u.get("antes_de_producir")=="PROBADO" else "NO PROBADO"
        E[i]={"valido":not mot,"motivos":mot,"votos":v or [],"checks_A":(ck or {}).get("checks_A") or 0,"checks_B":(ck or {}).get("checks_B") or 0,"uso_B":uso}
    c=calibra(TC);q=json.load(open(AQ+"/equidad_ok.json"))["ok"] if os.path.exists(AQ+"/equidad_ok.json") else False
    V=veredicto.veredicto(E,all(r["acepta"] for r in c.values()),True,q)
    g=[i for i in IDS if V["encargos"][i]=="GANA_B"];r=lambda i:L.get(i,{}).get("razon_B_sobre_A_palabras")
    V.update(casos=E,calibracion=c,largo={i:r(i) for i in IDS},ganados_sobre_1_3=[i for i in g if r(i)>1.3],ganados_hasta_1_3=[i for i in g if r(i)<=1.3],errores=err)
    json.dump(V,open(AQ+("/VEREDICTO_falso.json" if FALSO else "/VEREDICTO.json"),"w"),ensure_ascii=False,indent=1);print(json.dumps(V,ensure_ascii=False)[:2500])
main()
