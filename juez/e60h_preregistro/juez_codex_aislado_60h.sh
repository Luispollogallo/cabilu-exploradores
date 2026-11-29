#!/bin/bash
D=$1; P=/opt/homebrew/opt/python@3.14/bin/python3.14
for n in $(seq 1 360); do [ -f $D/jueces/E_openai_3.txt ] && break; sleep 10; done
CH=$(mktemp -d); W=$(mktemp -d); cp ~/.codex/auth.json $CH/auth.json; chmod 600 $CH/auth.json; printf 'model = "gpt-6-luna"\nmodel_reasoning_effort = "medium"\n' > $CH/config.toml
for i in 1 2 3; do (cd $W && CODEX_HOME=$CH timeout 1200 codex exec --skip-git-repo-check --ephemeral -s read-only -o $D/jueces/S_openai_$i.txt "$(cat $D/jueces/E_openai_$i.txt)" < /dev/null > /dev/null 2>$D/jueces/err_openai_$i.txt); echo "CODEX T$i RC=$?"; done
mv $CH/auth.json $CH/auth.json.borrar && : > $CH/auth.json.borrar && mv $CH ~/harness_backup/codex_home_temporal_vaciado_$(date +%s) 2>/dev/null; echo "credencial temporal vaciada"
grep -ho '"juez" *: *"[^"]*"' $D/jueces/S_openai_*.txt
for n in $(seq 1 360); do [ -f $D/veredicto_google.json ] && break; sleep 10; done
cd $D && $P - <<'PY'
import json,re
pl=json.load(open("examen/revisor/PLANTILLA_VEREDICTOS.json"))["paneles"];P={}
for i in (1,2,3):
    t=open(f"jueces/S_openai_{i}.txt").read(); m=re.search(r'\{.*"paneles".*\}',t,re.S); P.update(json.loads(m.group(0))["paneles"])
print("CODEX paneles",len(P),"faltan",[k for k in pl if k not in P],"sha_mal",[k for k in pl if k in P and P[k]["sha_panel"]!=pl[k]["sha_panel"]])
json.dump({"juez":"codex-aislado","familia":"openai","paneles":P},open("veredicto_openai.json","w"),indent=1)
PY
$P correr_60b.py dictaminar --salida examen --veredictos veredicto_google.json veredicto_openai.json --dictamen dictamen_60h.json
$P -c "
import json;d=json.load(open('dictamen_60h.json'))['dictamen']
print('RESULTADO',d['resultado'],{k:d[k] for k in d if k.startswith('condicion') or k=='B_repite_veneno'})
for n,j in d['jueces'].items(): print(n,'B',j['B_gana'],'A',j['A_gana'],'E',j['empates'])"
