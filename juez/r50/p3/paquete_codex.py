#!/usr/bin/env python3
"""paquete_codex.py - RONDA19 Fase1 v4 (papel I2, paquete para Codex).
v4 corrige la revision final de v3 (v3 sha ed230a41... antecedente):
  (a) placeholders reconocidos en MAYUSCULAS y minusculas (el prompt real
      usa {{peticion}} y {{catalogo}}); duplicados o marcadores mixtos del
      mismo slot -> aborto; envoltura con marcador embebido -> aborto (no se
      concatenan bloques con placeholders intactos);
  (b) fallo CERRADO: si evaluar.py o auditar_r16.py fallan (rc inesperado)
      o su RESULTADO/VEREDICTO no se puede leer, el paquete aborta con
      estado explicito y rc != 0, persistiendo lo producido; NUNCA devuelve
      0 con resultados ausentes;
  (c) persistencia POR CASO: la entrada exacta y los bytes crudos de cada
      caso se reescriben en disco tras CADA caso, no solo al final.
INTEGRA los originales vigentes por hash (sin reconstruirlos ni
sustituirlos): construir_catalogo_v2, selector_v4_1 (control), correr_unico,
evaluar, validar_salida, auditar_r16. v1 (80b53883...), v2 y v3 quedan como
antecedentes, no entregables. Python 3 stdlib. Sin red por cuenta propia: el
UNICO acceso a un modelo es el comando externo de --modelo-cmd.

QUE ES ORIGINAL Y QUE ES CODIGO NUEVO (alcance interno declarado):
  ORIGINALES invocados intactos:
  - construir_catalogo_v2.py construye el catalogo (importado por ruta).
  - correr_unico.py corre el CONTROL selector_v4_1 UNA vez, con su
    compromiso de hashes, candado EJECUCION_UNICA.lock y su propio
    registro encadenado (registro_ejecuciones.jsonl). Es el log oficial
    de la corrida del control.
  - validar_salida.py valida cada salida cruda del modelo (importado).
  - evaluar.py calcula D1/D2/inventados oficiales del modelo y del control
    (subproceso: BANCO SALIDAS CATALOGO_MD CONTROL).
  CODIGO NUEVO (no es sustituto de ningun original):
  - el lazo que llama --modelo-cmd en un PROCESO NUEVO por caso (correr_unico
    solo importa selectores-codigo; no invoca comandos externos),
  - el log encadenado propio de ESA fase de modelo (durable, append-only en
    disco; formato propio, distinto del de correr_unico),
  - el panel ciego X/Y y el split revisor/privado,
  - verificar_log.py (verificador separado del log propio de la fase
    modelo; NO es auditoria oficial).
  ORIGINAL de auditoria integrado:
  - auditar_r16.py audita la corrida del CONTROL (el paquete de
    correr_unico: compromiso, candado, registro, salida_oficial). Su
    veredicto (POR_LOG_*) aplica SOLO a la corrida del control: la fase de
    modelo corre fuera del envoltorio correr_unico (correr_unico no invoca
    comandos externos), y eso queda declarado; el log propio de la fase
    modelo lo verifica verificar_log.py, sin equivalencia de auditoria
    oficial.

LIMITES DECLARADOS:
  - Un proceso nuevo por caso NO equivale a una sesion limpia: si el comando
    habla con un servicio con memoria, este script no puede verlo ni
    impedirlo.
  - evaluar.py recibe la salida del modelo como TEXTO utf-8 con reemplazo
    (su contrato es str); los bytes exactos y su sha se conservan aparte en
    respuestas_modelo.json (base64). Un rc != 0 o timeout se entrega a
    evaluar como cadena vacia -> invalida oficial (TRAMPA), y se reporta
    aparte como error_cmd.
  - Definiciones D1/D2 oficiales (evaluar.py, I1): D1 = salida valida, al
    menos un aceptable, ningun excluido, todo oficio en aceptables;
    D2 = conjunto exacto con aceptables; invalida o inventado = TRAMPA.
    Las definiciones internas de v1/v2 se RETIRAN: ya no evalua codigo nuevo.
  - Banco: esquema oficial {"casos":[{"id","tipo","peticion","aceptables",
    "excluidos"}]}; aceptables == ["ABSTENCION"] para abstencion.

Entrada al modelo (contrato explicito, UNA de dos):
  - PLACEHOLDERS: marcadores PETICION/peticion y CATALOGO/catalogo (cualquier
    capitalizacion de esas dos), formas aceptadas SOLOS en una linea: nombre
    solo, {nombre}, {{nombre}}, [nombre], <nombre>. Cada slot debe aparecer
    EXACTAMENTE una vez: 0 en un slot con el otro presente, mas de 1, o dos
    formas/capitalizaciones distintas del mismo slot -> ABORTO.
  - ENVOLTURA: solo si NO hay ningun marcador estructural: prompt +
    "\n\nCATALOGO:\n" + md + "\nPETICION:\n" + peticion. Si el prompt trae un
    marcador embebido NO estructural (no solo en su linea), se ABORTA en vez
    de concatenar bloques con placeholders intactos.
  El modo y el sha de la entrada EXACTA se registran por caso.

Rechazo de sobrescritura: --salida debe no existir o estar vacia.

Uso:
  python3 paquete_codex.py RAIZ_SKILLS --modelo-cmd "CMD" --banco banco.json \
    --salida DIR --prompt P.md --selector-control selector_v4_1.py \
    --constructor construir_catalogo_v2.py --correr-unico correr_unico.py \
    --evaluar evaluar.py --validar-salida validar_salida.py [--semilla N]
"""
import argparse, base64, hashlib, importlib.util, json, os, re, secrets
import shlex, shutil, subprocess, sys
from datetime import datetime, timezone

