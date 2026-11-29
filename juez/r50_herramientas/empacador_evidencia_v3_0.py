#!/usr/bin/env python3
"""empacador_evidencia_v3_0.py - R31, I1 (CAMBIO DE DISEÑO pedido en la tarea r31, declarado no verificado: v2.9 3e21e3a5 intacto. Se QUITA --repo y TODA llamada a git. Nuevo --github OWNER/REPO: el compromiso se verifica solo con urllib contra https://api.github.com/repos/OWNER/REPO/commits/<hash> (timeout 20 s, max 1 MB, sin redireccion a otro host). 200: commit.committer.date y sha igual al hash; 404/422: COMPROMISO_NO_EXISTE; red caida u otra respuesta: COMPROMISO_NO_VERIFICABLE (nunca VERIFICA). Sin --github todo queda como v2.4: manifiesto dice compromiso NO verificado. El manifiesto registra la URL y el sha256 de la respuesta cruda, guardada junto al ZIP como <zip>.respuesta_github.json. LIMITE: la fecha del commit la escribe quien hace el commit; solo prueba que el hash existe publicamente. Linea de historia anterior: ver v2.9 y sus diffs.
(original R21: empacador_evidencia.py - RONDA21 ESCALON50, pieza P1.)

Verifica MECANICAMENTE un paquete de evidencia (AFIRMACIONES.md + carpeta) y,
SOLO si todas las comprobaciones pasan, construye un ZIP de entrega que
excluye el material declarado privado. Python 3 stdlib, sin red.

Lo que SI hace:
  - lee AFIRMACIONES.md (markdown con UN bloque ```json de afirmaciones);
  - comprueba que cada archivo declarado existe y que su sha256 coincide;
  - recomputa la cadena del log encadenado (formato R19: lineas jsonl
    {seq, ts, tipo, datos, sha_previo, sha_entrada}; payload =
    json({seq,ts,tipo,datos}, sort_keys) y sha_entrada =
    sha256(sha_previo + sha256(payload)), con sha_previo genesis = 64 ceros);
  - comprueba las anclas cabeza/cola declaradas contra la cadena recomputada;
  - comprueba el compromiso GENESIS contra el sha_script esperado declarado;
  - comprueba las crudas del juez (declaradas, presentes, sha coincide y
    ademas listadas en "archivos");
  - comprueba el vinculo meta al compromiso anterior (y su coincidencia con
    el compromiso esperado, si se declara);
  - comprueba que el material privado declarado este listado en "archivos"
    y lo EXCLUYE del ZIP;
  - rechaza archivos presentes en la carpeta y no declarados;
  - NUNCA ejecuta contenido del paquete: cualquier clave "comandos" en las
    afirmaciones produce NO_VERIFICA (no existe contrato seguro para
    ejecutar comandos incrustados).

Lo que NO hace (limites, no garantias):
  - la verificacion es mecanica sobre lo declarado: no prueba procedencia,
    fecha real, ausencia de exposicion previa ni verdad de las afirmaciones;
  - un ZIP emitido significa "las comprobaciones mecanicas pasaron", nada
    mas; no da autoridad a la evidencia ni sustituye auditoria humana;
  - la fuerza del vinculo genesis/meta es la de los hashes esperados que el
    operador declare; el script no sabe de donde salieron.

ESTRUCTURA DE PAQUETE (propuesta propia de R21; NO se recibio contrato):
  <carpeta>/AFIRMACIONES.md + las rutas declaradas.

Bloque json de AFIRMACIONES.md:
  {"archivos": [{"ruta": "...", "sha256": "..."}],
   "log_modelo": {"ruta": "...", "cabeza": "...", "cola": "..."},
   "genesis_esperado": {"sha_script": "..."},        # opcional
   "crudas_juez": [{"ruta": "...", "sha256": "..."}],
   "meta": {"vinculo_compromiso_anterior": "..."},
   "compromiso_anterior_esperado": "...",            # opcional
   "material_privado": ["ruta", ...],
   "comandos": [...]                                  # PROHIBIDO
  }

Salida: JSON por stdout {"veredicto": "VERIFICA"|"NO_VERIFICA",
"fallos": [{"codigo", "detalle"}], "zip": {"ruta", "sha256"}|null}.
Codigo de salida: 0 si VERIFICA y el ZIP quedo escrito; 1 en otro caso.

Uso:
  python3 empacador_evidencia.py CARPETA [--zip RUTA.zip]
  El ZIP se escribe FUERA de la carpeta del paquete; si se pide dentro,
  es fallo (ZIP_DENTRO_DEL_PAQUETE).

CAMBIOS v2 (R22). Cada uno convierte un caso en NO_VERIFICA (rc 1, sin ZIP) con su codigo:
  A1 META_SIN_COMPROMISO_ESPERADO / COMPROMISO_FECHA_INVALIDA / COMPROMISO_NO_ANTERIOR: exige
     compromiso_anterior_esperado, compromiso_fecha ISO-8601 anterior al genesis del log.
  A2 PRIVADO_DETECTADO: escaner de contenido (rutas /Users/ /home/, correos, sk-, ghp_, AKIA) sobre
     TODO archivo presente salvo material_privado; configurable con --patron REGEX y --patrones ARCHIVO.
  A3 CRUDA_SIN_ROL / CRUDAS_SIN_ENTRADA / CRUDAS_SIN_SALIDA: rol entrada|salida, al menos una de cada.
  A4/N5 SYMLINK_PRESENTE / RAIZ_CON_SYMLINK: ningun symlink en la carpeta ni en la ruta de la carpeta.
  A5 AFIRMACIONES_LISTA_INVALIDA / AFIRMACION_SIN_EVIDENCIA / EVIDENCIA_NO_EN_ARCHIVOS.
  N1 ANCLAS_OBLIGATORIAS_FALTAN: cabeza, cola y genesis_esperado.sha_script obligatorios.
  N2 LOG_FUERA_DE_ARCHIVOS.  N3 NOMBRE_RESERVADO (MANIFIESTO_VERIFICACION.txt, sin importar mayusculas).
  N4 RUTA_DUPLICADA (normalizada).  N6 ESTRUCTURA_INVALIDA / ERROR_INTERNO: JSON raro => veredicto con codigo, sin traceback.
  N7 LOG_TS_INVALIDO / LOG_TS_NO_MONOTONO / LOG_TS_FUTURO.  X3 COMANDOS_INCRUSTADOS por clave en cualquier
     mayuscula o sinonimo, a cualquier profundidad.
CAMBIOS v2.1 (corrigen hallazgos reproducidos por I3): PRIVADO_EN_EVIDENCIA_REQUERIDA (log, crudas y evidencias no pueden ser
material_privado: B9/B10); ZIP_DESTINO_INVALIDO (--zip por symlink o existente: B14/B15); RUTA_NO_ASCII (nombres con
unicode/fullwidth/confusables: B3e); nombre reservado con espacio/punto/sin extension (B3a,b,f); claves de ejecucion
por fragmento tras NFKC (B4b-k); LOG_SEQ_NO_ENTERO (B13); LOG_TS_INVALIDO si el ano < 2020 (B5h); escaner ampliado:
C:\\Users, /users/ en cualquier caso, PEM, sk- desde 10, texto NFKC, base64 y gzip decodificados (B1c,d,e,f,g,h,i);
HARDLINK_PRESENTE (B11); BLOQUE_JSON_MULTIPLE (B12); TEXTO_FUERA_DEL_BLOQUE (A5: solo titulos # y lineas vacias).
CAMBIOS v2.3: campo opcional log_modelo.genesis_redactado {ruta, sha_entrada, motivo}. Si existe: el archivo redactado debe estar
en archivos, ser JSON con seq 0, tipo GENESIS_COMPROMISO, ts valido y su sha_entrada igual al declarado; motivo no vacio; el log
publico empieza en seq 1 con sha_previo = ese sha_entrada (la cadena se verifica con ese ancla); cabeza declarada = ese ancla;
GENESIS_NO_COINCIDE no aplica y genesis_esperado.sha_script deja de ser obligatorio (si se da genesis_esperado.sha_entrada debe
coincidir); un log que ademas trae seq 0 es GENESIS_DOBLE. El ts del redactado es el genesis para COMPROMISO_NO_ANTERIOR y el
orden de ts. Codigos nuevos: GENESIS_REDACTADO_INVALIDO, GENESIS_REDACTADO_SIN_MOTIVO, GENESIS_REDACTADO_FUERA_DE_ARCHIVOS,
GENESIS_REDACTADO_NO_COINCIDE, GENESIS_DOBLE. LIMITE: el contenido del genesis redactado NO es recomputable (por eso se redacta);
el ancla sha_entrada es una afirmacion del paquete, solo verifica que la cadena publica es coherente desde ella.
Sin genesis_redactado todo es igual que v2.2.
LIMITES v2/v2.1 (declarados): NO detecta correos ofuscados en palabras, rutas partidas en lineas, ni afirmaciones FALSAS con evidencia irrelevante (semantica). Sigue siendo verificacion MECANICA de lo declarado; el escaner es por patrones (no
detecta todo material privado); el compromiso y las anclas viven en AFIRMACIONES.md, que controla quien arma
el paquete: sin canal independiente, no es barrera de seguridad. NO verificado por I1 sobre su propia entrega.
"""
import argparse
import urllib.request
import urllib.error
import hashlib
import json
import os
import sys
import re
import gzip
import base64
import unicodedata
import time
import zipfile
from datetime import datetime, timezone

