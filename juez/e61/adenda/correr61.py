"""Escalon 61: envoltura de r56/correr_metodo.py (98fde77e...) SIN modificarlo. uso: correr61.py correr|leer --config F
- AGOTADA en un brazo: se registra, se corre el otro brazo y se sigue; el caso queda INVALIDO (cadena incompleta).
- Interrupcion del entorno (STOP, MEMORIA, ERROR_CUOTA, proceso muerto): se repite una vez por cadena; a la segunda, la cadena queda cerrada y el caso INVALIDO.
- ~/STOP_AGENTES detiene igual que <raiz>/STOP_AGENTES.
- Escribe equidad_ok.json (antes de E2) y leer/Ei.json (al final)."""
import json,os,sys,hashlib,threading,time,signal
H=os.path.expanduser("~/CABILU_WORKSPACE/metodo_completo");sys.dont_write_bytecode=True;sys.path.insert(0,H+"/r56")
assert hashlib.sha256(open(H+"/r56/correr_metodo.py","rb").read()).hexdigest().startswith("98fde77ead9909ee")
import correr_metodo as CM
AQ=os.environ.get("E61_AQ",H+"/e61")
ENTORNO=("STOP","MEMORIA","ERROR_CUOTA")
class C61(CM.Corredor):
    def _bit(self):
        f=os.path.join(self.raiz,"bitacora.jsonl")
        return [json.loads(l) for l in open(f)] if os.path.exists(f) else []
    def interrupciones(self,k):
        b=self._bit();ini=sum(1 for x in b if x.get("inicio61")==k);fin=[x for x in b if x.get("fin61")==k]
        return (ini-len(fin))+sum(1 for x in fin if x["estado"] in ENTORNO)
    def sesion(self,i,a,n,tid,prompt):
        k="%s|%s"%(i,a);self.log(inicio61=k,n=n)
        r=super().sesion(i,a,n,tid,prompt)
        self.log(fin61=k,n=n,estado=r[0]);return r
    def cadena(self,i,a,en):
        k="%s|%s"%(i,a);ch=self.estado["cadenas"].get(k,{})
        if ch.get("completa"):return "OK"
        if self.interrupciones(k)>=2:return "INTERRUMPIDA_2"
        b=self._bit()
        if sum(1 for x in b if x.get("inicio61")==k)>sum(1 for x in b if x.get("fin61")==k) and not any(x.get("limpiada61")==k for x in b):
            self.archivar(i,a,"proceso muerto a media sesion")
            # conserva los intentos ya gastados; muerta en sesion 2 = el intento abierto no se cobra (igual que STOP)
            viejo=self.estado["cadenas"].get(k,{"intentos":0,"s1":None});en_s2=bool(viejo.get("s1") and viejo["s1"]["estado"]=="OK")
            self.estado["cadenas"][k]={"intentos":max(0,viejo["intentos"]-(1 if en_s2 else 0)),"s1":None,"s2":None,"thread_id":None,"completa":False}
            self.preparar(i);self.guardar();self.log(limpiada61=k)
        return super().cadena(i,a,en)
    def correr(self,ids,max_encargos=None):
        for i in ids:self.encargo(i)
        ok,res=self.verificar_equidad(ids)
        json.dump({"ok":bool(ok and all(res[i]["ok"] for i in ids)),"casos":{i:res[i]["ok"] for i in ids}},open(AQ+"/equidad_ok.json","w"),indent=1)
        if not ok:self.log(parada="EQUIDAD");return "EQUIDAD"
        try:
            for i in ids:
                en=self.encargo(i)
                for a in self.orden_brazos(i):
                    r=self.cadena(i,a,en)
                    if r in("AGOTADA","INTERRUMPIDA_2"):
                        self.log(caso_invalido=i,brazo=a,motivo=r);continue
                    if r!="OK":self.log(parada=r,encargo=i,brazo=a);return r
        finally:
            self.borrar_todas_cred();self.log(credenciales_sobrantes=self.sobrantes_cred())
        return "COMPLETO"
def main():
    cfg=json.load(open(sys.argv[sys.argv.index("--config")+1]));c=C61(cfg)
    if sys.argv[1]=="leer":
        os.makedirs(AQ+"/leer",exist_ok=True)
        for i in cfg["ids"]:json.dump(c.leer(i),open(AQ+"/leer/%s.json"%i,"w"),indent=1,ensure_ascii=False)
        return
    assert json.load(open(c.raiz+"/cuota_ensayo.json"))["decision"]=="CORRER" and cfg["ids"]==["E2","E3","E4","E5","E6","E7"]
    signal.signal(signal.SIGTERM,lambda *x:(_ for _ in ()).throw(KeyboardInterrupt()))
    def vig():
        while True:
            if os.path.exists(os.path.expanduser("~/STOP_AGENTES")):open(c.raiz+"/STOP_AGENTES","w").close()
            time.sleep(1)
    if os.path.exists(os.path.expanduser("~/STOP_AGENTES")):sys.exit("STOP")
    import subprocess
    v=subprocess.run(["pgrep","-fl","codex exec"],capture_output=True,text=True).stdout.strip().splitlines()
    c.log(pgrep_codex_exec=[x[:60] for x in v])
    if v:sys.exit("HAY CODEX EXEC VIVO: no se lanza")
    threading.Thread(target=vig,daemon=True).start()
    try:print(c.correr(cfg["ids"]))
    finally:c.borrar_todas_cred()
if __name__=="__main__":main()
