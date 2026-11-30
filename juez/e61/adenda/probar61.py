import json,os,sys,tempfile
D=tempfile.mkdtemp();os.environ["E61_AQ"]=D
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import correr61 as K
cfg=json.load(open(sys.argv[1]));F=0
def nuevo(nom,plan):
    c=dict(cfg,raiz=D+"/"+nom);o=K.C61(c);o.pausa_cuota=lambda:False;o.mem_libre=lambda:90;o.copiar_sesiones_codex=lambda *a:None;reg=[]
    def ses(self,i,a,n,t,p):
        k=i+a;reg.append(k);s=plan.get(k,[]);e=s.pop(0) if s else "OK"
        if e=="MUERTO":raise KeyboardInterrupt
        f=os.path.join(self.brazo_dir(i,a),"eventos_s%d.jsonl"%n);open(f,"w").write(json.dumps({"t":1,"ev":{"type":"thread.started","thread_id":"T"}})+"\n");open(f[:-6]+".raw","w").write("x")
        return e,1.0,f
    K.CM.Corredor.sesion=ses;return o,reg
def t(n,x):
    global F;F+=not x;print("OK" if x else "FALLA",n)
I=cfg["ids"]
o,r=nuevo("a",{});t("todo bien COMPLETO 24",o.correr(I)=="COMPLETO" and len(r)==24)
t("equidad_ok escrito",json.load(open(D+"/equidad_ok.json"))["ok"])
o,r=nuevo("b",{"E3B":["ANULADA","ANULADA"]});t("agotada sigue y corre otro brazo",o.correr(I)=="COMPLETO" and r.count("E3B")==2 and r.count("E3A")==2 and r.count("E7A")==2)
t("caso incompleto",not o.estado["cadenas"]["E3|B"]["completa"])
o,r=nuevo("c",{"E3B":["ANULADA"]});t("una anulada repite",o.correr(I)=="COMPLETO" and o.estado["cadenas"]["E3|B"]["completa"])
pl={"E2B":["STOP","STOP"],"E2A":[]};o,r=nuevo("d",pl);x=o.correr(I);y=o.correr(I);z=o.correr(I);t("STOP una vez, a la segunda cerrada",(x,y,z)==("STOP","STOP","COMPLETO") and r.count("E2B")==2)
pl={"E2B":["MUERTO"]};o,r=nuevo("e",pl)
try:o.correr(I)
except KeyboardInterrupt:pass
o2=K.C61(o.c);o2.pausa_cuota=lambda:False;o2.mem_libre=lambda:90;t("proceso muerto una vez se repite",o2.correr(I)=="COMPLETO" and o2.estado["cadenas"]["E2|B"]["completa"])
pl={"E2B":["MUERTO","MUERTO"]};o,r=nuevo("f",pl)
for _ in "12":
    o=K.C61(o.c);o.pausa_cuota=lambda:False;o.mem_libre=lambda:90
    try:o.correr(I)
    except KeyboardInterrupt:pass
o=K.C61(o.c);o.pausa_cuota=lambda:False;o.mem_libre=lambda:90;t("muerto dos veces cerrada",o.correr(I)=="COMPLETO" and r.count("E2B")==2)
def rel(c):
    o=K.C61(c);o.pausa_cuota=lambda:False;o.mem_libre=lambda:90
    try:return o,o.correr(I)
    except KeyboardInterrupt:return o,"MUERTO"
def seq(nom,s):
    o,r=nuevo(nom,{"E2B":list(s)});x=""
    for _ in "1234":
        o,x=rel(o.c)
        if x=="COMPLETO":break
    return x,o.estado["cadenas"]["E2|B"],r.count("E2B"),[l for l in o._bit() if l.get("caso_invalido")=="E2"]
x,ch,n,inv=seq("g",["ANULADA","MUERTO","ANULADA","ANULADA"]);t("ANULADA,muerto,ANULADA = AGOTADA, sin tercera anulada",n==3 and not ch["completa"] and inv and inv[-1]["motivo"]=="AGOTADA")
x,ch,n,inv=seq("h",["ANULADA","MUERTO","ANULADA","OK","OK"]);t("ANULADA,muerto,ANULADA,OK = AGOTADA",n==3 and not ch["completa"] and inv[-1]["motivo"]=="AGOTADA")
x,ch,n,inv=seq("i",["ANULADA","MUERTO","OK","OK"]);t("ANULADA,muerto,OK = valida con 2 intentos",ch["completa"] and ch["intentos"]==2)
x,ch,n,inv=seq("j",["OK","MUERTO","OK","OK"]);t("muerta en sesion 2 se repite completa una vez",ch["completa"] and ch["intentos"]==1 and n==4)
x,ch,n,inv=seq("k",["ANULADA","OK","MUERTO","ANULADA","OK","OK"]);t("ANULADA,OK,muerto s2,ANULADA = AGOTADA",n==4 and not ch["completa"])
x,ch,n,inv=seq("l",["OK","MUERTO","MUERTO","OK","OK"]);t("muerto s2 y luego s1 = cerrada",n==3 and not ch["completa"])
x,ch,n,inv=seq("m",["ANULADA","STOP","MUERTO","OK","OK"]);t("STOP y muerto = cerrada",n==3 and not ch["completa"])
print("FALLAS",F)