CERO = "0" * 64


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def extraer_afirmaciones(md):
    md = md.lstrip("\ufeff")
    marca = "```json"
    i = md.find(marca)
    if i < 0:
        return None, ("AFIRMACIONES_SIN_BLOQUE_JSON", "falta bloque ```json")
    j = md.find("```", i + len(marca))
    if j < 0:
        return None, ("BLOQUE_JSON_SIN_CIERRE", "falta cierre ```")
    if md.count("```") != 2:
        return None, ("BLOQUE_JSON_MULTIPLE", "AFIRMACIONES.md debe tener exactamente UN bloque ```json")
    fuera = md[:i] + md[j + 3:]
    if any(l.strip() and not l.lstrip().startswith("#") for l in fuera.splitlines()):
        return None, ("TEXTO_FUERA_DEL_BLOQUE", "solo se permiten titulos (#) y lineas vacias fuera del bloque json")
    try:
        return json.loads(md[i + len(marca):j]), None
    except ValueError:
        return None, ("BLOQUE_JSON_INVALIDO", "el bloque json no parsea")


def ruta_segura(ruta):
    if not isinstance(ruta, str) or ruta.strip() == "":
        return False
    if ruta.startswith("/") or ruta.startswith("\\"):
        return False
    return ".." not in ruta.replace("\\", "/").split("/")


