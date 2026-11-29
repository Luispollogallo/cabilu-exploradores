#!/usr/bin/env python3
"""Verifica la cadena del log del modelo desde seq 1 usando el sha_entrada publicado de GENESIS como ancla.
Uso: python3 verificar_desde.py log_modelo_seq1_a_83.jsonl SHA_GENESIS SHA_COLA"""
import hashlib,json,sys
sha=lambda b:hashlib.sha256(b).hexdigest()
log,prev,cola=sys.argv[1],sys.argv[2],sys.argv[3]; n=1
for l in open(log,encoding="utf-8"):
    e=json.loads(l); assert e["seq"]==n,("seq",n); assert e["sha_previo"]==prev,("prev",n)
    p=json.dumps({"seq":e["seq"],"ts":e["ts"],"tipo":e["tipo"],"datos":e["datos"]},ensure_ascii=False,sort_keys=True)
    assert e["sha_entrada"]==sha((prev+sha(p.encode())).encode()),("alterado",n); prev=e["sha_entrada"]; n+=1
assert prev==cola,"cola distinta (truncado)"; print("OK: entradas 1..%d integras; ancla GENESIS y cola coinciden"%(n-1))
