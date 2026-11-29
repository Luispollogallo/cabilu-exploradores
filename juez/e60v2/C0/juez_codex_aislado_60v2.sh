#!/bin/bash
# juez_codex_aislado_60v2.sh · Escalón 60 v2 (deriva de juez_codex_aislado_60L.sh, SIN dictaminar).
# Uso: bash juez_codex_aislado_60v2.sh DIR
set -u
DIR=${1:?DIR}
PY=${PY:-python3}

N=$(ls "$DIR"/jueces/E_openai_*.txt 2>/dev/null | wc -l)
[ "$N" -ge 1 ] || { echo "no hay tandas E_openai en $DIR/jueces"; exit 3; }

CH=$(mktemp -d); WK=$(mktemp -d); cp ~/.codex/auth.json "$CH/auth.json"; chmod 600 "$CH/auth.json"
printf 'model = "gpt-6-luna"\nmodel_reasoning_effort = "medium"\n' > "$CH/config.toml"

for i in $(seq 1 "$N"); do
    (cd "$WK" && CODEX_HOME="$CH" timeout 1200 codex exec --skip-git-repo-check --ephemeral -s read-only -o "$DIR/jueces/S_openai_$i.txt" "$(cat "$DIR/jueces/E_openai_$i.txt")" < /dev/null > /dev/null 2>"$DIR/jueces/err_openai_$i.txt")
    echo "CODEX T$i RC=$?"
done

mkdir -p ~/harness_backup
mv "$CH/auth.json" "$CH/auth.json.borrar" && : > "$CH/auth.json.borrar" && mv "$CH" ~/harness_backup/codex_home_temporal_vaciado_$(date +%s) 2>/dev/null
echo "credencial temporal vaciada"

# Armar veredicto_openai.json
SCRIPT_DIR=$(dirname "$0")
bash "$SCRIPT_DIR/examen_60v2.sh" armar "$DIR" codex-aislado openai openai
