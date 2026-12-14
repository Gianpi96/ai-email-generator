#!/usr/bin/env python3
"""
run_gates.py — esegue DAVVERO i quality gate di 44_QUALITY_GATES.md [Vibe Coding Kit v3.1]

Legge `vibe.gates.json` (nella cartella del progetto), esegue i comandi configurati
SENZA shell (liste argv) e stampa per ogni gate DUE informazioni distinte:
  CONFIGURATO  (esiste un comando nel repository?)   e   STATO (esito reale).

STATI:  SUPERATO | FALLITO | SALTATO | NON VERIFICABILE | NON CONFIGURATO
  - SUPERATO          comando eseguito, exit code 0
  - FALLITO           exit code != 0, timeout, o errore di avvio dopo che il comando e' presente
  - SALTATO           gate dichiarato non applicabile con motivo scritto ("skip_reason")
  - NON VERIFICABILE  richiede persona/ambiente ("manual": true) oppure l'eseguibile non e' installato
  - NON CONFIGURATO   nessun comando, nessun motivo: il gate e' solo "descritto". NON e' superato.

EXIT CODE:  0 tutto ok | 1 blocco (un gate obbligatorio FALLITO o NON CONFIGURATO)
            2 incompleto (obbligatorio SALTATO senza "accepted_by", o NON VERIFICABILE) | 3 uso/config errati

COSA NON FA: non dimostra che i comandi configurati siano quelli giusti ne' che i test siano
sufficienti. Un `echo ok` configurato come lint risulterebbe SUPERATO: la qualita' della
configurazione e' tua (e della revisione umana).

PROFILI: FULL | LIGHT | PROTOTIPO (solo lint, unit, dipendenze e segreti: mai per la produzione, vedi 00 §2).
"""
import argparse, json, os, shutil, subprocess, sys, time

try:  # Windows: console in UTF-8
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

GATES = [  # (id, numero, nome)
    ("lint", 1, "Lint"), ("typecheck", 2, "Typecheck"), ("unit", 3, "Unit test"),
    ("integration", 4, "Integration test"), ("abuse", 5, "Test di abuso"), ("e2e", 6, "E2E"),
    ("security_scan", 7, "Security scan"), ("dependency_scan", 8, "Dependency scan"),
    ("secrets", 9, "Segreti"), ("accessibility", 10, "Accessibilita"), ("build", 11, "Build"),
    ("smoke", 12, "Smoke test"), ("staging", 13, "Deploy staging"), ("rollback", 14, "Rollback provato"),
    ("migrations", 15, "Migrazioni"), ("backup_restore", 16, "Backup/ripristino"),
    ("concurrency", 17, "Concorrenza"), ("load", 18, "Carico"), ("authorization", 19, "Autorizzazione"),
    ("dast", 20, "Scan dinamico (DAST)"),
]
IDS = [g[0] for g in GATES]
FEATURES = ("frontend", "db", "concurrency", "load", "multiuser")
PROFILES = ("FULL", "LIGHT", "PROTOTIPO")
DEFAULT_TIMEOUT = 900


def default_required(profile, features):
    f = set(features)
    if profile == "PROTOTIPO":  # esplorazione: il minimo che impedisce danni (segreti, dipendenze vulnerabili). Mai produzione.
        return {"lint", "unit", "dependency_scan", "secrets"}
    req = {"lint", "unit", "integration", "abuse", "security_scan", "dependency_scan", "secrets", "build", "smoke"}
    if "frontend" in f:
        req.add("accessibility")
    if profile == "FULL":
        req |= {"typecheck", "staging", "rollback", "dast"}
        if "frontend" in f:
            req.add("e2e")
    if "db" in f:
        req.add("migrations")
        if profile == "FULL":
            req.add("backup_restore")
    if "concurrency" in f:
        req.add("concurrency")
    if "load" in f:
        req.add("load")
    if "multiuser" in f:
        req.add("authorization")
    return req


def template(profile="FULL", features=()):
    req = default_required(profile, features)
    gates = {}
    for gid, _n, name in GATES:
        gates[gid] = {"required": gid in req, "argv": None,
                      "skip_reason": None, "accepted_by": None, "manual": False,
                      "note": "da configurare: un comando per gate (44 §3)"}
    return {"profile": profile, "features": sorted(features), "timeout": DEFAULT_TIMEOUT, "gates": gates}


def resolve_argv(argv):
    """python/python3 -> interprete corrente; altri -> percorso completo (PATHEXT su Windows)."""
    if not argv:
        return None
    exe = argv[0]
    if exe in ("python", "python3", "py"):
        return [sys.executable] + list(argv[1:])
    full = shutil.which(exe)
    if full is None:
        return None
    return [full] + list(argv[1:])


