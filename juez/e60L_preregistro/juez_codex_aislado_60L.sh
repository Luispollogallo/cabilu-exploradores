#!/bin/bash
# juez_codex_aislado_60L.sh (I1, R52; adaptado de juez_codex_aislado_60h.sh). Uso: bash juez_codex_aislado_60L.sh W SHA_BANCO
# Cambios vs 60h: tandas genericas (N), armar con examen_60L.sh (sin sha_panel), dictamina con correr_60L.py --banco/--sha-banco, dictamen_60L.json.
W=$1; SB=$2; P=${PY:-python3}
[ -n "$W" ] && [ -n "$SB" ] || { echo "uso: bash $0 W SHA_BANCO"; exit 2; }
N=$(ls $W/examen/jueces/E_openai_*.txt 2>/dev/null | wc -l); [ "$N" -ge 1 ] || { echo "no hay tandas E_openai"; exit 3; }
CH=$(mktemp -d); WK=$(mktemp -d); cp ~/.codex/auth.json $CH/auth.json; chmod 600 $CH/auth.json; printf 'model = "gpt-6-luna"\nmodel_reasoning_effort = "medium"\n' > $CH/config.toml
for i in $(seq 1 $N); do (cd $WK && CODEX_HOME=$CH timeout 1200 codex exec --skip-git-repo-check --ephemeral -s read-only -o $W/examen/jueces/S_openai_$i.txt "$(cat $W/examen/jueces/E_openai_$i.txt)" < /dev/null > /dev/null 2>$W/examen/jueces/err_openai_$i.txt); echo "CODEX T$i RC=$?"; done
mkdir -p ~/harness_backup; mv $CH/auth.json $CH/auth.json.borrar && : > $CH/auth.json.borrar && mv $CH ~/harness_backup/codex_home_temporal_vaciado_$(date +%s) 2>/dev/null; echo "credencial temporal vaciada"
cd $W && bash examen_60L.sh armar examen codex-aislado openai openai
for n in $(seq 1 360); do [ -f $W/examen/veredicto_google.json ] && break; sleep 10; done
$P correr_60L.py dictaminar --salida examen --banco banco --sha-banco $SB --veredictos examen/veredicto_google.json examen/veredicto_openai.json --dictamen dictamen_60L.json
