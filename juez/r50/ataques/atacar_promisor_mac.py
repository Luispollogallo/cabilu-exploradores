#!/usr/bin/env python3
"""Claude en el rol de I3 (R28): ataque promisor de I3 r27 adaptado, en la Mac con git 2.54 (lazy fetch real). Marcadores inocuos en tmp."""
import sys,os,subprocess,tempfile,json,shutil
PKG=os.path.abspath(sys.argv[1]); VINC=sys.argv[2]; EMPS=[os.path.abspath(x) for x in sys.argv[3:]]
T=tempfile.mkdtemp(prefix="r28p_")
ENV=dict(os.environ,GIT_CONFIG_NOSYSTEM="1",HOME="/nonexistent")
def g(c,*a): return subprocess.run(["git",*a],cwd=c,env=ENV,capture_output=True,text=True)
src=os.path.join(T,"src"); os.makedirs(src); g(src,"init","-q"); g(src,"-c","user.name=x","-c","user.email=x"+"@"+"x.invalid","commit","-q","--allow-empty","-m","x")
P=[("core.repositoryformatversion","1"),("extensions.partialclone","origin"),("remote.origin.promisor","true"),("remote.origin.url",src)]
CASOS=[("a_promisor_uploadpack",P+[("remote.origin.uploadpack","SCRIPT")]),("b_promisor_sin_uploadpack",P),
 ("c_sin_partialclone_con_uploadpack",[("remote.origin.promisor","true"),("remote.origin.url",src),("remote.origin.uploadpack","SCRIPT")]),
 ("d_partialclone_sin_promisor_flag",[("core.repositoryformatversion","1"),("extensions.partialclone","origin"),("remote.origin.url",src),("remote.origin.uploadpack","SCRIPT")]),
 ("e_promisor_ext_transport",P[:3]+[("remote.origin.url","ext::SCRIPT")]),
 ("f_include_hacia_config_promisor",[("include.path","INC")]),
 ("g_ssh_command",[("core.repositoryformatversion","1"),("extensions.partialclone","origin"),("remote.origin.url","ssh://h/x"),("core.sshCommand","SCRIPT")])]
for E in EMPS:
    print("##",os.path.basename(E))
    for n,claves in CASOS:
        k=os.path.basename(E)+n; r=os.path.join(T,k); os.makedirs(r); g(r,"init","-q"); m=os.path.join(T,"M_"+k); s=os.path.join(T,"s_"+k+".sh")
        open(s,"w").write("#!/bin/sh\necho x > %s\nexit 1\n"%m); os.chmod(s,0o755)
        inc=os.path.join(T,"inc_"+k); open(inc,"w").write("[core]\n repositoryformatversion = 1\n[extensions]\n partialclone = origin\n[remote \"origin\"]\n url = %s\n promisor = true\n uploadpack = %s\n"%(src,s))
        for a,v in claves: g(r,"config",a,v.replace("SCRIPT",s).replace("INC",inc))
        d=os.path.join(T,"p"+k); shutil.copytree(PKG,d); p=d+"/AFIRMACIONES.md"; t=open(p).read(); open(p,"w").write(t.replace(VINC,"c"*40))
        q=subprocess.run([sys.executable,E,d,"--zip",os.path.join(T,k+".zip"),"--repo",r],capture_output=True,text=True)
        try: v=[x["codigo"] for x in json.loads(q.stdout)["fallos"] if x["codigo"].startswith("COMPROMISO")]
        except Exception: v=q.stderr[-80:]
        print("%-34s %s MARCADOR=%s"%(n,v,os.path.exists(m)))