def run_one(gid, cfg, cwd, default_timeout):
    """-> dict(configurato, stato, comando, exit, nota, tail)"""
    argv = cfg.get("argv")
    out = {"id": gid, "required": bool(cfg.get("required")), "accepted_by": cfg.get("accepted_by"),
           "configurato": "NO", "stato": "NON CONFIGURATO", "comando": "-", "exit": "-", "nota": "", "tail": ""}
    if argv:
        if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
            out.update(stato="FALLITO", nota="argv deve essere una lista di stringhe")
            return out
        out["configurato"] = "SI"
        out["comando"] = " ".join(argv)
        real = resolve_argv(argv)
        if real is None:
            out.update(stato="NON VERIFICABILE", nota="eseguibile non trovato: '%s' non installato" % argv[0])
            return out
        t0 = time.time()
        try:
            p = subprocess.run(real, cwd=cwd, capture_output=True, timeout=cfg.get("timeout", default_timeout),
                               stdin=subprocess.DEVNULL)
            text = (p.stdout + b"\n" + p.stderr).decode("utf-8", "replace").strip().splitlines()
            out["tail"] = "\n".join(text[-12:])
            out["exit"] = p.returncode
            out["stato"] = "SUPERATO" if p.returncode == 0 else "FALLITO"
            out["nota"] = "%.1fs" % (time.time() - t0)
        except subprocess.TimeoutExpired:
            out.update(stato="FALLITO", exit="timeout", nota="superato il tempo massimo")
        except OSError as e:
            out.update(stato="FALLITO", exit="oserror", nota=str(e)[:120])
        return out
    if cfg.get("manual"):
        out.update(configurato="MANUALE", stato="NON VERIFICABILE", nota=cfg.get("note") or "richiede una persona/ambiente")
        return out
    if cfg.get("skip_reason"):
        out.update(configurato="NO (dichiarato)", stato="SALTATO", nota=str(cfg["skip_reason"]))
        return out
    out["nota"] = "descritto ma senza comando: NON conta come superato"
    return out


def verdict(results):
    block = [r for r in results if r["required"] and r["stato"] in ("FALLITO", "NON CONFIGURATO")]
    if block:
        return 1
    incompl = [r for r in results if r["required"] and (
        r["stato"] == "NON VERIFICABILE" or (r["stato"] == "SALTATO" and not r["accepted_by"]))]
    return 2 if incompl else 0


def load_config(path):
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    if not isinstance(cfg, dict) or not isinstance(cfg.get("gates"), dict):
        raise ValueError("config senza chiave 'gates'")
    for gid in cfg["gates"]:
        if gid not in IDS:
            raise ValueError("gate sconosciuto: %s (validi: %s)" % (gid, ", ".join(IDS)))
    return cfg


def render(results):
    head = ("GATE", "OBBL.", "CONFIGURATO", "STATO", "EXIT", "COMANDO / NOTE")
    rows = [head]
    for r in results:
        rows.append((r["id"], "si" if r["required"] else "no", r["configurato"], r["stato"], str(r["exit"]),
                     (r["comando"] if r["comando"] != "-" else "-") + ("  | " + r["nota"] if r["nota"] else "")))
    w = [max(len(row[i]) for row in rows) for i in range(5)]
    lines = []
    for row in rows:
        lines.append("  ".join(row[i].ljust(w[i]) for i in range(5)) + "  " + row[5])
    return "\n".join(lines)


