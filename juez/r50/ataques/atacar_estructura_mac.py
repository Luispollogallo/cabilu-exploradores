#!/usr/bin/env python3
"""Claude en rol I3 (R29): casos de estructura del git-dir contra el empacador. Marcadores inocuos; lectura fuera = objeto en otro repo."""
import sys,os,subprocess,tempfile,json,shutil
PKG,VINC,E=os.path.abspath(sys.argv[1]),sys.argv[2],os.path.abspath(sys.argv[3]); T=tempfile.mkdtemp(prefix="r29e_")
ENV=dict(os.environ,GIT_CONFIG_NOSYSTEM="1",HOME="/nonexistent",GIT_AUTHOR_NAME="x",GIT_AUTHOR_EMAIL="x"+"@"+"x.invalid",GIT_COMMITTER_NAME="x",GIT_COMMITTER_EMAIL="x"+"@"+"x.invalid",GIT_COMMITTER_DATE="2020-01-01T00:00:00Z",GIT_AUTHOR_DATE="2020-01-01T00:00:00Z")
def g(c,*a): return subprocess.run(["git",*a],cwd=c,env=ENV,capture_output=True,text=True)
ext=os.path.join(T,"externo"); os.makedirs(ext); g(ext,"init","-q"); g(ext,"commit","-q","--allow-empty","-m","viejo"); H=g(ext,"rev-parse","HEAD").stdout.strip()
def nuevo(n): r=os.path.join(T,n); os.makedirs(r); g(r,"init","-q"); return r
def emp(n,r,h):
    d=os.path.join(T,"p"+n); shutil.copytree(PKG,d); p=d+"/AFIRMACIONES.md"; t=open(p).read(); open(p,"w").write(t.replace(VINC,h))
    q=subprocess.run([sys.executable,E,d,"--zip",os.path.join(T,n+".zip"),"--repo",r],capture_output=True,text=True)
    try: return [x["codigo"] for x in json.loads(q.stdout)["fallos"] if x["codigo"].startswith("COMPROMISO")]
    except Exception: return "NO_JSON "+q.stderr[-80:]
r=nuevo("alt"); open(r+"/.git/objects/info/alternates","w").write(ext+"/.git/objects\n"); print("%-40s %s"%("alternates hacia repo externo",emp("alt",r,H)))
r=nuevo("halt"); open(r+"/.git/objects/info/http-alternates","w").write("http://x.invalid/\n"); print("%-40s %s"%("http-alternates",emp("halt",r,H)))
r=os.path.join(T,"gitfile"); os.makedirs(r); open(r+"/.git","w").write("gitdir: %s/.git\n"%ext); print("%-40s %s"%(".git archivo gitdir: externo",emp("gf",r,H)))
r=os.path.join(T,"gitlink"); os.makedirs(r); os.symlink(ext+"/.git",r+"/.git"); print("%-40s %s"%(".git symlink a externo",emp("gl",r,H)))
r=nuevo("cd"); open(r+"/.git/commondir","w").write(ext+"/.git\n"); print("%-40s %s"%("commondir externo",emp("cd",r,H)))
r=nuevo("sl"); shutil.rmtree(r+"/.git/refs"); os.symlink(ext+"/.git/refs",r+"/.git/refs"); print("%-40s %s"%("symlink refs/ dentro de .git",emp("sl",r,H)))
r=nuevo("slo"); os.symlink(ext+"/.git/objects/"+H[:2],r+"/.git/objects/"+H[:2]); print("%-40s %s"%("symlink dir de objetos",emp("slo",r,H)))
b=os.path.join(T,"bare.git"); subprocess.run(["git","clone","-q","--bare",ext,b],env=ENV); open(b+"/objects/info/alternates","w").write(ext+"/.git/objects\n"); print("%-40s %s"%("bare con alternates",emp("ba",b,H)))
b2=os.path.join(T,"bare2.git"); subprocess.run(["git","clone","-q","--bare",ext,b2],env=ENV); print("%-40s %s"%("CONTROL bare limpio con el commit",emp("b2",b2,H)))
r=nuevo("nl"); open(r+"/.git/config","a").write('[remote "a\\nb"]\n uploadpack = /x\n'); print("%-40s %s"%("remoto con nombre raro + uploadpack",emp("nl",r,"c"*40)))