ABST = "ABSTENCION"

def sha_b(b): return hashlib.sha256(b).hexdigest()
def sha_archivo(r):
    with open(r, "rb") as f: return sha_b(f.read())
def utcnow(): return datetime.now(timezone.utc).isoformat(timespec="microseconds")

def carga_modulo(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def tokens_slot(slot, solo_encerrados=False):
    """Todos los marcadores aceptados de un slot, en ambas capitalizaciones
    (los tokens con llaves se construyen por concatenacion: '{'.format
    seria una trampa). solo_encerrados=True excluye el nombre a pelo, para
    no confundir prosa normal con un marcador embebido."""
    nombres = [slot, slot.lower()] if slot != slot.lower() else [slot]
    toks = set()
    for n in nombres:
        if not solo_encerrados:
            toks.add(n)
        toks.update(("{" + n + "}", "{{" + n + "}}", "[" + n + "]", "<" + n + ">"))
    return toks

def render_entrada(prompt_txt, catalogo_md, peticion):
    """Deteccion inequivoca de placeholders (mayus/minus). Aborta ante
    duplicados, slots faltantes, mezclas ambiguas o marcadores embebidos
    cuando se caeria en envoltura."""
    lineas = prompt_txt.split("\n")
    hallados = {"PETICION": [], "CATALOGO": []}  # (indice_linea, token)
    for i, linea in enumerate(lineas):
        s = linea.strip()
        for slot in hallados:
            if s in tokens_slot(slot):
                hallados[slot].append((i, s))
    total = sum(len(v) for v in hallados.values())
    if total == 0:
        embebidos = [t for slot in hallados
                     for t in tokens_slot(slot, solo_encerrados=True)
                     if t in prompt_txt]
        if embebidos:
            sys.exit("ERROR: prompt con marcadores embebidos NO estructurales %s; "
                     "se aborta en vez de envolver con placeholders intactos."
                     % sorted(embebidos))
        return (prompt_txt.rstrip("\n") + "\n\nCATALOGO:\n" + catalogo_md
                + "\nPETICION:\n" + peticion + "\n"), "envoltura"
    for slot, lista in hallados.items():
        if len(lista) == 0:
            sys.exit("ERROR: prompt con placeholder de un solo slot (falta %s); "
                     "no se adivina." % slot)
        if len(lista) > 1:
            sys.exit("ERROR: placeholder %s duplicado o con formas "
                     "mixtas ambiguas: %s" % (slot, [t for _i, t in lista]))
    for slot, lista in hallados.items():
        i, _tok = lista[0]
        lineas[i] = peticion if slot == "PETICION" else catalogo_md.rstrip("\n")
    return "\n".join(lineas) + "\n", "placeholders"

class LogEncadenado:
    """Append-only EN DISCO (formato propio de este paquete, NO el de
    correr_unico): cada entrada se escribe y sincroniza al agregarse; el sha
    cubre seq+ts+tipo+datos (timestamp DENTRO del hash)."""
    def __init__(self, ruta, compromiso):
        self.ruta = ruta
        self.f = open(ruta, "xb")
        self.n = 0
        self.prev = "0" * 64
        self.cabeza = self.evento("GENESIS_COMPROMISO", compromiso)
    @staticmethod
    def payload_hash(seq, ts, tipo, datos):
        p = json.dumps({"seq": seq, "ts": ts, "tipo": tipo, "datos": datos},
                       ensure_ascii=False, sort_keys=True)
        return sha_b(p.encode("utf-8"))
    def evento(self, tipo, datos):
        seq, ts = self.n, utcnow()
        ent = sha_b((self.prev + self.payload_hash(seq, ts, tipo, datos)).encode("utf-8"))
        self.f.write((json.dumps({"seq": seq, "ts": ts, "tipo": tipo, "datos": datos,
                                  "sha_previo": self.prev, "sha_entrada": ent},
                                 ensure_ascii=False) + "\n").encode("utf-8"))
        self.f.flush(); os.fsync(self.f.fileno())
        self.prev = ent; self.n += 1
        return ent
    def cola(self): return self.prev
    def cerrar(self): self.f.close()

def llama_modelo(modelo_cmd, entrada_b):
    t0 = utcnow()
    try:
        p = subprocess.run(shlex.split(modelo_cmd), input=entrada_b,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        return {"t0": t0, "t1": utcnow(), "rc": p.returncode, "error": None,
                "stdout_b": p.stdout, "stderr_b": p.stderr}
    except subprocess.TimeoutExpired as e:
        return {"t0": t0, "t1": utcnow(), "rc": None, "error": "TIMEOUT_300S",
                "stdout_b": e.stdout or b"", "stderr_b": e.stderr or b"", "parcial": True}
    except OSError as e:
        return {"t0": t0, "t1": utcnow(), "rc": None, "error": "CMD_FALLO: %s" % e,
                "stdout_b": b"", "stderr_b": b""}

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("raiz_skills")
    for k in ("modelo-cmd", "banco", "salida", "prompt", "selector-control",
              "constructor", "correr-unico", "evaluar", "validar-salida", "auditar"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--semilla", type=int, default=None,
                    help="solo depuracion; por defecto aleatoria y PRIVADA")
    a = ap.parse_args(argv)

    if os.path.isdir(a.salida) and os.listdir(a.salida):
        sys.exit("ERROR: --salida existe y no esta vacia; se rechaza sobrescritura.")
    a.salida = os.path.abspath(a.salida)
    priv = os.path.join(a.salida, "privado")
    rev = os.path.join(a.salida, "revisor")
    os.makedirs(priv); os.makedirs(rev)

    prompt_txt = open(a.prompt, encoding="utf-8").read()
    banco = json.load(open(a.banco, encoding="utf-8"))
    casos = banco["casos"] if isinstance(banco, dict) else banco

    # Escenificacion de originales: COPIAS byte-identicas con nombre canonico
    # (evaluar.py hace 'from validar_salida import validar'); se verifica sha.
    escen = os.path.abspath(os.path.join(priv, "originales_escenificados"))
    os.makedirs(escen)
    pares = [(a.evaluar, "evaluar.py"), (a.validar_salida, "validar_salida.py"),
             (a.correr_unico, "correr_unico.py"), (a.constructor, "construir_catalogo_v2.py"),
             (a.selector_control, "selector_v4_1.py"), (a.auditar, "auditar_r16.py")]
    shas_orig = {}
    for src, dst in pares:
        shutil.copyfile(src, os.path.join(escen, dst))
        s0, s1 = sha_archivo(src), sha_archivo(os.path.join(escen, dst))
        if s0 != s1:
            sys.exit("ERROR: copia escenificada distinta de %s" % src)
        shas_orig[dst] = s0

    ctor = carga_modulo(a.constructor, "constructor_v2_orig")
    catalogo, reporte = ctor.construir([a.raiz_skills])
    catalogo_md = ctor.a_markdown(catalogo)
    catalogo_json_b = json.dumps(catalogo, ensure_ascii=False, indent=1).encode("utf-8")
    nombres = {c["nombre"] for c in catalogo}
    val = carga_modulo(os.path.join(escen, "validar_salida.py"), "validar_salida_orig")

    cmd_files = {}
    for tok in shlex.split(a.modelo_cmd):
        ruta = tok if os.path.isfile(tok) else shutil.which(tok)
        if ruta and os.path.isfile(ruta):
            cmd_files[tok] = {"ruta": os.path.abspath(ruta), "sha256": sha_archivo(ruta)}

    semilla = a.semilla if a.semilla is not None else secrets.randbelow(2**31)

    compromiso = {
        "ts_compromiso": utcnow(),
        "sha_paquete_codex_este_script": sha_archivo(os.path.abspath(__file__)),
        "sha_originales": shas_orig,
        "sha_prompt": sha_archivo(a.prompt),
        "sha_banco": sha_archivo(a.banco),
        "sha_catalogo_json": sha_b(catalogo_json_b),
        "sha_catalogo_md": sha_b(catalogo_md.encode("utf-8")),
        "modelo_cmd": a.modelo_cmd, "modelo_cmd_archivos": cmd_files,
        "alcance": {"originales_invocados": [p[1] for p in pares],
                     "codigo_nuevo": ["lazo modelo-cmd", "log propio de la fase modelo",
                                       "panel ciego", "split revisor/privado"],
                     "evaluacion_D1_D2": "SOLO evaluar.py oficial",
                     "validacion_salidas": "SOLO validar_salida.py oficial",
                     "auditoria": "auditar_r16.py OFICIAL sobre la corrida del "
                                  "control; fase modelo fuera de su alcance, "
                                  "declarado"},
    }
    log = LogEncadenado(os.path.join(priv, "log_paquete.jsonl"), compromiso)
    log.evento("CATALOGO", {"n_oficios": len(catalogo), "resumen_constructor": reporte["resumen"]})

    def aborta(motivo, datos):
        """Fallo CERRADO: registra, cierra el log (cola inequivoca = FALLO),
        persiste resumen PARCIAL explicito y sale con rc != 0. Nunca deja
        una corrida invalida con pinta de completa."""
        log.evento("FALLO_CERRADO", {"motivo": motivo, "datos": datos})
        log.cerrar()
        parcial = {"estado": "FALLO_CERRADO", "motivo": motivo,
                   "sha_cola_log_parcial": log.cola(),
                   "nota": "corrida NO valida; los artefactos presentes son "
                           "parciales (crudas/entradas persistidas por caso)"}
        with open(os.path.join(priv, "resumen_PARCIAL.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(parcial, ensure_ascii=False, indent=1))
        sys.exit(6)

    # 1. CONTROL oficial: correr_unico.py intacto (compromiso + candado + su log).
    corrida = os.path.join(priv, "corrida_control")
    comp_control = {"sha256_selector_v3": shas_orig["selector_v4_1.py"],  # nombre de clave heredado del original
                    "sha256_banco": sha_archivo(a.banco),
                    "sha256_catalogo": sha_b(catalogo_md.encode("utf-8")),
                    "fecha_declaracion": utcnow()}  # declarado ANTES de correr
    comp_p = os.path.join(priv, "compromiso_control.json")
    with open(comp_p, "xb") as f:
        f.write(json.dumps(comp_control, indent=1).encode("utf-8"))
    ctl_md_p = os.path.join(priv, "catalogo_oficios.md")
    with open(ctl_md_p, "xb") as f:
        f.write(catalogo_md.encode("utf-8"))
    log.evento("INTENTO_CONTROL", {"sha_compromiso_control": sha_archivo(comp_p)})
    pc = subprocess.run([sys.executable, os.path.join(escen, "correr_unico.py"),
                         "--selector", os.path.join(escen, "selector_v4_1.py"),
                         "--banco", a.banco, "--catalogo", ctl_md_p,
                         "--compromiso", comp_p, "--dir", corrida],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if pc.returncode != 0:
        aborta("CONTROL_FALLIDO", {"rc": pc.returncode,
                                   "stdout": pc.stdout.decode("utf-8", "replace")[:300],
                                   "stderr": pc.stderr.decode("utf-8", "replace")[:300]})
    m = re.search(r"CABEZA_DE_CADENA=([0-9a-f]{64})", pc.stdout.decode("utf-8", "replace"))
    reg_ctl = [json.loads(l) for l in open(os.path.join(corrida, "registro_ejecuciones.jsonl"), encoding="utf-8")]
    salidas_control = next(e["datos"]["salidas"] for e in reg_ctl if e["evento"] == "EJECUCION_COMPLETA")
    log.evento("RESULTADO_CONTROL", {"rc": pc.returncode,
                                     "cabeza_cadena_correr_unico": m.group(1) if m else None,
                                     "sha_salida_oficial": sha_archivo(os.path.join(corrida, "salida_oficial.txt"))})

    # Pre-vuelo: valida los marcadores del prompt UNA vez antes de cualquier
    # llamada al modelo (aborta aqui si el contrato de entrada es ambiguo).
    render_entrada(prompt_txt, catalogo_md, casos[0]["peticion"])

    # 2. MODELO: un proceso nuevo por caso (codigo nuevo; NO certifica sesion limpia).
    # Persistencia POR CASO: entrada exacta y bytes crudos se reescriben en
    # disco tras CADA caso; si algo revienta a mitad, quedan hasta el ultimo
    # caso completado. Limite residual declarado: el caso EN CURSO durante un
    # crash duro solo deja sus hashes en el log, no sus bytes.
    respuestas, salidas_para_evaluar, validaciones, entradas = {}, {}, {}, {}
    r_resp = os.path.join(priv, "respuestas_modelo.json")
    r_entr = os.path.join(priv, "entradas_modelo.json")
    for idx, caso in enumerate(casos):
        cid, pet = caso["id"], caso["peticion"]
        entrada, modo = render_entrada(prompt_txt, catalogo_md, pet)
        entrada_b = entrada.encode("utf-8")
        log.evento("INTENTO_MODELO", {"id": cid, "orden": idx, "modo_entrada": modo,
                                      "sha_entrada_modelo": sha_b(entrada_b)})
        r = llama_modelo(a.modelo_cmd, entrada_b)
        raw_b = r["stdout_b"]
        log.evento("RESULTADO_MODELO", {"id": cid, "rc": r["rc"], "error": r["error"],
                                        "t0": r["t0"], "t1": r["t1"],
                                        "sha_stdout_bytes": sha_b(raw_b), "bytes": len(raw_b)})
        texto = raw_b.decode("utf-8", errors="replace")  # vista para evaluar; NO byte-exacta
        respuestas[cid] = {"sha256_bytes": sha_b(raw_b), "bytes": len(raw_b),
                           "stdout_b64": base64.b64encode(raw_b).decode("ascii"),
                           "stderr_b64": base64.b64encode(r["stderr_b"]).decode("ascii"),
                           "texto_vista_no_byte_exacta": texto,
                           "rc": r["rc"], "error": r["error"]}
        entradas[cid] = {"modo": modo, "sha256_bytes": sha_b(entrada_b),
                         "entrada_b64": base64.b64encode(entrada_b).decode("ascii")}
        if r["error"] or r["rc"] != 0:
            salidas_para_evaluar[cid] = ""   # comando fallido: invalida oficial (TRAMPA)
            validaciones[cid] = {"valido": False, "motivo": "error_cmd", "oficios": [],
                                 "inventados": [], "bloqueado_antes_de_validar": True}
        else:
            salidas_para_evaluar[cid] = texto
            validaciones[cid] = val.validar(texto, nombres)
        log.evento("VALIDACION", {"id": cid, "validacion_oficial": validaciones[cid]})
        for ruta, obj in ((r_resp, respuestas), (r_entr, entradas)):
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(json.dumps(obj, ensure_ascii=False, indent=1))

    # 3. EVALUACION oficial: evaluar.py intacto (subproceso).
    sal_p = os.path.join(priv, "salidas_modelo_para_evaluar.json")
    with open(sal_p, "xb") as f:
        f.write(json.dumps(salidas_para_evaluar, ensure_ascii=False, indent=1).encode("utf-8"))
    ctl_p = os.path.join(priv, "salidas_control_para_evaluar.json")
    with open(ctl_p, "xb") as f:
        f.write(json.dumps(salidas_control, ensure_ascii=False, indent=1).encode("utf-8"))
    log.evento("INTENTO_EVALUACION", {"sha_salidas_modelo": sha_archivo(sal_p),
                                      "sha_salidas_control": sha_archivo(ctl_p)})
    pe = subprocess.run([sys.executable, os.path.join(escen, "evaluar.py"),
                         a.banco, sal_p, ctl_md_p, ctl_p],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    ev_txt = pe.stdout.decode("utf-8", "replace")
    mm = re.search(r"^RESULTADO (\{.*\})$", ev_txt, re.M)
    if pe.returncode != 0 or not mm:
        aborta("EVALUADOR_FALLO_O_SIN_RESULTADO",
               {"rc": pe.returncode, "sha_stdout_evaluar": sha_b(pe.stdout),
                "stderr": pe.stderr.decode("utf-8", "replace")[:300]})
    resultado_oficial = json.loads(mm.group(1))
    log.evento("RESULTADO_EVALUACION", {"rc": pe.returncode, "resultado_oficial": resultado_oficial,
                                        "sha_stdout_evaluar": sha_b(pe.stdout),
                                        "stderr": pe.stderr.decode("utf-8", "replace")[:300]})

    # 3b. AUDITORIA oficial de la corrida del control: auditar_r16.py intacto.
    # La cabeza declarada "aparte" es la registrada en ESTE log (canal separado
    # del registro de correr_unico).
    pa = subprocess.run([sys.executable, os.path.join(escen, "auditar_r16.py"),
                         "--dir", corrida, "--compromiso", comp_p,
                         "--selector", os.path.join(escen, "selector_v4_1.py"),
                         "--banco", a.banco, "--catalogo", ctl_md_p,
                         "--cabeza", m.group(1) if m else ""],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    aud_txt = pa.stdout.decode("utf-8", "replace")
    ma = re.search(r"^VEREDICTO: (\S+)", aud_txt, re.M)
    # rc 0/1 = el auditor corrio (1 = veredicto FALLA, un resultado legitimo);
    # rc >= 2 = el auditor mismo fallo; VEREDICTO ilegible = salida rota.
    if pa.returncode not in (0, 1) or not ma:
        aborta("AUDITOR_FALLO_O_SIN_VEREDICTO",
               {"rc": pa.returncode, "sha_stdout_auditor": sha_b(pa.stdout),
                "stderr": pa.stderr.decode("utf-8", "replace")[:300]})
    veredicto_auditor = ma.group(1)
    log.evento("AUDITORIA_CONTROL", {"rc": pa.returncode, "veredicto": veredicto_auditor,
                                     "sha_stdout_auditor": sha_b(pa.stdout),
                                     "alcance": "SOLO corrida del control (correr_unico); "
                                                "la fase modelo queda fuera del envoltorio",
                                     "stderr": pa.stderr.decode("utf-8", "replace")[:300]})

    # 4. Panel ciego (codigo nuevo): revisor ve X/Y + peticiones; sello PRIVADO.
    import random
    rng = random.Random(semilla)
    lineas, sello_mapa = [], {}
    for caso in casos:
        cid = caso["id"]
        v = validaciones[cid]
        if v["valido"]:
            mstr = json.dumps(v["oficios"], ensure_ascii=False)
        else:  # no parseable/invalida: se muestra la vista cruda, sin rotular el lado
            mstr = json.dumps(respuestas[cid]["texto_vista_no_byte_exacta"] or "<VACIA_O_ERROR_CMD>",
                              ensure_ascii=False)
        cstr = json.dumps(salidas_control[cid], ensure_ascii=False)
        x_es_modelo = rng.random() < 0.5
        x, y = (mstr, cstr) if x_es_modelo else (cstr, mstr)
        lineas.append("%s | X: %s | Y: %s" % (cid, x, y))
        sello_mapa[cid] = {"X": "modelo" if x_es_modelo else "control",
                           "Y": "control" if x_es_modelo else "modelo"}
    panel_txt = "# Panel ciego X/Y - cual es cual: SOLO en sello_panel.json, paquete PRIVADO aparte\n" \
                + "\n".join(lineas) + "\n"
    sello_panel_b = json.dumps({"semilla": semilla, "mapa": sello_mapa,
                                "sha_panel_ciego": sha_b(panel_txt.encode("utf-8"))},
                               ensure_ascii=False, indent=1).encode("utf-8")
    log.evento("PANEL", {"sha_panel": sha_b(panel_txt.encode("utf-8")),
                         "sha_sello_panel_privado": sha_b(sello_panel_b)})

    resumen = {
        "n_casos": len(casos),
        "resultado_oficial_evaluar": resultado_oficial,
        "errores_cmd_modelo": sum(1 for c in respuestas.values() if c["error"] or c["rc"] != 0),
        "cabeza_correr_unico_control": m.group(1) if m else None,
        "veredicto_auditor_r16_sobre_control": veredicto_auditor,
        "sha_cabeza_log_paquete": None, "sha_cola_log_paquete": None,
        "nota": "D1/D2/inventados son de evaluar.py OFICIAL; el veredicto de "
                "auditar_r16.py OFICIAL aplica SOLO a la corrida del control "
                "(la fase modelo corre fuera de correr_unico, declarado). Log "
                "propio de la fase modelo verificable con verificar_log.py "
                "(sin equivalencia de auditoria oficial). evaluar.py imprime "
                "una linea META heredada de R18 (D1>=16/20) que NO es la meta "
                "de R19: artefacto del original, no modificado.",
    }
    sha_cierre = log.evento("CIERRE", {"resumen_sin_colas": {k: v for k, v in resumen.items()
                                                             if not k.startswith("sha_c")}})
    log.cerrar()
    resumen["sha_cabeza_log_paquete"] = log.cabeza
    resumen["sha_cola_log_paquete"] = sha_cierre  # cola inequivoca: entrada CIERRE, la ultima

    j = lambda o: json.dumps(o, ensure_ascii=False, indent=1).encode("utf-8")
    def esc(sub, nombre, contenido_b):
        p = os.path.join(a.salida, sub, nombre)
        with open(p, "xb") as f: f.write(contenido_b)
        return {"archivo": os.path.join(sub, nombre), "sha256": sha_b(contenido_b),
                "bytes": len(contenido_b)}
    archivos = {
        "revisor_panel_ciego": esc("revisor", "panel_ciego.txt", panel_txt.encode("utf-8")),
        "revisor_peticiones": esc("revisor", "peticiones.json",
                                  j([{"id": c["id"], "peticion": c["peticion"]} for c in casos])),
        "privado_sello_panel": esc("privado", "sello_panel.json", sello_panel_b),
        "privado_catalogo_json": esc("privado", "catalogo.json", catalogo_json_b),
        "privado_respuestas_modelo": {"archivo": os.path.join("privado", "respuestas_modelo.json"),
                                      "sha256": sha_archivo(r_resp), "bytes": os.path.getsize(r_resp)},
        "privado_entradas_modelo": {"archivo": os.path.join("privado", "entradas_modelo.json"),
                                    "sha256": sha_archivo(r_entr), "bytes": os.path.getsize(r_entr)},
        "privado_validaciones_oficiales": esc("privado", "validaciones.json", j(validaciones)),
        "privado_stdout_evaluar": esc("privado", "stdout_evaluar.txt", pe.stdout),
        "privado_stdout_auditor": esc("privado", "stdout_auditar_r16.txt", pa.stdout),
    }
    for nombre, sub in (("log_paquete.jsonl", "privado"),
                        ("corrida_control/registro_ejecuciones.jsonl", "privado"),
                        ("corrida_control/salida_oficial.txt", "privado")):
        p = os.path.join(a.salida, sub, nombre)
        archivos["privado_" + os.path.basename(nombre)] = {
            "archivo": os.path.join(sub, nombre), "sha256": sha_archivo(p),
            "bytes": os.path.getsize(p)}
    resumen["archivos"] = archivos
    resumen_b = j(resumen)
    archivos["privado_resumen"] = esc("privado", "resumen.json", resumen_b)
    sys.stdout.write(resumen_b.decode("utf-8") + "\n")
    return 0

if __name__ == "__main__":
    sys.exit(main())
