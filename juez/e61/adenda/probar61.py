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
print("FALLAS",F)
