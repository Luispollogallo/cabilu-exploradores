#!/bin/bash
P=/opt/homebrew/opt/python@3.14/bin/python3.14; R=$HOME/CABILU_WORKSPACE/CONSOLIDACION_METODO_20261125_000620_VWlBAu/RONDA_39; S=$R/R26/SALIDA_AISLADA
cd $R/R26 && $P graduador_lote_v3.py correr --candidatas $R/H3/candidatas --modelo-cmd "$R/R26/modelo_aislado.sh" --salida $S > $R/R26/correr.json 2> $R/R26/correr_err.txt; echo CORRER_RC=$?
PANELES=$(ls $S/revisor/panel_*.txt)
{ echo 'Eres juez ciego externo. Para cada candidata y caso hay PETICION y respuestas X e Y (una usa una skill nueva; no sabes cual). Elige la que mejor sirve al cliente: correcta, concreta, sin inventar datos. Responde SOLO JSON: {"<candidata>": {"<id_caso>": "X"|"Y"|"EMPATE"}}; candidata = nombre del archivo panel_<candidata>.txt.'; for p in $PANELES; do echo; echo "### ARCHIVO $(basename $p)"; cat $p; done; } > $R/R26/juez_ENTRADA.txt
timeout 900 $HOME/.gemini/bin/agy -p "$(cat $R/R26/juez_ENTRADA.txt)" --model "Gemini 4 Hydrogen (Medium)" --sandbox --output-format json < /dev/null > $R/R26/juez_SALIDA.json; echo JUEZ_RC=$?
$P - <<'X'
import json,hashlib,os
R=os.path.expanduser("~/CABILU_WORKSPACE/CONSOLIDACION_METODO_20261125_000620_VWlBAu/RONDA_39/R26")
r=json.load(open(R+"/juez_SALIDA.json"))["response"]; r=r[r.find("{"):r.rfind("}")+1]; v=json.loads(r)
out={c:{"sha_panel":hashlib.sha256(open(R+"/SALIDA_AISLADA/revisor/panel_%s.txt"%c,"rb").read()).hexdigest(),"veredictos":x} for c,x in v.items()}
json.dump(out,open(R+"/veredictos.json","w"),indent=1)
X
$P graduador_lote_v3.py dictaminar --salida $S --veredictos $R/R26/veredictos.json --dictamen $R/R26/DICTAMEN.json > $R/R26/dictamen_stdout.json; echo DICT_RC=$?
