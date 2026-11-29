import sys,re,json
# lee panel_ciego de una candidata; X/Y -> puntaje por palabra clave. Solo ve el panel (no el sello).
rank={"ALTA":2,"MEDIA":1,"BAJA":0}
def pts(s):
    m=re.search(r"CALIDAD_(ALTA|MEDIA|BAJA)",s); return rank[m.group(1)]
out={}
for f in sys.argv[1:]:
    cand=re.search(r"panel_(.+)\.txt",f).group(1); v={}
    txt=open(f).read().split("\n")
    for i in range(0,len(txt)-2,3):
        cid=txt[i].split(" | ")[0]; X=txt[i+1];Y=txt[i+2]
        a,b=pts(X),pts(Y); v[cid]="EMPATE" if a==b else ("X" if a>b else "Y")
    out[cand]=v
print(json.dumps(out))
