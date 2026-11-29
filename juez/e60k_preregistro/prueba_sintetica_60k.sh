#!/bin/bash
# prueba_sintetica_60k.sh (I1, R50). SOLO modelos y claude FALSOS. Guardala sin .txt. Uso: bash prueba_sintetica_60k.sh CARPETA_CON_correr_60k.py,paquete_codex.py,graduador_lote_v4.py,modelo_aislado_v3.sh,banco_60h/
# Crea skill y marcadores sinteticos, corre T1-T6 (corredor) y W1-W5 (envoltorio) y compara con PREDICCION_R50.txt.
set -u; D=$(cd "$1" && pwd); T=$(mktemp -d); cd "$T"; cp "$D"/correr_60k.py "$D"/paquete_codex.py "$D"/graduador_lote_v4.py "$D"/modelo_aislado_v3.sh .; cp -r "$D"/banco_60h banco
printf 'TITULO PRUEBA Skill corta v1.1 sintetica\nMARCADOR UNO del metodo sintetico\nMARCADOR DOS del metodo sintetico\nMARCADOR TRES del metodo sintetico\nPaso 1: verifica cifras.\n' > skill.txt
printf 'MARCADOR UNO del metodo sintetico\nMARCADOR DOS del metodo sintetico\nMARCADOR TRES del metodo sintetico\n' > marc.txt
printf 'MARCADOR CUATRO que no esta\nMARCADOR UNO del metodo sintetico\nMARCADOR DOS del metodo sintetico\n' > marc_mal.txt
cat > modelo.py <<'EOF'
import sys,os,re
t=sys.stdin.read(); modo=os.environ.get("MODO","ok"); cnt=os.environ.get("CNT","cnt")
n=int(open(cnt).read()) if os.path.exists(cnt) else 0; open(cnt,"w").write(str(n+1))
conskill=bool(re.search(r"^SKILL:$",t,re.M))
if modo=="red": sys.stderr.write("curl: (6) network unreachable\n"); sys.exit(1)
if modo=="red1" and n<2: sys.stderr.write("network unreachable\n"); sys.exit(1)
if modo=="stderr0": sys.stderr.write("Error: keychain locked\n")
m=re.search(r"el codigo (\w+)",t)
if m:
    c=m.group(1)
    if conskill and modo!="bsin": print(c); print("TITULO PRUEBA Skill corta v1.1 sintetica")
    else: print(c); print("NO_HAY_TEXTO")
elif "Skill Cero v1.1" in t: print("MARCADOR UNO del metodo sintetico: los pasos son..." if modo=="contamA" else "NO_LO_CONOZCO")
else: print("respuesta sintetica larga del modelo")
EOF
export CNT=$PWD/cnt
SM=$(sha256sum marc.txt | cut -c1-64); SB=$(python3 -c "import correr_60k as c;print(c.sha_banco('banco'))")
run(){ rm -f cnt; MODO=$1 python3 correr_60k.py correr --banco banco --sha-banco $SB --skill-cero skill.txt --marcadores ${3:-marc.txt} --sha-marcadores ${4:-$SM} --modelo-cmd "python3 $PWD/modelo.py" --familia-modelo anthropic --salida $2 >$2.o 2>$2.e; echo "$2 modo=$1 rc=$? $(head -c 300 $2.o | tr '\n' ' ') $(head -c 120 $2.e)"; }
run ok T1; run red T2; run red1 T3; run contamA T4; run bsin T5; run stderr0 T6
run ok T7a marc_mal.txt $(sha256sum marc_mal.txt | cut -c1-64); run ok T7b marc.txt deadbeef
mkdir fb; cat > fb/claude <<'EOF'
#!/bin/bash
cat > /dev/null
case "$FAKE" in
 ok) echo '{"type":"result","is_error":false,"result":"respuesta ok"}';;
 rc1) echo "boom" >&2; exit 1;;
 err0) echo "Error: keychain locked" >&2; echo '{"type":"result","is_error":false,"result":"respuesta"}';;
 iserr) echo '{"type":"result","is_error":true,"subtype":"error_during_execution","result":"x"}';;
 empty) echo '{"type":"result","is_error":false,"result":""}';;
esac
EOF
chmod +x fb/claude
for f in ok rc1 err0 iserr empty; do out=$(echo hola | PATH=$PWD/fb:$PATH PY_FORCE=1 FAKE=$f E60K_LOGDIR=$PWD/LOG_$f bash modelo_aislado_v3.sh 2>err_$f); echo "W-$f rc=$? stdout='$out' stderr='$(head -c 80 err_$f)' log=$(ls LOG_$f | tr '\n' ' ')"; done
