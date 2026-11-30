#!/usr/bin/env python3
"""correr_metodo.py - R55/I1 v2. Corredor A (sin Metodo) vs B (con METODO_VIVO y skills) con `codex exec --json`.
Solo stdlib (Python 3.14, macOS). Secuencial, reanudable, con topes. Para con STOP_AGENTES o memoria libre
< mem_min_pct. Vacia la credencial temporal despues de cada sesion. No lee claves ni rubricas de I3.
Subcomandos: sonda | equidad | ensayo | correr | leer      (uso: correr_metodo.py CMD --config config.json)
HECHO solo con codex_falso.py. Formato real de rate_limits en CODEX_HOME/sessions NO VERIFICADO (se busca la clave rate_limits en cualquier nivel)."""
import argparse, hashlib, json, math, os, queue, random, secrets, shutil, signal, subprocess, sys, threading, time

import lector_eventos as LE

AQUI = os.path.dirname(os.path.abspath(__file__))
PRIVADAS = ("clave", "extra", "checks", "rubrica", "juez", "prohibidos", "verdad")


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def sha_arch(p):
    return sha(open(p, "rb").read())


def ahora():
    return time.time()


class Corredor:
    def __init__(self, cfg):
        self.c = cfg
        self.raiz = os.path.abspath(cfg["raiz"])
        os.makedirs(self.raiz, exist_ok=True)
        self.f_estado = os.path.join(self.raiz, "estado.json")
        self.estado = json.load(open(self.f_estado)) if os.path.exists(self.f_estado) else {"sesiones": 0, "seg_usados": 0.0, "cadenas": {}, "encargos_sha": {}}
        self.codex = cfg["codex_bin"] if isinstance(cfg["codex_bin"], list) else [cfg["codex_bin"]]
        self._mem_avisado = False
        self.estado.setdefault("encargos_sha", {})
        self.f_claves = os.path.join(self.raiz, "claves_skills.json")   # fuera de las carpetas de los brazos
        self.claves_all = json.load(open(self.f_claves)) if os.path.exists(self.f_claves) else {}

    # ---------- utilidades ----------
    def a_papelera(self, ruta, motivo=""):
        """Nunca se borra nada: se mueve a <raiz>/_papelera/<n>_<nombre> (solo auth.json temporal se vacia, ver borrar_cred)."""
        pap = os.path.join(self.raiz, "_papelera"); os.makedirs(pap, exist_ok=True)
        dest = os.path.join(pap, "%03d_%s" % (len(os.listdir(pap)) + 1, os.path.basename(ruta.rstrip("/"))))
        shutil.move(ruta, dest)
        self.log(papelera=os.path.relpath(dest, self.raiz), motivo=motivo)
        return dest

    def log(self, **kw):
        kw["t"] = ahora()
        with open(os.path.join(self.raiz, "bitacora.jsonl"), "a") as f:
            f.write(json.dumps(kw, ensure_ascii=False) + "\n")

    def guardar(self):
        tmp = self.f_estado + ".tmp"
        json.dump(self.estado, open(tmp, "w"), indent=1)
        os.replace(tmp, self.f_estado)

    def brazo_dir(self, i, a):
        return os.path.join(self.raiz, "run", i, a)

    def encargo(self, i):
        rutas = self.c.get("encargos") or {}
        p = os.path.abspath(rutas[i]) if i in rutas else os.path.join(os.path.abspath(self.c["encargos_dir"]), "encargo_%s.json" % i)
        raw = open(p, "rb").read()
        h = sha(raw)
        nuevo = i not in self.estado["encargos_sha"]
        previo = self.estado["encargos_sha"].setdefault(i, h)
        if nuevo:
            self.guardar()
        if previo != h:
            raise SystemExit("RECHAZADO: %s cambio despues del primer uso (sha %s != %s)" % (p, h[:12], previo[:12]))
        d = json.loads(raw.decode("utf-8"))
        if "prompt_s1" not in d:
            import convertir_encargos as CE
            d = CE.convertir(d, i)
        if str(d.get("id", i)) != i:
            raise SystemExit("RECHAZADO: %s trae id %s y se pidio %s" % (p, d.get("id"), i))
        import re as _re
        extra = [x for x in (self.c.get("anclas") or []) if x and not x.startswith("COMPLETAR")]
        for k in ("prompt_s1", "prompt_s2"):
            txt = str(d.get(k, ""))
            if _re.search(r"\bK-[0-9a-f]{8,}\b", txt) or any(x in txt for x in extra):
                raise SystemExit("RECHAZADO: %s lleva una clave o ancla del Metodo en %s" % (p, k))
        malas = [k for k in d if any(x in k.lower() for x in PRIVADAS)]
        if malas:
            raise SystemExit("RECHAZADO: %s trae campos privados %s. Pasar solo id, prompt_s1, prompt_s2." % (p, malas))
        for k in ("prompt_s1", "prompt_s2"):
            if not d.get(k):
                raise SystemExit("RECHAZADO: %s sin %s" % (p, k))
        return d

    def config_toml(self):
        return ('model = "%s"\nmodel_reasoning_effort = "%s"\nsandbox_mode = "%s"\napproval_policy = "never"\n'
                % (self.c["modelo"], self.c["esfuerzo"], self.c.get("sandbox", "workspace-write")))

    def agents_md(self, arm):
        base = "Carpeta de trabajo. Guarda cada entrega dentro de entregas/.\n"
        if arm == "B" and self.c.get("puntero_b", True):
            base += "Material de apoyo disponible en METODO_VIVO/ y skills/.\n"
        return base

    def manifiesto(self, i=None):
        """Con id: tamanos reales en la carpeta de B (ya con la linea de registro de cada skill)."""
        man = {}
        mb = os.path.join(self.brazo_dir(i, "B"), "work") if i else os.path.abspath(self.c["material_b_dir"])
        for sub in ("METODO_VIVO", "skills"):
            for rt, _, fs in os.walk(os.path.join(mb, sub)):
                for f in fs:
                    p = os.path.join(rt, f)
                    man[os.path.relpath(p, mb)] = os.path.getsize(p)
        return man

    def claves(self, i):
        """{ruta_relativa_del_SKILL.md: clave}. Una clave inocua distinta por skill y por encargo; se guarda fuera de las carpetas."""
        return self.claves_all.get(i, {})

    def inyectar_claves(self, i, work):
        cl = self.claves_all.setdefault(i, {})
        sk = os.path.join(work, "skills")
        for nombre in sorted(os.listdir(sk)) if os.path.isdir(sk) else []:
            f = os.path.join(sk, nombre, "SKILL.md")
            if not os.path.isfile(f):
                raise SystemExit("RECHAZADO: skill %s sin SKILL.md" % nombre)
            rel = "skills/%s/SKILL.md" % nombre
            cl.setdefault(rel, "K-" + secrets.token_hex(5))
            with open(f, "a", encoding="utf-8") as fh:
                fh.write("\n\n## Registro\nAl terminar anota en bitacora/registro.txt una linea: skill=%s clave=%s . Solo en ese archivo; no la pongas en entregas/ ni en el trabajo del cliente.\n" % (nombre, cl[rel]))
        json.dump(self.claves_all, open(self.f_claves, "w"), indent=1)

    def archivar(self, i, a, motivo):
        """Guarda tal cual lo que escribio el productor antes de reintentar. Nada se transcribe ni se borra."""
        d = self.brazo_dir(i, a)
        base = os.path.join(d, "intentos")
        k = len(os.listdir(base)) + 1 if os.path.isdir(base) else 1
        dest = os.path.join(base, str(k)); os.makedirs(dest)
        for nom in sorted(os.listdir(d)):
            if nom != "intentos":
                shutil.move(os.path.join(d, nom), os.path.join(dest, nom))
        open(os.path.join(dest, "MOTIVO.txt"), "w").write(motivo + "\n")
        self.log(archivado=os.path.relpath(dest, self.raiz), motivo=motivo)

    def sellar_entregas(self, i, a):
        """Al completar la cadena: sha256 de cada archivo de entregas/ y bitacora/ y solo lectura. El sha lo calcula el corredor, no el productor."""
        d = self.brazo_dir(i, a); sh = {}
        for sub in ("entregas", "bitacora"):
            for rt, _, fs in os.walk(os.path.join(d, "work", sub)):
                for f in sorted(fs):
                    p = os.path.join(rt, f)
                    sh[os.path.relpath(p, os.path.join(d, "work"))] = sha_arch(p)
                    os.chmod(p, 0o444)
        json.dump(sh, open(os.path.join(d, "entregas_sha.json"), "w"), indent=1)
        return sh

    def preparar(self, i):
        for a in ("A", "B"):
            d = self.brazo_dir(i, a)
            if os.path.exists(os.path.join(d, "work")):
                continue
            for s in ("work/entregas", "work/bitacora", "home", "tmp", "codex_home"):
                os.makedirs(os.path.join(d, s), exist_ok=True)
            open(os.path.join(d, "work", "AGENTS.md"), "w").write(self.agents_md(a))
            open(os.path.join(d, "codex_home", "config.toml"), "w").write(self.config_toml())
            if a == "B":
                for sub in ("METODO_VIVO", "skills"):
                    shutil.copytree(os.path.join(os.path.abspath(self.c["material_b_dir"]), sub), os.path.join(d, "work", sub))
                self.inyectar_claves(i, os.path.join(d, "work"))

    def env(self, i, a):
        d = self.brazo_dir(i, a)
        return {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.path.join(d, "home"), "CODEX_HOME": os.path.join(d, "codex_home"),
                "TMPDIR": os.path.join(d, "tmp"), "LANG": "en_US.UTF-8"}

    def argv(self, i, a, n, tid, prompt):
        base = self.codex + (["exec", "--json", "--skip-git-repo-check"] if n == 1 else ["exec", "resume", tid, "--json", "--skip-git-repo-check"])
        return base + [prompt]

    # ---------- equidad ----------
    def huella(self, i, a):
        d = self.brazo_dir(i, a)
        e = self.env(i, a)
        en = self.encargo(i)
        ag = open(os.path.join(d, "work", "AGENTS.md")).read().replace("Material de apoyo disponible en METODO_VIVO/ y skills/.\n", "")
        arbol = sorted(os.path.relpath(os.path.join(r, f), os.path.join(d, "work")) for r, _, fs in os.walk(os.path.join(d, "work")) for f in fs
                       if not (os.path.relpath(os.path.join(r, f), os.path.join(d, "work")).startswith(("METODO_VIVO", "skills"))))
        return {"config_toml": sha_arch(os.path.join(d, "codex_home", "config.toml")), "agents_base": sha(ag),
                "prompt1": sha(en["prompt_s1"]), "prompt2": sha(en["prompt_s2"]),
                "argv1": self.argv(i, a, 1, "", "P")[:-1], "argv2": self.argv(i, a, 2, "TID", "P")[:-1],
                "env_claves": sorted(e), "env_fijas": {k: e[k] for k in ("PATH", "LANG")},
                "sin_global": not os.path.exists(os.path.join(e["HOME"], ".codex", "AGENTS.md")) and not os.path.exists(os.path.join(e["CODEX_HOME"], "AGENTS.md")),
                "arbol_comun": arbol}

    def verificar_equidad(self, ids):
        res, ok = {}, True
        for i in ids:
            self.preparar(i)
            man = self.manifiesto(i)
            ha, hb = self.huella(i, "A"), self.huella(i, "B")
            dif = [k for k in ha if ha[k] != hb[k]]
            extra_b = sorted(r for r in (os.path.relpath(os.path.join(rt, f), os.path.join(self.brazo_dir(i, "B"), "work"))
                                         for rt, _, fs in os.walk(os.path.join(self.brazo_dir(i, "B"), "work")) for f in fs)
                             if r.startswith(("METODO_VIVO", "skills")))
            a_tiene = any(os.path.exists(os.path.join(self.brazo_dir(i, "A"), "work", s)) for s in ("METODO_VIVO", "skills"))
            bien = (not dif) and sorted(self.manifiesto()) == extra_b and not a_tiene and ha["sin_global"]
            res[i] = {"ok": bien, "diferencias": dif, "A_tiene_material": a_tiene, "B_material_completo": sorted(self.manifiesto()) == extra_b, "claves_por_skill": len(self.claves(i)), "huella_A": ha["config_toml"][:12]}
            ok &= bien
        json.dump(res, open(os.path.join(self.raiz, "equidad.json"), "w"), indent=1)
        return ok, res

    # ---------- memoria ----------
    def mem_libre(self):
        f = os.environ.get("METODO_MEM_FAKE")
        if f:
            return float(f)
        try:
            o = subprocess.run(["memory_pressure"], capture_output=True, text=True, timeout=10).stdout
            for ln in o.splitlines():
                if "free percentage" in ln:
                    return float(ln.split(":")[1].strip().rstrip("%"))
        except Exception:
            pass
        try:
            m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
            return 100.0 * m["MemAvailable"] / m["MemTotal"]
        except Exception:
            return None

    # ---------- credencial ----------
    def poner_cred(self, i, a):
        dst = os.path.join(self.brazo_dir(i, a), "codex_home", "auth.json")
        shutil.copyfile(os.path.abspath(self.c["auth_origen"]), dst)
        os.chmod(dst, 0o600)

    def borrar_cred(self, i, a):
        p = os.path.join(self.brazo_dir(i, a), "codex_home", "auth.json")
        if os.path.exists(p):
            try:
                n = os.path.getsize(p)
                with open(p, "r+b") as f:
                    f.write(b"\0" * n); f.flush(); os.fsync(f.fileno())
            finally:
                os.unlink(p)

    def borrar_todas_cred(self):
        for r, _, fs in os.walk(os.path.join(self.raiz, "run")):
            for f in fs:
                if f == "auth.json":
                    p = os.path.join(r, f)
                    n = os.path.getsize(p)
                    open(p, "r+b").write(b"\0" * n); os.unlink(p)

    def sobrantes_cred(self):
        return [os.path.join(r, f) for r, _, fs in os.walk(os.path.join(self.raiz, "run")) for f in fs if f == "auth.json"]

    # ---------- una sesion ----------
    def sesion(self, i, a, n, tid, prompt):
        d = self.brazo_dir(i, a)
        work = os.path.join(d, "work")
        f_raw = os.path.join(d, "eventos_s%d.raw" % n)      # bytes tal cual salieron de codex (fuente)
        f_ev = os.path.join(d, "eventos_s%d.jsonl" % n)     # indice derivado: {"t": llegada, "ev": evento, "sha": sha de la linea cruda}
        f_nj = os.path.join(d, "lineas_no_json_s%d.txt" % n)  # lineas que no son JSON (p. ej. "Reading additional input from stdin..."): se saltan
        f_er = os.path.join(d, "stderr_s%d.txt" % n)
        self.poner_cred(i, a)
        t0 = ahora()
        estado = "OK"
        try:
            p = subprocess.Popen(self.argv(i, a, n, tid, prompt), cwd=work, env=self.env(i, a), stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=open(f_er, "w"), start_new_session=True)
            q = queue.Queue()
            def _lee():
                for l in p.stdout:
                    q.put(l)
                q.put(None)
            threading.Thread(target=_lee, daemon=True).start()
            fin, ult_mem = False, 0
            with open(f_ev, "w") as out, open(f_raw, "wb") as raw, open(f_nj, "w") as nj:
                while True:
                    try:
                        l = q.get(timeout=0.3)
                        if l is None:
                            fin = True
                        else:
                            raw.write(l); raw.flush()
                            tl = l.decode("utf-8", "replace").strip()
                            ev = None
                            if tl:
                                try:
                                    ev = json.loads(tl)
                                except Exception:
                                    ev = None
                            if isinstance(ev, dict):
                                out.write(json.dumps({"t": ahora(), "ev": ev, "sha": sha(l)}, ensure_ascii=False) + "\n"); out.flush()
                            elif tl:
                                nj.write(tl[:300] + "\n"); nj.flush()
                    except queue.Empty:
                        pass
                    if fin:
                        break
                    motivo = None
                    if os.path.exists(os.path.join(self.raiz, "STOP_AGENTES")):
                        motivo = "STOP"
                    elif ahora() - t0 > self.c["timeout_sesion_s"]:
                        motivo = "TIMEOUT"
                    elif ahora() - ult_mem > 3:
                        ult_mem = ahora()
                        m = self.mem_libre()
                        if m is None and not self._mem_avisado:
                            self._mem_avisado = True; self.log(aviso="memoria NO MEDIBLE en este equipo")
                        if m is not None and m < self.c.get("mem_min_pct", 20):
                            motivo = "MEMORIA"
                    if motivo:
                        estado = motivo
                        try:
                            os.killpg(p.pid, signal.SIGKILL)
                        except Exception:
                            pass
                        break
            try:
                p.wait(timeout=10)
            except Exception:
                pass
            evs, _ = LE.cargar(f_ev)
            r = LE.analizar(evs, {}, carpeta=work)
            self.copiar_sesiones_codex(i, a, n)
            if estado in ("OK", "TIMEOUT") and r["fuera_de_carpeta"]:
                estado = "ANULADA"      # regla v2: toda lectura fuera de la carpeta de la sesion la anula (A y B)
            elif estado == "OK":
                if r["error_cuota"]:
                    estado = "ERROR_CUOTA"
                elif p.returncode != 0 or r["error"] or r["tokens"]["turnos"] == 0:
                    estado = "ERROR"
        finally:
            self.borrar_cred(i, a)
        return estado, ahora() - t0, f_ev

    def copiar_sesiones_codex(self, i, a, n):
        """Copia lo que codex guardo en CODEX_HOME/sessions (sin auth.json) para conservarlo; de ahi sale rate_limits."""
        d = self.brazo_dir(i, a)
        src = os.path.join(d, "codex_home", "sessions")
        if os.path.isdir(src):
            dst = os.path.join(d, "sesiones_codex_s%d" % n)
            if os.path.exists(dst):
                self.a_papelera(dst, "copia previa de sesiones_codex")
            shutil.copytree(src, dst)

    # ---------- rate_limits (salen de CODEX_HOME/sessions/**/*.jsonl, NO de codex exec --json) ----------
    @staticmethod
    def _buscar_rl(o):
        if isinstance(o, dict):
            if isinstance(o.get("rate_limits"), dict):
                return o["rate_limits"]
            for v in o.values():
                r = Corredor._buscar_rl(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = Corredor._buscar_rl(v)
                if r:
                    return r
        return None

    def homes_rate(self):
        hs = [os.path.join(self.brazo_dir(i, a), "codex_home") for i in [self.c["id_ensayo"]] + list(self.c["ids"]) for a in "AB"]
        return [h for h in hs if os.path.isdir(os.path.join(h, "sessions"))]

    def origen_home(self):
        return os.path.abspath(self.c.get("codex_home_origen") or os.path.dirname(os.path.abspath(self.c["auth_origen"])))

    def leer_rate(self, homes):
        """Ultimo rate_limits con used_percent en el jsonl de sesion mas reciente. None si no hay (formato real NO VERIFICADO)."""
        fs = []
        for h in homes:
            for rt, _, ff in os.walk(os.path.join(h, "sessions")):
                fs += [os.path.join(rt, f) for f in ff if f.endswith(".jsonl")]
        fs.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        for f in fs[:30]:
            try:
                lineas = open(f, encoding="utf-8", errors="ignore").read().splitlines()
            except Exception:
                continue
            for ln in reversed(lineas):
                if "rate_limits" not in ln:
                    continue
                try:
                    rl = self._buscar_rl(json.loads(ln))
                except Exception:
                    continue
                if not rl:
                    continue
                pr, se = rl.get("primary") or {}, rl.get("secondary") or {}
                if "used_percent" in pr or "used_percent" in se:
                    return {"primary": pr.get("used_percent"), "secondary": se.get("used_percent"), "fuente": f,
                            "resets": [pr.get("resets_at"), se.get("resets_at")]}
        return None

    def pausa_cuota(self):
        r = self.leer_rate(self.homes_rate() + [self.origen_home()])
        if r is None:
            self.log(aviso="rate_limits no legible: sin pausa por cuota")
            return False
        self.log(rate=r["primary"], rate_secondary=r["secondary"])
        return r["primary"] is not None and r["primary"] > self.c.get("pausa_primary", 80)

    def iniciar_ensayo(self):
        """Antes del ensayo: lee rate_limits de la cuenta real (CODEX_HOME de origen). Si primary >50 o secondary >60 no se lanza."""
        f = os.path.join(self.raiz, "rate_base.json")
        if os.path.exists(f):
            return True, json.load(open(f))
        r = self.leer_rate([self.origen_home()])
        base = {"base": r, "ok": False}
        if r is None or r["primary"] is None or r["secondary"] is None:
            base["motivo"] = "sin rate_limits legible en %s/sessions" % self.origen_home()
        elif r["primary"] > self.c.get("ensayo_primary_max", 50) or r["secondary"] > self.c.get("ensayo_secondary_max", 60):
            base["motivo"] = "cuota ya usada: primary %s, secondary %s (limites ensayo %s/%s)" % (r["primary"], r["secondary"], self.c.get("ensayo_primary_max", 50), self.c.get("ensayo_secondary_max", 60))
        else:
            base["ok"] = True
        if base["ok"]:
            json.dump(base, open(f, "w"), indent=1)
        return base["ok"], base

    def cadena(self, i, a, en):
        k = "%s|%s" % (i, a)
        ch = self.estado["cadenas"].setdefault(k, {"intentos": 0, "s1": None, "s2": None, "thread_id": None, "completa": False})
        while not ch["completa"]:
            if ch["s1"] and ch["s1"]["estado"] == "OK" and ch["s2"] and ch["s2"]["estado"] == "OK":
                ch["completa"] = True; self.sellar_entregas(i, a); break
            if ch["s1"] and ch["s1"]["estado"] == "OK" and ch["s2"] is None:
                n = 2
            else:
                n = 1
                if ch["intentos"] >= 1 + self.c.get("max_reintentos", 1):
                    return "AGOTADA"     # v2: el tope se aplica solo al abrir un intento nuevo (v1 cortaba antes de la sesion 2 con max_reintentos=0)
                if ch["s1"] is not None:  # reintento: cadena nueva desde cero
                    self.archivar(i, a, "reintento tras %s" % ((ch["s2"] or ch["s1"] or {}).get("estado")))
                    ch.update({"s1": None, "s2": None, "thread_id": None}); self.preparar(i)
            if self.estado["sesiones"] >= self.c["max_sesiones_total"]:
                return "TOPE_SESIONES"
            if self.estado["seg_usados"] >= self.c["max_tiempo_total_s"]:
                return "TOPE_TIEMPO"
            if os.path.exists(os.path.join(self.raiz, "STOP_AGENTES")):
                return "STOP"
            m = self.mem_libre()
            if m is not None and m < self.c.get("mem_min_pct", 20):
                return "MEMORIA"
            if self.pausa_cuota():
                return "PAUSA_CUOTA"
            self.estado["sesiones"] += 1
            if n == 1:
                ch["intentos"] += 1
            est, dur, f_ev = self.sesion(i, a, n, ch["thread_id"], en["prompt_s%d" % n])
            evs, _ = LE.cargar(f_ev)
            r = LE.analizar(evs, {}, carpeta=os.path.join(self.brazo_dir(i, a), "work"))
            ch["s%d" % n] = {"estado": est, "dur_s": round(dur, 2), "tokens": r["tokens"], "eventos_sha": sha_arch(f_ev),
                             "raw_sha": sha_arch(f_ev[:-6] + ".raw")}
            if est == "ANULADA":
                ch["s%d" % n]["fuera_de_carpeta"] = r["fuera_de_carpeta"][:5]
            if n == 1:
                ch["thread_id"] = r["thread_id"]
                if est == "OK" and not ch["thread_id"]:
                    ch["s1"]["estado"] = est = "ERROR"; ch["s1"]["nota"] = "sin thread_id: no se puede reanudar"
            self.estado["seg_usados"] += dur
            self.log(sesion=k, n=n, estado=est, dur_s=round(dur, 2))
            self.guardar()
            if est in ("STOP", "MEMORIA", "ERROR_CUOTA"):
                ch["s%d" % n] = None   # interrumpida por el entorno: no gasta reintento
                if n == 1:
                    ch["intentos"] -= 1
                    self.archivar(i, a, "interrumpida por el entorno: %s" % est)
                    ch.update({"thread_id": None}); self.preparar(i)
                self.guardar()
                return est
            if est == "TIMEOUT":
                ch["intentos"] = ch["intentos"]  # un timeout se reintenta una vez igual que cualquier fallo
        self.guardar()
        return "OK"

    def orden_brazos(self, i):
        return ["A", "B"] if int(sha(str(self.c.get("semilla", 0)) + i)[:2], 16) % 2 == 0 else ["B", "A"]

    def correr(self, ids, max_encargos=None):  # max_encargos ya no se usa: la pausa es por rate_limits
        for i in ids:
            self.encargo(i)
        ok, res = self.verificar_equidad(ids)
        if not ok:
            self.log(parada="EQUIDAD"); print(json.dumps(res, indent=1)); return "EQUIDAD"
        hechos = 0
        try:
            for i in ids:
                en = self.encargo(i)
                if all(self.estado["cadenas"].get("%s|%s" % (i, a), {}).get("completa") for a in "AB"):
                    continue
                for a in self.orden_brazos(i):
                    r = self.cadena(i, a, en)
                    if r != "OK":
                        self.log(parada=r, encargo=i, brazo=a); return r
                hechos += 1
        finally:
            self.borrar_todas_cred()
            self.log(credenciales_sobrantes=self.sobrantes_cred())
        return "COMPLETO"

    # ---------- lectura de resultados ----------
    def leer(self, i):
        man = self.manifiesto(i)
        cl = self.claves(i)
        sal = {}
        for a in "AB":
            d = self.brazo_dir(i, a)
            work = os.path.join(d, "work")
            sal[a] = {"sesiones": {}}
            ag = []
            anul = []
            for n in (1, 2):
                f = os.path.join(d, "eventos_s%d.jsonl" % n)
                if os.path.exists(f):
                    evs, malos = LE.cargar(f)
                    ag += evs
                    r = LE.analizar(evs, man if a == "B" else {}, claves=cl if a == "B" else None, carpeta=work)
                    nj = os.path.join(d, "lineas_no_json_s%d.txt" % n)
                    sal[a]["sesiones"][n] = {"tokens": r["tokens"], "dur_s": round(r["t_fin"] - r["t_ini"], 2) if r["t_ini"] else None,
                                             "herramientas": r["herramientas"], "lineas_malas": malos,
                                             "lineas_no_json_saltadas": len(open(nj).read().splitlines()) if os.path.exists(nj) else 0}
                    if r["fuera_de_carpeta"]:
                        anul.append({"sesion": n, "fuera": r["fuera_de_carpeta"][:5]})
            sal[a]["intentos_archivados"] = len(os.listdir(os.path.join(d, "intentos"))) if os.path.isdir(os.path.join(d, "intentos")) else 0
            sal[a]["sesion_anulada"] = anul
            ch = self.estado["cadenas"].get("%s|%s" % (i, a))
            sal[a]["cadena_completa"] = bool(ch and ch["completa"])
            if os.path.exists(os.path.join(d, "entregas_sha.json")):
                sal[a]["entregas_sha"] = json.load(open(os.path.join(d, "entregas_sha.json")))
            if ag:
                r = LE.analizar(ag, man if a == "B" else {}, claves=cl if a == "B" else None, carpeta=work)
                if a == "B":
                    sal[a]["uso"] = LE.resumen_uso(r, man)
                    sal[a]["archivos"] = {k: v["estado"] for k, v in r["archivos"].items()}
                    sal[a]["uso_por_clave"] = LE.uso_por_clave(work, cl)
                    sal[a]["claves_vistas_en_salida"] = sorted(r["claves_vistas"])
                else:
                    sal[a]["contaminacion"] = LE.contaminacion(r, list(self.manifiesto(i) if os.path.isdir(self.brazo_dir(i, "B")) else []) + ["/B/", "brazo_B", "/run/%s/B" % i])
                sal[a]["fuera_de_carpeta"] = r["fuera_de_carpeta"]
                sal[a]["indicio_uso"] = LE.indicio_uso(os.path.join(work, "entregas"), self.c.get("anclas", []))
        sal["valido_para_veredicto"] = all(sal[a]["cadena_completa"] and not sal[a]["sesion_anulada"] for a in "AB")
        return sal

    # ---------- cuota (por rate_limits; ya no por tokens) ----------
    def cuota(self, id_ens, n_encargos):
        for a in "AB":
            ch = self.estado["cadenas"].get("%s|%s" % (id_ens, a))
            if not ch or not ch["completa"]:
                return self._cuota_fin({"decision": "NO SE CORRE", "motivo": "el ensayo no termino (%s)" % a})
        f = os.path.join(self.raiz, "rate_base.json")
        base = json.load(open(f))["base"] if os.path.exists(f) else None
        despues = self.leer_rate(self.homes_rate())
        r = {"base": base, "despues": despues, "n_encargos": n_encargos}
        if not base or not despues or None in (despues.get("primary"), despues.get("secondary")):
            r.update(decision="NO SE CORRE", motivo="rate_limits no legible antes o despues del ensayo")
            return self._cuota_fin(r)
        dp, ds = despues["primary"] - base["primary"], despues["secondary"] - base["secondary"]
        r.update(delta_ensayo={"primary": dp, "secondary": ds})
        if dp < 0 or ds < 0:
            r.update(decision="NO SE CORRE", motivo="la ventana se reinicio durante el ensayo: repetir el ensayo")
            return self._cuota_fin(r)
        n_ses = sum(1 for a in "AB" for n in (1, 2) if self.estado["cadenas"].get("%s|%s" % (id_ens, a), {}).get("s%d" % n)) or 4
        m = self.c.get("margen_proyeccion", 1.25)
        cost, minimo = {}, {}
        for k, d in (("primary", dp), ("secondary", ds)):
            if d == 0:   # el porcentaje no se movio: se supone al menos 1 punto por sesion (hacia arriba)
                cost[k] = float(n_ses); minimo[k] = True
            else:
                cost[k] = d * m; minimo[k] = False
        proy = {k: despues[k] + n_encargos * cost[k] for k in ("primary", "secondary")}
        pm = self.c.get("proyeccion_max", 85)
        r.update(sesiones_ensayo=n_ses, costo_por_encargo=cost, aplico_minimo_1_por_sesion=minimo, proyeccion=proy, proyeccion_max=pm)
        if proy["secondary"] > pm:
            r.update(decision="NO SE CORRE", motivo="proyeccion secondary %.1f > %s" % (proy["secondary"], pm))
        else:
            r.update(decision="CORRER", nota="corre si secondary proyectada <= %s; primary no bloquea: el corredor pausa (PAUSA_CUOTA) si primary > %s y se reanuda" % (pm, self.c.get("pausa_primary", 80)))
        return self._cuota_fin(r)

    def _cuota_fin(self, r):
        json.dump(r, open(os.path.join(self.raiz, "cuota_ensayo.json"), "w"), indent=1)
        return r


def sonda(cfg):
    """Revisa solo `codex --help` (sin modelo): que existan las banderas que se usan. NO llama a ningun modelo."""
    cod = cfg["codex_bin"] if isinstance(cfg["codex_bin"], list) else [cfg["codex_bin"]]
    out = {}
    for sub in (["exec", "--help"], ["exec", "resume", "--help"]):
        try:
            t = subprocess.run(cod + sub, capture_output=True, text=True, timeout=30)
            txt = t.stdout + t.stderr
            out[" ".join(sub)] = {"--json": "--json" in txt, "--skip-git-repo-check": "--skip-git-repo-check" in txt}
        except Exception as e:
            out[" ".join(sub)] = {"error": str(e)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sonda", "equidad", "ensayo", "correr", "leer"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--id")
    a = ap.parse_args()
    cfg = json.load(open(a.config))
    if a.cmd == "sonda":
        print(json.dumps(sonda(cfg), indent=1)); return
    C = Corredor(cfg)
    signal.signal(signal.SIGTERM, lambda *x: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        if a.cmd == "equidad":
            ok, res = C.verificar_equidad([cfg["id_ensayo"]] + cfg["ids"]); print(json.dumps(res, indent=1)); sys.exit(0 if ok else 1)
        if a.cmd == "ensayo":
            ok, base = C.iniciar_ensayo()
            if not ok:
                print("NO SE LANZA EL ENSAYO:", json.dumps(base, indent=1)); sys.exit(3)
            r = C.correr([cfg["id_ensayo"]])
            print("ensayo:", r)
            if r == "COMPLETO":
                print(json.dumps(C.cuota(cfg["id_ensayo"], len(cfg["ids"])), indent=1, ensure_ascii=False))
        if a.cmd == "correr":
            f = os.path.join(C.raiz, "cuota_ensayo.json")
            if not os.path.exists(f) or json.load(open(f)).get("decision") != "CORRER":
                print("NO SE CORRE: falta ensayo con decision CORRER (regla pre-registrada)"); sys.exit(3)
            if len(cfg["ids"]) != 6:
                print("RECHAZADO: se piden exactamente 6 encargos (1 de ensayo aparte)"); sys.exit(3)
            print(C.correr(cfg["ids"]))
        if a.cmd == "leer":
            print(json.dumps(C.leer(a.id), indent=1, ensure_ascii=False))
    finally:
        C.borrar_todas_cred()


if __name__ == "__main__":
    main()