def sha_entrada_esperado(prev, e):
    payload = json.dumps({"seq": e["seq"], "ts": e["ts"], "tipo": e["tipo"],
                          "datos": e["datos"]},
                         ensure_ascii=False, sort_keys=True)
    return sha_bytes((prev + sha_bytes(payload.encode("utf-8"))).encode("utf-8"))


def verificar_cadena(ruta_log, ancla=None):
    """Devuelve (fallos, cabeza, cola, genesis_datos). Corta al primer fallo
    de cadena: a partir de una ruptura nada posterior es verificable."""
    fallos = []
    prev = CERO if ancla is None else ancla
    n = 0 if ancla is None else 1
    entradas = 0
    cabeza = cola = None
    genesis_datos = None
    with open(ruta_log, encoding="utf-8") as f:
        for nlinea, linea in enumerate(f, 1):
            if not linea.strip():
                continue
            try:
                e = json.loads(linea)
            except ValueError:
                fallos.append(("LOG_LINEA_NO_JSON", "linea %d" % nlinea))
                return fallos, cabeza, cola, genesis_datos
            for k in ("seq", "ts", "tipo", "datos", "sha_previo", "sha_entrada"):
                if k not in e:
                    fallos.append(("LOG_CAMPO_FALTANTE",
                                   "linea %d: %s" % (nlinea, k)))
                    return fallos, cabeza, cola, genesis_datos
            if not isinstance(e["seq"], int) or isinstance(e["seq"], bool):
                fallos.append(("LOG_SEQ_NO_ENTERO", "linea %d" % nlinea))
                return fallos, cabeza, cola, genesis_datos
            if ancla is not None and e["seq"] == 0:
                fallos.append(("GENESIS_DOBLE", "linea %d: el log trae seq 0 y ademas se declara genesis_redactado" % nlinea))
                return fallos, cabeza, cola, genesis_datos
            if e["seq"] != n:
                fallos.append(("LOG_SEQ_ROTO",
                               "esperado %d, encontrado %d (reorden/insercion/borrado)"
                               % (n, e["seq"])))
                return fallos, cabeza, cola, genesis_datos
            if e["sha_previo"] != prev:
                fallos.append(("LOG_ENCADENAMIENTO_ROTO", "seq %d" % n))
                return fallos, cabeza, cola, genesis_datos
            if e["sha_entrada"] != sha_entrada_esperado(prev, e):
                fallos.append(("LOG_CONTENIDO_ALTERADO",
                               "seq %d (ts incluido en el hash)" % n))
                return fallos, cabeza, cola, genesis_datos
            if cabeza is None and ancla is not None:
                cabeza = ancla
                genesis_datos = None
            elif cabeza is None:
                cabeza = e["sha_entrada"]
                if e["tipo"] != "GENESIS_COMPROMISO":
                    fallos.append(("GENESIS_AUSENTE",
                                   "primera entrada tipo %s" % e["tipo"]))
                    genesis_datos = {}
                else:
                    genesis_datos = e["datos"] if isinstance(e["datos"], dict) else {}
            cola = e["sha_entrada"]
            prev = e["sha_entrada"]
            n += 1
            entradas += 1
    if entradas == 0:
        fallos.append(("LOG_VACIO", ruta_log))
    return fallos, cabeza, cola, genesis_datos