def markdown_report(results, code):
    ln = ["| GATE | OBBLIGATORIO | CONFIGURATO | STATO | COMANDO ESEGUITO | EXIT | NOTE |", "|---|---|---|---|---|---|---|"]
    for r in results:
        ln.append("| %s | %s | %s | %s | %s | %s | %s |" % (r["id"], "si" if r["required"] else "no", r["configurato"],
                  r["stato"], r["comando"], r["exit"], r["nota"]))
    ran = ["%s exit %s" % (r["id"], r["exit"]) for r in results if r["configurato"] == "SI"]
    ln.append("")
    ln.append("Comandi eseguiti ed esiti (con exit code): " + ("; ".join(ran) if ran else "nessun comando eseguito"))
    ln.append("Esito complessivo: %s" % {0: "OK", 1: "BLOCCO", 2: "INCOMPLETO"}.get(code, "?"))
    return "\n".join(ln) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Esegue i quality gate configurati in vibe.gates.json")
    ap.add_argument("--config", default="vibe.gates.json")
    ap.add_argument("--cwd", default=None, help="cartella in cui eseguire i comandi (default: quella della config)")
    ap.add_argument("--only", action="append", help="esegui solo questo gate (ripetibile)")
    ap.add_argument("--report", help="scrive il report in Markdown (formato 44 §4)")
    ap.add_argument("--verbose", action="store_true", help="mostra le ultime righe di output dei gate FALLITI")
    ap.add_argument("--list", action="store_true", help="NON esegue nulla: mostra i comandi che verrebbero lanciati (da usare prima di eseguire i gate di un repository non tuo)")
    ap.add_argument("--save-baseline", metavar="FILE", help="dopo l'esecuzione salva lo stato di ogni gate (baseline prima di toccare il codice)")
    ap.add_argument("--baseline", metavar="FILE", help="confronta con una baseline: un gate FALLITO gia' in baseline e' 'preesistente'")
    ap.add_argument("--init", action="store_true", help="crea una config di partenza e termina")
    ap.add_argument("--profile", default="FULL", choices=list(PROFILES))
    ap.add_argument("--features", default="", help="virgole: " + ",".join(FEATURES))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    if a.init:
        feats = [x for x in a.features.split(",") if x]
        bad = [x for x in feats if x not in FEATURES]
        if bad:
            print("feature sconosciute: %s" % ", ".join(bad), file=sys.stderr)
            return 3
        if os.path.exists(a.config) and not a.force:
            print("%s esiste gia' (usa --force)" % a.config, file=sys.stderr)
            return 3
        with open(a.config, "w", encoding="utf-8", newline="\n") as f:
            json.dump(template(a.profile, feats), f, indent=2, ensure_ascii=False)
            f.write("\n")
        print("creato %s: compila gli argv dei gate (nessun gate e' configurato)" % a.config)
        return 0

    try:
        cfg = load_config(a.config)
    except (OSError, ValueError) as e:
        print("config non valida: %s" % e, file=sys.stderr)
        return 3
    cwd = a.cwd or os.path.dirname(os.path.abspath(a.config))
    selected = a.only or IDS
    unknown = [g for g in selected if g not in IDS]
    if unknown:
        print("gate sconosciuti: %s" % ", ".join(unknown), file=sys.stderr)
        return 3
    if a.list:
        print("COMANDI CONFIGURATI (non eseguiti), cartella di lavoro: %s" % cwd)
        for gid in IDS:
            if gid in selected:
                g = cfg["gates"].get(gid, {})
                print("  %-16s %s" % (gid, " ".join(g["argv"]) if g.get("argv") else "(nessun comando)"))
        return 0
    print("ATTENZIONE: i comandi di vibe.gates.json girano sul tuo computer con i tuoi permessi. "
          "Se il repository non e' tuo, leggili prima (`--list`).", file=sys.stderr)
    baseline = {}
    if a.baseline:
        try:
            with open(a.baseline, encoding="utf-8") as f:
                baseline = json.load(f).get("gates", {})
        except (OSError, ValueError) as e:
            print("baseline non leggibile: %s" % e, file=sys.stderr)
            return 3
    results = []
    for gid in IDS:
        if gid not in selected:
            continue
        gcfg = cfg["gates"].get(gid, {"required": False})
        results.append(run_one(gid, gcfg, cwd, cfg.get("timeout", DEFAULT_TIMEOUT)))
    code = verdict(results)
    pre, new_block = [], []
    if a.baseline:
        for r in results:
            if r["required"] and r["stato"] in ("FALLITO", "NON CONFIGURATO"):
                if baseline.get(r["id"]) == r["stato"]:
                    pre.append(r["id"])
                    r["nota"] = (r["nota"] + " " if r["nota"] else "") + "[PREESISTENTE: gia' cosi' in baseline]"
                else:
                    new_block.append(r["id"])
    print(render(results))
    if a.verbose:
        for r in results:
            if r["stato"] == "FALLITO" and r["tail"]:
                print("\n--- %s (ultime righe) ---\n%s" % (r["id"], r["tail"]))
    print("\nESITO: %s" % {0: "OK", 1: "BLOCCO", 2: "INCOMPLETO"}[code])
    if a.baseline and code == 1:
        if new_block:
            print("NUOVI rispetto alla baseline (da correggere nel task): %s" % ", ".join(new_block))
        if pre:
            print("PREESISTENTI (non causati da questo intervento, ma NON superati: da segnalare al proprietario): %s" % ", ".join(pre))
    if a.save_baseline:
        with open(a.save_baseline, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"gates": {r["id"]: r["stato"] for r in results}}, f, indent=2)
            f.write("\n")
        print("baseline salvata in %s" % a.save_baseline)
    if a.report:
        with open(a.report, "w", encoding="utf-8", newline="\n") as f:
            f.write(markdown_report(results, code))
    return code


if __name__ == "__main__":
    sys.exit(main())