PATRONES_PRIVADO = [r"(?i)/users/[^\s\"']+", r"(?i)/home/[^\s\"']+", r"(?i)[a-z]:\\users\\[^\s\"']+",
                    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                    r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{10,}", r"ghp_[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{12,}",
                    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"]


def variantes_contenido(datos):
    """El contenido tal cual, normalizado NFKC (fullwidth), gunzip y base64 decodificado (una capa)."""
    vs = [datos]
    try:
        vs.append(unicodedata.normalize("NFKC", datos.decode("utf-8")).encode("utf-8"))
    except UnicodeDecodeError:
        pass
    try:
        vs.append(gzip.decompress(datos))
    except Exception:
        pass
    for m in re.finditer(rb"[A-Za-z0-9+/=]{24,}", datos):
        try:
            vs.append(base64.b64decode(m.group(0) + b"=" * (-len(m.group(0)) % 4)))
        except Exception:
            pass
    return vs
CLAVES_EJECUCION = {"comandos", "comando", "commands", "command", "cmd", "cmds", "exec", "execute", "ejecutar",
                    "ejecuta", "ejecucion", "run", "runs", "script", "scripts", "shell", "bash", "hook", "hooks",
                    "postinstall", "preinstall", "entrypoint", "args", "argv"}
RESERVADOS = {"manifiesto_verificacion.txt"}


def es_reservado(nombre):
    n = unicodedata.normalize("NFKC", os.path.basename(nombre)).lower().rstrip(" .")
    return n in RESERVADOS or n == "manifiesto_verificacion"


def ascii_ok(ruta):
    try:
        ruta.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def parse_ts(s):
    if not isinstance(s, str):
        return None
    try:
        t = s.strip().replace("Z", "+00:00").replace("z", "+00:00")
        d = datetime.fromisoformat(t)
        d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        return d if d.year >= 2020 else None
    except ValueError:
        return None


FRAGMENTOS_EJEC = ("comand", "command", "cmd", "exec", "ejecut", "shell", "hook", "eval", "python", "powershell",
                   "bash", "onstart", "onclose", "onexit", "precomm", "postcomm", "entrypoint", "postinstall", "preinstall")
EXACTAS_EJEC = {"sh", "run", "runs", "script", "scripts", "args", "argv", "zsh", "cron"}


def clave_ejecucion(k):
    kn = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKC", str(k)).lower())
    if str(k) == "sha_script":
        return False
    return kn in EXACTAS_EJEC or any(fr in kn for fr in FRAGMENTOS_EJEC)


def claves_ejecucion(obj, ruta="", out=None):
    out = [] if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            if clave_ejecucion(k):
                out.append(ruta + "/" + str(k))
            claves_ejecucion(v, ruta + "/" + str(k), out)
    elif isinstance(obj, list):
        for n, v in enumerate(obj):
            claves_ejecucion(v, "%s[%d]" % (ruta, n), out)
    return out


def norm(ruta):
    return os.path.normpath(ruta.replace("\\", "/")).replace(os.sep, "/")


HEX64 = re.compile(r"^[0-9a-f]{64}\Z")


def validar_genesis_redactado(gr, raiz, rutas_archivos):
    """Devuelve (ancla|None, ts_datetime|None, fallos)."""
    fl = []
    if not isinstance(gr, dict):
        return None, None, [("GENESIS_REDACTADO_INVALIDO", "genesis_redactado debe ser objeto")]
    ruta, sha_e, motivo = gr.get("ruta"), gr.get("sha_entrada"), gr.get("motivo")
    if not isinstance(motivo, str) or not motivo.strip():
        fl.append(("GENESIS_REDACTADO_SIN_MOTIVO", "motivo vacio o ausente"))
    if not isinstance(sha_e, str) or not HEX64.match(sha_e):
        fl.append(("GENESIS_REDACTADO_INVALIDO", "sha_entrada debe ser 64 hex minusculas"))
        sha_e = None
    elif sha_e == CERO:
        fl.append(("GENESIS_REDACTADO_INVALIDO", "sha_entrada de 64 ceros no es un ancla valida"))
        sha_e = None
    if not isinstance(ruta, str) or not ruta_segura(ruta):
        fl.append(("GENESIS_REDACTADO_INVALIDO", "ruta invalida: " + repr(ruta)))
        return None, None, fl
    ruta = norm(ruta)
    if ruta not in rutas_archivos:
        fl.append(("GENESIS_REDACTADO_FUERA_DE_ARCHIVOS", ruta))
        return None, None, fl
    rp = os.path.join(raiz, ruta)
    if os.path.islink(rp) or not os.path.isfile(rp):
        fl.append(("GENESIS_REDACTADO_INVALIDO", "archivo ausente: " + ruta))
        return None, None, fl
    try:
        with open(rp, encoding="utf-8") as fh:
            red = json.load(fh)
    except (ValueError, OSError):
        fl.append(("GENESIS_REDACTADO_INVALIDO", "el archivo redactado no es JSON"))
        return None, None, fl
    ts = None
    if not isinstance(red, dict) or type(red.get("seq")) is not int or red.get("seq") != 0 or red.get("tipo") != "GENESIS_COMPROMISO":
        fl.append(("GENESIS_REDACTADO_INVALIDO", "debe ser seq 0 tipo GENESIS_COMPROMISO"))
    else:
        ts = parse_ts(red.get("ts"))
        if ts is None:
            fl.append(("GENESIS_REDACTADO_INVALIDO", "ts invalido"))
        if red.get("sha_entrada") != sha_e:
            fl.append(("GENESIS_REDACTADO_NO_COINCIDE", "sha_entrada del archivo redactado distinto del declarado"))
    return (sha_e if not fl else None), ts, fl


HEXCOMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
GIT_VERIF = {"estado": "compromiso NO verificado"}
GH = {"url": None, "sha": None, "raw": None}
GH_RE = re.compile(r"^[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}\Z")


class _MismoHost(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from urllib.parse import urlparse
        if urlparse(newurl).scheme != "https" or urlparse(newurl).hostname != "api.github.com":
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _fecha_iso(txt):
    try:
        d = datetime.fromisoformat(txt.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    return d if d.tzinfo else None


def verificar_compromiso_github(github, vinculo, genesis_ts):
    """Devuelve lista de (codigo, detalle). Solo urllib (stdlib) contra api.github.com; nunca git ni subprocesos."""
    if not isinstance(github, str) or not GH_RE.match(github) or github.split("/")[1] in (".", ".."):
        return [("COMPROMISO_GITHUB_INVALIDO", "--github debe ser OWNER/REPO valido")]
    if not isinstance(vinculo, str) or not HEXCOMMIT.match(vinculo):
        return [("COMPROMISO_NO_EXISTE", "el vinculo no es un hash de commit (40 o 64 hex minusculas)")]
    url = "https://api.github.com/repos/%s/commits/%s" % (github, vinculo)
    GH["url"] = url
    try:
        op = urllib.request.build_opener(_MismoHost)
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "empacador-evidencia-v3_0"})
        with op.open(req, timeout=20) as r:
            raw = r.read(1000001)
            codigo = r.status
    except urllib.error.HTTPError as e:
        if e.code in (404, 422):
            return [("COMPROMISO_NO_EXISTE", "GitHub respondio %d: el commit %s no existe en %s" % (e.code, vinculo, github))]
        return [("COMPROMISO_NO_VERIFICABLE", "GitHub respondio %d" % e.code)]
    except (OSError, ValueError) as e:
        return [("COMPROMISO_NO_VERIFICABLE", "red o respuesta fallida: %s" % type(e).__name__)]
    if codigo != 200 or len(raw) > 1000000:
        return [("COMPROMISO_NO_VERIFICABLE", "respuesta no usable (estado %s, %d bytes)" % (codigo, len(raw)))]
    GH["raw"] = raw
    GH["sha"] = hashlib.sha256(raw).hexdigest()
    try:
        d = json.loads(raw.decode("utf-8"))
        sha = d["sha"]; fecha = d["commit"]["committer"]["date"]
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return [("COMPROMISO_NO_VERIFICABLE", "respuesta de GitHub sin sha o commit.committer.date")]
    if sha != vinculo:
        return [("COMPROMISO_NO_EXISTE", "el sha de la respuesta (%s) no es el hash pedido" % sha)]
    cd = _fecha_iso(fecha)
    if cd is None:
        return [("COMPROMISO_NO_VERIFICABLE", "fecha del commit ilegible")]
    if genesis_ts is None:
        return [("COMPROMISO_NO_ANTERIOR", "no hay fecha de genesis contra la cual comparar")]
    if not (cd < genesis_ts):
        return [("COMPROMISO_NO_ANTERIOR", "fecha del commit %s no es anterior al genesis %s" % (cd.isoformat(), genesis_ts.isoformat()))]
    GIT_VERIF["estado"] = "compromiso existe en GitHub (%s): %s, committer.date %s anterior al genesis; la fecha la escribe quien hizo el commit" % (github, vinculo, cd.isoformat())
    return []


def validar(raiz, zipdest, patrones_extra, github=None):
    fallos = []

    def f(codigo, detalle):
        fallos.append((codigo, detalle))

    # A4/N5: symlinks en la ruta de la carpeta y dentro
    # v2.2: solo es fallo si la carpeta MISMA es symlink; los symlinks del sistema en los ancestros (macOS /var, /tmp) no
    if os.path.islink(raiz.rstrip(os.sep) or os.sep):
        f("RAIZ_CON_SYMLINK", raiz)
    if not os.path.isdir(raiz):
        f("CARPETA_AUSENTE", raiz)
        return fallos, None, None
    presentes = []
    for base, dirs, nombres in os.walk(raiz, followlinks=False):
        for nombre in dirs + nombres:
            p = os.path.join(base, nombre)
            if os.path.islink(p):
                f("SYMLINK_PRESENTE", os.path.relpath(p, raiz))
        for nombre in nombres:
            p = os.path.join(base, nombre)
            if not os.path.islink(p):
                presentes.append(os.path.relpath(p, raiz).replace(os.sep, "/"))
                try:
                    if os.stat(p).st_nlink > 1:
                        f("HARDLINK_PRESENTE", os.path.relpath(p, raiz))
                except OSError:
                    pass
                if not ascii_ok(nombre):
                    f("RUTA_NO_ASCII", os.path.relpath(p, raiz))
            if es_reservado(nombre):
                f("NOMBRE_RESERVADO", os.path.relpath(p, raiz))
    md_path = os.path.join(raiz, "AFIRMACIONES.md")
    af = {}
    if os.path.islink(md_path) or not os.path.isfile(md_path):
        f("AFIRMACIONES_AUSENTE", md_path)
    else:
        with open(md_path, encoding="utf-8", errors="replace") as fh:
            af, err = extraer_afirmaciones(fh.read())
        if err:
            f(*err)
            af = {}
    if not isinstance(af, dict):
        f("ESTRUCTURA_INVALIDA", "el bloque json no es un objeto")
        af = {}

    for ruta_k in claves_ejecucion(af):
        f("COMANDOS_INCRUSTADOS", "clave de ejecucion en afirmaciones: " + ruta_k)

    def lista(k, tipo=list):
        v = af.get(k)
        if v is None:
            return tipo()
        if not isinstance(v, tipo):
            f("ESTRUCTURA_INVALIDA", "%s debe ser %s" % (k, tipo.__name__))
            return tipo()
        return v

    archivos = lista("archivos"); crudas = lista("crudas_juez"); privado = lista("material_privado")
    meta = lista("meta", dict); log_spec = lista("log_modelo", dict); genesis_esperado = lista("genesis_esperado", dict)
    afirmaciones = lista("afirmaciones")
    compromiso_esperado = af.get("compromiso_anterior_esperado")

    rutas_archivos = []
    vistas = set()
    for item in archivos:
        ruta = item.get("ruta") if isinstance(item, dict) else None
        if not ruta_segura(ruta):
            f("RUTA_INVALIDA", repr(ruta))
            continue
        nr = norm(ruta)
        if nr in vistas or nr.lower() in {v.lower() for v in vistas if v != nr} :
            f("RUTA_DUPLICADA", ruta)
        vistas.add(nr)
        if es_reservado(nr):
            f("NOMBRE_RESERVADO", ruta)
        if not ascii_ok(ruta):
            f("RUTA_NO_ASCII", repr(ruta))
        rutas_archivos.append(nr)
        p = os.path.join(raiz, nr)
        if os.path.islink(p):
            continue
        if not os.path.isfile(p):
            f("ARCHIVO_AUSENTE", ruta)
        elif sha_archivo(p) != item.get("sha256"):
            f("SHA_NO_COINCIDE", ruta)

    # LOG
    cabeza = cola = None
    log_ruta = log_spec.get("ruta")
    genesis_datos = None
    if not log_ruta:
        f("LOG_NO_DECLARADO", "falta log_modelo.ruta en afirmaciones")
    elif not ruta_segura(log_ruta):
        f("RUTA_INVALIDA", "log: " + repr(log_ruta))
    else:
        log_ruta = norm(log_ruta)
        if log_ruta not in rutas_archivos:
            f("LOG_FUERA_DE_ARCHIVOS", log_ruta)
        lp = os.path.join(raiz, log_ruta)
        if os.path.islink(lp) or not os.path.isfile(lp):
            f("LOG_AUSENTE", log_ruta)
        else:
            ancla, ts_red = None, None
            gr = log_spec.get("genesis_redactado")
            if gr is not None:
                ancla, ts_red, fr = validar_genesis_redactado(gr, raiz, rutas_archivos)
                for c, d in fr:
                    f(c, d)
            if gr is not None and ancla is None:
                f_log = []
            else:
                f_log, cabeza, cola, genesis_datos = verificar_cadena(lp, ancla)
            for c, d in f_log:
                f(c, d)
            ts_prev, ahora = ts_red, datetime.now(timezone.utc)
            primero = ts_red
            try:
                with open(lp, encoding="utf-8") as fh:
                    for nl, linea in enumerate(fh, 1):
                        if not linea.strip():
                            continue
                        e = json.loads(linea)
                        t = parse_ts(e.get("ts"))
                        if t is None:
                            f("LOG_TS_INVALIDO", "linea %d" % nl); break
                        if primero is None:
                            primero = t
                        if ts_prev is not None and t < ts_prev:
                            f("LOG_TS_NO_MONOTONO", "linea %d" % nl); break
                        if t > ahora:
                            f("LOG_TS_FUTURO", "linea %d" % nl); break
                        ts_prev = t
            except (ValueError, TypeError, AttributeError):
                pass
            if gr is None and not (log_spec.get("cabeza") and log_spec.get("cola") and genesis_esperado.get("sha_script")):
                f("ANCLAS_OBLIGATORIAS_FALTAN", "cabeza, cola y genesis_esperado.sha_script son obligatorios")
            elif gr is not None and not (log_spec.get("cabeza") and log_spec.get("cola")):
                f("ANCLAS_OBLIGATORIAS_FALTAN", "cabeza y cola son obligatorios")
            if gr is not None and ancla is not None:
                se = genesis_esperado.get("sha_entrada")
                if se is not None and se != ancla:
                    f("GENESIS_REDACTADO_NO_COINCIDE", "genesis_esperado.sha_entrada distinto del ancla declarada")
            if cabeza is not None and log_spec.get("cabeza") and cabeza != log_spec.get("cabeza"):
                f("CABEZA_NO_COINCIDE", "declarada %s, recomputada %s" % (log_spec.get("cabeza"), cabeza))
            if cola is not None and log_spec.get("cola") and cola != log_spec.get("cola"):
                f("COLA_NO_COINCIDE", "declarada %s, recomputada %s" % (log_spec.get("cola"), cola))
            elif cola is None and log_spec.get("cola") and any(c == "LOG_VACIO" for c, _ in f_log):
                f("COLA_NO_COINCIDE", "declarada %s, la cadena no produjo cola (log vacio)" % log_spec.get("cola"))
            sse = genesis_esperado.get("sha_script")
            if gr is None and sse and genesis_datos is not None and genesis_datos.get("sha_script") != sse:
                f("GENESIS_NO_COINCIDE", "sha_script del genesis %s, esperado %s" % (genesis_datos.get("sha_script"), sse))
            # A1: compromiso fechado y anterior
            cf = parse_ts(meta.get("compromiso_fecha") if isinstance(meta, dict) else None)
            if cf is None:
                f("COMPROMISO_FECHA_INVALIDA", "meta.compromiso_fecha debe ser ISO-8601")
            elif primero is not None and not (cf < primero):
                f("COMPROMISO_NO_ANTERIOR", "compromiso_fecha %s no es anterior al genesis %s" % (cf.isoformat(), primero.isoformat()))

    # CRUDAS con rol
    roles = set()
    if not crudas:
        f("CRUDAS_NO_DECLARADAS", "crudas_juez vacio o ausente")
    for item in crudas:
        ruta = item.get("ruta") if isinstance(item, dict) else None
        if not ruta_segura(ruta):
            f("RUTA_INVALIDA", "cruda: " + repr(ruta))
            continue
        nr = norm(ruta)
        rol = item.get("rol")
        if rol not in ("entrada", "salida"):
            f("CRUDA_SIN_ROL", "%s: rol=%r" % (ruta, rol))
        else:
            roles.add(rol)
        p = os.path.join(raiz, nr)
        if os.path.islink(p):
            continue
        if not os.path.isfile(p):
            f("CRUDA_AUSENTE", ruta)
        elif sha_archivo(p) != item.get("sha256"):
            f("CRUDA_SHA_NO_COINCIDE", ruta)
        if nr not in rutas_archivos:
            f("CRUDA_NO_LISTADA_EN_ARCHIVOS", ruta)
    if crudas and "entrada" not in roles:
        f("CRUDAS_SIN_ENTRADA", "ninguna cruda con rol entrada")
    if crudas and "salida" not in roles:
        f("CRUDAS_SIN_SALIDA", "ninguna cruda con rol salida")

    # META vinculo
    vinculo = meta.get("vinculo_compromiso_anterior") if isinstance(meta, dict) else None
    if not vinculo:
        f("META_SIN_VINCULO", "meta.vinculo_compromiso_anterior ausente o vacio")
    if not compromiso_esperado:
        f("META_SIN_COMPROMISO_ESPERADO", "compromiso_anterior_esperado es obligatorio")
    elif vinculo and vinculo != compromiso_esperado:
        f("VINCULO_NO_COINCIDE", "vinculo %s, esperado %s" % (vinculo, compromiso_esperado))
    if github is not None:
        if not isinstance(github, str) or not GH_RE.match(github) or github.split("/")[1] in (".", ".."):
            f("COMPROMISO_GITHUB_INVALIDO", "--github debe ser OWNER/REPO valido")
        elif vinculo:
            for c, d in verificar_compromiso_github(github, vinculo, locals().get("primero")):
                f(c, d)

    # privado declarado
    privados_norm = set()
    for ruta in privado:
        if not ruta_segura(ruta):
            f("RUTA_INVALIDA", "privado: " + repr(ruta))
        else:
            privados_norm.add(norm(ruta))
            if norm(ruta) not in rutas_archivos:
                f("PRIVADO_NO_DECLARADO", ruta)

    requeridos = set()
    if isinstance(log_ruta, str) and ruta_segura(log_ruta):
        requeridos.add(norm(log_ruta))
    for item in crudas:
        if isinstance(item, dict) and ruta_segura(item.get("ruta")):
            requeridos.add(norm(item["ruta"]))
    _gr = log_spec.get("genesis_redactado") if isinstance(log_spec, dict) else None
    if isinstance(_gr, dict) and ruta_segura(_gr.get("ruta")):
        requeridos.add(norm(_gr["ruta"]))
    for a_ in afirmaciones:
        if isinstance(a_, dict) and isinstance(a_.get("evidencia"), list):
            requeridos |= {norm(r) for r in a_["evidencia"] if isinstance(r, str) and ruta_segura(r)}
    for r in sorted(requeridos & privados_norm):
        f("PRIVADO_EN_EVIDENCIA_REQUERIDA", "%s es material_privado pero es log/cruda/evidencia requerida" % r)

    # A5 afirmaciones con evidencia
    if not afirmaciones:
        f("AFIRMACIONES_LISTA_INVALIDA", "afirmaciones debe ser una lista no vacia de {texto, evidencia:[rutas]}")
    for n, a in enumerate(afirmaciones):
        if not isinstance(a, dict) or not isinstance(a.get("texto"), str) or not a.get("texto").strip():
            f("AFIRMACIONES_LISTA_INVALIDA", "afirmacion %d sin texto" % n); continue
        ev = a.get("evidencia")
        if not isinstance(ev, list) or not ev:
            f("AFIRMACION_SIN_EVIDENCIA", "afirmacion %d" % n); continue
        for r in ev:
            if not isinstance(r, str) or ruta_segura(r) is False or norm(r) not in rutas_archivos:
                f("EVIDENCIA_NO_EN_ARCHIVOS", "afirmacion %d: %r" % (n, r))

    declaradas = set(rutas_archivos) | {"AFIRMACIONES.md"}
    if isinstance(log_ruta, str) and ruta_segura(log_ruta):
        declaradas.add(norm(log_ruta))
    for rel in presentes:
        if rel not in declaradas:
            f("ARCHIVO_NO_DECLARADO", rel)

    # A2 escaner de contenido (todo lo presente, salvo privado declarado)
    pats = [re.compile(p.encode()) for p in PATRONES_PRIVADO + patrones_extra]
    for rel in presentes:
        if rel in privados_norm:
            continue
        try:
            datos = open(os.path.join(raiz, rel), "rb").read()
        except OSError:
            continue
        hit = False
        for v in variantes_contenido(datos):
            for pt in pats:
                if pt.search(v):
                    f("PRIVADO_DETECTADO", "%s: patron %s" % (rel, pt.pattern.decode()[:30])); hit = True; break
            if hit:
                break
        if not hit and any(pt.search(rel.encode()) for pt in pats):
            f("PRIVADO_DETECTADO", "%s: en el nombre de archivo" % rel)

    # v2.2: el destino del --zip se resuelve por el directorio PADRE real (ancestros del sistema no cuentan)
    zip_abs = os.path.abspath(zipdest)
    raiz_real = os.path.realpath(raiz)
    padre_real = os.path.realpath(os.path.dirname(zip_abs))
    destino_real = os.path.join(padre_real, os.path.basename(zip_abs))
    if destino_real == raiz_real or destino_real.startswith(raiz_real + os.sep) or padre_real == raiz_real or padre_real.startswith(raiz_real + os.sep):
        f("ZIP_DENTRO_DEL_PAQUETE", zipdest)
    if os.path.islink(zip_abs):
        f("ZIP_DESTINO_INVALIDO", "el destino del --zip es un symlink")
    if os.path.lexists(zip_abs):
        f("ZIP_DESTINO_INVALIDO", "el destino del --zip ya existe; no se sobrescribe")
    return fallos, (rutas_archivos, privados_norm, log_ruta, cabeza, cola, vinculo), af


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta", help="carpeta del paquete con AFIRMACIONES.md")
    ap.add_argument("--zip", dest="zipdest", default=None)
    ap.add_argument("--patron", action="append", default=[], help="regex extra del escaner de privado (repetible)")
    ap.add_argument("--github", default=None, help="OWNER/REPO: verifica por la API publica de GitHub (urllib) que el compromiso anterior existe y su fecha es anterior al genesis")
    ap.add_argument("--patrones", default=None, help="archivo con un regex por linea")
    _av = sys.argv[1:]
    for _i, _x in enumerate(_av):
        if _x == "--github" and _i + 1 < len(_av) and _av[_i + 1].startswith("-"):
            _av[_i:_i + 2] = ["--github=" + _av[_i + 1]]
            break
    a = ap.parse_args(_av)
    raiz = os.path.normpath(a.carpeta)
    zipdest = a.zipdest or (raiz + "_revisor.zip")
    extra = list(a.patron)
    if a.patrones:
        extra += [l.strip() for l in open(a.patrones, encoding="utf-8") if l.strip()]
    zip_info = None
    try:
        fallos, ctx, af = validar(raiz, zipdest, extra, a.github)
        if not fallos:
            rutas_archivos, privados, log_ruta, cabeza, cola, vinculo = ctx
            incluir = ["AFIRMACIONES.md"] + sorted(r for r in rutas_archivos if r not in privados)
            lineas = ["MANIFIESTO DE VERIFICACION MECANICA (empacador_evidencia_v3_0.py, R31)",
                      "veredicto: VERIFICA (todas las comprobaciones mecanicas pasaron)",
                      "archivos incluidos: %d; privados excluidos: %d" % (len(incluir), len(privados)),
                      "log: %s" % log_ruta, "cabeza: %s" % cabeza, "cola: %s" % cola,
                      "vinculo_compromiso_anterior: %s" % vinculo,
                      GIT_VERIF["estado"],
                      ("github_url: %s" % GH["url"]) if GH["raw"] is not None else "github_url: (no consultado)",
                      ("github_respuesta_sha256: %s" % GH["sha"]) if GH["raw"] is not None else "github_respuesta_sha256: (no consultado)",
                      "sin marca de tiempo: manifiesto y zip son deterministicos", ""]
            for r in incluir:
                lineas.append("%s  %s" % (sha_archivo(os.path.join(raiz, r)), r))
            manifiesto = ("\n".join(lineas) + "\n").encode("utf-8")
            zip_abs = os.path.abspath(zipdest)
            with zipfile.ZipFile(zip_abs, "w", zipfile.ZIP_DEFLATED) as z:
                for r in incluir + ["MANIFIESTO_VERIFICACION.txt"]:
                    datos = manifiesto if r == "MANIFIESTO_VERIFICACION.txt" else open(os.path.join(raiz, r), "rb").read()
                    info = zipfile.ZipInfo(r, date_time=(1980, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = 0o644 << 16
                    z.writestr(info, datos)
            zip_info = {"ruta": zip_abs, "sha256": sha_archivo(zip_abs)}
            if GH["raw"] is not None:
                rp = zip_abs + ".respuesta_github.json"
                with open(rp, "wb") as fh: fh.write(GH["raw"])
                zip_info["respuesta_github"] = {"ruta": rp, "sha256": GH["sha"]}
    except Exception as e:  # N6: nunca traceback; veredicto con codigo
        fallos = [("ERROR_INTERNO", "%s: %s" % (type(e).__name__, str(e)[:120]))]
        zip_info = None
    print(json.dumps({"paquete": os.path.abspath(raiz), "veredicto": "NO_VERIFICA" if fallos else "VERIFICA",
                      "fallos": [{"codigo": c, "detalle": d} for c, d in fallos], "zip": zip_info},
                     ensure_ascii=False, indent=1))
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
