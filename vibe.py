#!/usr/bin/env python3
"""
vibe.py — CLI leggera del Vibe Coding Kit v3.1 (solo libreria standard, UTF-8, Windows-safe)

COMANDI
  modules                      elenca profili, moduli di rischio e file del kit
  new NOME [opzioni]           crea un progetto: CLAUDE.md/AGENTS.md, SPEC.md (o INTAKE.md) con blocco ROUTING,
                               TASKS.md, README, .gitignore, .env.example, vibe.gates.json, vibe.project.json, tools/,
                               docs/minacce.md (se FULL), docs/slo.md e docs/runbook.md (se resta in produzione)
  validate [CARTELLA]          controlla coerenza del routing e dei file generati (FORMA, non scelte giuste)
  audit [CARTELLA]             controlli statici EURISTICI (segreti, .gitignore, gate configurati, test presenti)
  report FILE                  verifica la completezza STRUTTURALE di un REPORT DI FINE TASK (tools/check_report.py)
  ready [CARTELLA]             VERDETTO DI CONSEGNA: esegue i gate, valida, fa l'audit e legge vibe.delivery.json
  gates [CARTELLA] [...]       esegue i quality gate configurati (tools/run_gates.py)
  eval  [...]                  valuta un agente AI su un dataset (tools/ai_eval.py)

COSA VERIFICA vs COSA RESTA A TE (dichiarato)
  - Verifica meccanica: file presenti, blocco ROUTING coerente, nessun segnaposto non compilato, segreti noti in chiaro,
    gate configurati ed eseguiti. NON verifica che il software sia giusto, sicuro o conforme a norme.
  - `audit` e' un'euristica: il verde non significa "sicuro". Il collaudo umano (40/41) resta obbligatorio.
  - Non e' mai stato eseguito su Windows reale ne' con un agente AI reale dal kit (vedi README, Limiti).
"""
import argparse, json, os, re, shutil, sys

try:
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

KIT = os.path.dirname(os.path.abspath(__file__))
VERSION = "3.1"

# tipo di prodotto -> (profili, file di profilo, moduli di rischio di default)
TYPES = {
    "website":   ("WEBSITE",         ["31_MOD_WEBSITE.md"],                                  ["FRONTEND", "INFRASTRUTTURA"]),
    "landing":   ("LANDING",         ["31_MOD_WEBSITE.md"],                                  ["FRONTEND", "INFRASTRUTTURA"]),
    "saas":      ("SAAS",            ["32_MOD_SAAS.md", "45_CHECKLIST_SICUREZZA_APPLICATIVA.md"], ["DATI PERSONALI", "INFRASTRUTTURA"]),
    "ecommerce": ("ECOMMERCE",       ["33_MOD_ECOMMERCE.md", "31_MOD_WEBSITE.md", "45_CHECKLIST_SICUREZZA_APPLICATIVA.md"], ["FRONTEND", "DATI PERSONALI", "INFRASTRUTTURA"]),
    "api":       ("API-AUTOMATION",  ["36_MOD_API_AUTOMATION.md", "45_CHECKLIST_SICUREZZA_APPLICATIVA.md"], ["INFRASTRUTTURA"]),
    "dashboard": ("DASHBOARD",       ["37_MOD_DASHBOARD.md", "45_CHECKLIST_SICUREZZA_APPLICATIVA.md"],      ["FRONTEND", "INFRASTRUTTURA"]),
    "agent":     ("AI-AGENT",        [],                                                     ["AGENTE AI", "INTEGRAZIONI", "INFRASTRUTTURA"]),
    "script":    ("SCRIPT",          [],                                                     []),
}
RISK_HEADINGS = {  # modulo di rischio -> inizio titolo in 30_MODULI_CONDIZIONALI.md
    "DATI PERSONALI": "## [MODULO: DATI PERSONALI]",
    "PAGAMENTI": "## [MODULO: PAGAMENTI / SaaS]",
    "AGENTE AI": "## [MODULO: AGENTE AI]",
    "FRONTEND": "## [MODULO: FRONTEND]",
    "INFRASTRUTTURA": "## [MODULO: INFRASTRUTTURA",
    "INTEGRAZIONI": "## [MODULO: INTEGRAZIONI ESTERNE",
}
PAYMENT_FILE = "34_MOD_PAYMENT_ADVANCED.md"
AGENT_FILE = "35_MOD_AI_AGENT_ADVANCED.md"
GATE_FILE = "44_QUALITY_GATES.md"
LEGAL_FILE = "46_LEGALE_WEB_E_PRIVACY.md"     # privacy, cookie, consensi, recesso, accessibilita', licenze
DESIGN_FILE = "47_DESIGN_ANTI_SLOP.md"        # design e pattern vietati
BACKEND_FILE = "48_SKILLS_BACKEND.md"         # competenze backend (scelte in SPEC §1)
PERF_FILE = "49_PERFORMANCE.md"               # prestazioni: solo con --performance o soglie in SPEC §11
THREAT_FILE = "60_MODELLO_MINACCE.md"         # modello delle minacce: automatico in FULL, o --threat-model
OPS_FILE = "61_PRODUZIONE_E_INCIDENTI.md"     # SLO, avvisi, runbook, incidenti, manutenzione: automatico con INFRASTRUTTURA, o --ops
LEGAL_TYPES = ("website", "landing", "ecommerce", "saas")
DESIGN_TYPES = ("website", "landing", "ecommerce", "saas", "dashboard")
BACKEND_TYPES = ("saas", "api", "ecommerce", "agent", "dashboard")
ALL_PROFILE_FILES = ["31_MOD_WEBSITE.md", "32_MOD_SAAS.md", "33_MOD_ECOMMERCE.md", PAYMENT_FILE, AGENT_FILE,
                     "36_MOD_API_AUTOMATION.md", "37_MOD_DASHBOARD.md", "45_CHECKLIST_SICUREZZA_APPLICATIVA.md",
                     LEGAL_FILE, DESIGN_FILE, BACKEND_FILE, PERF_FILE, THREAT_FILE, OPS_FILE]
TOOLS_TO_COPY = ["check_report.py", "run_gates.py", "ai_eval.py"]
SECRET_PATTERNS = [
    ("chiave privata", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Stripe live key", re.compile(r"\b(?:sk|rk)_live_[0-9A-Za-z]{16,}")),
    ("token GitHub", re.compile(r"\bgh[pousr]_[0-9A-Za-z]{30,}")),
    ("Slack token", re.compile(r"\bxox[abprs]-[0-9A-Za-z-]{10,}")),
    ("chiave Anthropic/OpenAI", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{32,}")),
    ("password in chiaro", re.compile(r"(?i)\b(?:password|passwd|secret|api_?key)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]")),
]
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", ".tox"}
TEXT_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".md", ".txt", ".env", ".yml", ".yaml", ".toml", ".ini",
            ".cfg", ".html", ".css", ".sh", ".ps1", ".sql", ".php", ".rb", ".go", ".java", ".cs", ".example"}


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def write(path, text, force=False):
    if os.path.exists(path) and not force:
        raise FileExistsError(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_if_new(path, text):
    """Scrive solo se il file non esiste: README, .gitignore e .env.example di un repo esistente non vanno mai sovrascritti."""
    if os.path.exists(path):
        print("NOTA: %s esiste gia' e NON e' stato toccato (confronta a mano con quello che il kit suggerisce)." % os.path.basename(path))
        return
    write(path, text)


def section(text, start_prefix):
    """Estrae da text la sezione '## ...' che inizia con start_prefix fino al prossimo '## ' di pari livello."""
    lines = text.splitlines()
    out, on = [], False
    for ln in lines:
        if ln.startswith("## "):
            if on:
                break
            on = ln.startswith(start_prefix)
        if on:
            out.append(ln)
    return "\n".join(out).strip()


# ---------------------------------------------------------------- routing
def build_routing(ns):
    prof, files, risks = TYPES[ns.type]
    profiles = [prof]
    risks = list(risks)
    files = list(files)
    if ns.payments:
        profiles.append("PAYMENT")
        files.append(PAYMENT_FILE)
        risks.append("PAGAMENTI")
    if ns.personal_data and "DATI PERSONALI" not in risks:
        risks.append("DATI PERSONALI")
    if getattr(ns, "frontend", False) and "FRONTEND" not in risks:
        risks.append("FRONTEND")
    if getattr(ns, "integrations", False) and "INTEGRAZIONI" not in risks:
        risks.append("INTEGRAZIONI")
    level = "non applicabile"
    if ns.ai_agent != "no":
        level = ns.ai_agent.upper()
        if "AI-AGENT" not in profiles:
            profiles.append("AI-AGENT")
        if "AGENTE AI" not in risks:
            risks.append("AGENTE AI")
        if level in ("L2", "L3"):
            files.append(AGENT_FILE)
    if ns.type == "agent" and ns.ai_agent == "no":
        raise SystemExit("tipo 'agent' richiede --ai-agent L1|L2|L3")
    # moduli trasversali: attivati dal tipo, dai flag di rischio o forzati con --legal/--design/--backend
    if getattr(ns, "legal", False) or ns.personal_data or ns.payments or ns.type in LEGAL_TYPES:
        files.append(LEGAL_FILE)
    if getattr(ns, "design", False) or ns.type in DESIGN_TYPES:
        files.append(DESIGN_FILE)
    if getattr(ns, "backend", False) or ns.type in BACKEND_TYPES:
        files.append(BACKEND_FILE)
    if getattr(ns, "performance", False):
        files.append(PERF_FILE)
    # sicurezza e operativita': il modello delle minacce serve a ogni FULL, il modulo di produzione a cio' che resta acceso.
    # Un PROTOTIPO non va in produzione: li riceve solo se forzati.
    proto = ns.profile == "PROTOTIPO"
    if getattr(ns, "threat_model", False) or (ns.profile == "FULL"):
        files.append(THREAT_FILE)
    if getattr(ns, "ops", False) or ("INFRASTRUTTURA" in risks and not proto):
        files.append(OPS_FILE)
    files.append(GATE_FILE)
    seen = []
    for f in files:
        if f not in seen:
            seen.append(f)
    return {"flow": ns.flow, "profiles": profiles, "risks": risks, "agent_level": level,
            "files": seen, "profile": ns.profile, "type": ns.type}


def routing_block(r, who, date, excluded):
    core = "00_REGOLE_CORE.md" if r["flow"] == "creare" else "01_REGOLE_MODIFICA.md"
    listing = ", ".join([core, "30_MODULI_CONDIZIONALI.md (solo sezioni: " + ", ".join(r["risks"]) + ")" if r["risks"] else "(nessun modulo di rischio)"] + r["files"])
    return ("ROUTING (confermato da: %s, il %s)\n"
            "Profili:        [%s]\n"
            "Moduli rischio: [%s]\n"
            "Livello agente: [%s]\n"
            "File da caricare nel CLAUDE.md: [%s]\n"
            "Profilo:        %s — motivo: %s\n"
            "Escluso volutamente: [%s]\n") % (
        who, date, " / ".join(r["profiles"]), " / ".join(r["risks"]) or "nessuno", r["agent_level"], listing,
        r["profile"], "da confermare (criteri 00 §2)", excluded)


READ_WHEN = {  # file di profilo -> quando va letto per intero (modalita' compatta)
    "31_MOD_WEBSITE.md": "pagine pubbliche, form, SEO, contenuti, accessibilita'",
    "32_MOD_SAAS.md": "tenant, isolamento dei dati, piani, quote, ciclo di vita del tenant, pannello amministrativo",
    "33_MOD_ECOMMERCE.md": "catalogo, carrello, giacenza, ordini, resi, sconti",
    "34_MOD_PAYMENT_ADVANCED.md": "checkout, abbonamenti, webhook di pagamento, rimborsi, riconciliazione, accessi legati ai pagamenti",
    "35_MOD_AI_AGENT_ADVANCED.md": "agente AI, strumenti, prompt, dati esterni, azioni automatiche",
    "36_MOD_API_AUTOMATION.md": "API esposte, webhook in uscita, job, code, automazioni",
    LEGAL_FILE: "cookie, banner, privacy e termini, consensi, minori, recesso, SDK di terzi, cancellazione dati, accessibilita', licenze, dati aziendali",
    DESIGN_FILE: "ogni schermata o pagina visibile: prima di progettare e prima di consegnare",
    BACKEND_FILE: "le competenze elencate in SPEC §1 e relative al task",
    PERF_FILE: "pagine, immagini, script, API, query, job e soglie di velocita' di SPEC §11",
    THREAT_FILE: "ogni nuova funzione, endpoint, integrazione o cambio di permessi: aggiorna docs/minacce.md",
    OPS_FILE: "deploy, monitoring, avvisi, backup, runbook, incidenti, aggiornamenti delle dipendenze",
    "37_MOD_DASHBOARD.md": "KPI, grafici, report, esportazioni",
    "45_CHECKLIST_SICUREZZA_APPLICATIVA.md": "login, sessioni, permessi, upload, input utente, API, dipendenze, cifratura, segreti",
    "44_QUALITY_GATES.md": "la chiusura di OGNI task (report e gate) e la consegna",
}


def compose_claude_md(r, name, compact=True):
    core = "00_REGOLE_CORE.md" if r["flow"] == "creare" else "01_REGOLE_MODIFICA.md"
    marks = ["<!-- vibe:file %s -->" % core] + ["<!-- vibe:file %s -->" % f for f in r["files"]]
    parts = ["# CLAUDE.md — %s\n\n> Generato da vibe.py (kit v%s, modalita' %s). Rigenera con `python vibe.py new` solo in una cartella vuota; "
             "modifiche manuali al routing vanno ripetute in SPEC.md/INTAKE.md e in vibe.project.json.\n\n%s\n" % (
                 name, VERSION, "compatta" if compact else "completa", "\n".join(marks)),
             read(os.path.join(KIT, core))]
    if r["risks"]:
        base = read(os.path.join(KIT, "30_MODULI_CONDIZIONALI.md"))
        for k in r["risks"]:
            sec = section(base, RISK_HEADINGS[k])
            if sec:
                parts.append(sec)
    if not compact:
        for f in r["files"]:
            parts.append(read(os.path.join(KIT, f)))
    elif r["files"]:
        rows = "\n".join("- `kit/%s`: leggilo per intero PRIMA di ogni task che riguarda %s." % (f, READ_WHEN.get(f, "la sua area"))
                         for f in r["files"])
        parts.append("## MODULI ATTIVI DEL PROGETTO: DA LEGGERE PRIMA DEL TASK\n\n"
                     "Questi file contengono regole obbligatorie e stanno nella cartella `kit/` di questo progetto. "
                     "Non sono nel contesto permanente per tenerlo corto: leggerli e' parte del task, non un'opzione.\n\n"
                     + rows + "\n\n"
                     "Regole di lettura:\n"
                     "1. Prima di iniziare un task, individua quali dei file sopra riguardano quel task e leggili per intero (non a memoria, non per riassunto).\n"
                     "2. Nel report di fine task, in una riga, scrivi QUALI file di `kit/` hai letto. Se un file pertinente non e' stato letto, il task non e' chiuso.\n"
                     "3. Se un task tocca un'area coperta da un file che non hai letto, fermati e leggilo prima di scrivere codice.\n")
    return "\n\n---\n\n".join(parts) + "\n"


def spec_sections(r):
    tpl = read(os.path.join(KIT, "10_SPEC_TEMPLATE.md" if r["flow"] == "creare" else "11_INTAKE_MODIFICA_TEMPLATE.md"))
    return tpl


BASE_TASKS = ["setup (repository, README, comandi dei gate in vibe.gates.json — 44 §3)", "modello dati + migrazioni",
              "autenticazione", "permessi", "funzionalità core (una alla volta)", "funzionalità secondarie",
              "rifiniture UI", "documentazione di consegna"]
COND_TASKS = {
    "WEBSITE": ["design tokens e componenti", "SEO e form"], "LANDING": ["design tokens e componenti", "SEO e form"],
    "SAAS": ["tenant e isolamento (subito dopo auth e permessi)", "piani e quote"],
    "ECOMMERCE": ["catalogo e giacenza", "carrello e ordine (macchina a stati)", "resi e rimborsi"],
    "PAYMENT": ["checkout e webhook", "abbonamenti (se previsti)", "riconciliazione"],
    "API-AUTOMATION": ["contratto API", "idempotenza e job", "webhook in uscita"],
    "DASHBOARD": ["definizione KPI e golden dataset", "esportazioni"],
    "AI-AGENT": ["strumenti e permessi", "approvazione umana", "dataset di valutazione (tools/ai_eval.py)", "registro azioni e kill switch (L3)"],
}


def tasks_md(r):
    ts = list(BASE_TASKS)
    extra = []
    for p in r["profiles"]:
        extra += COND_TASKS.get(p, [])
    ts[4:4] = extra
    if THREAT_FILE in r["files"]:
        ts.insert(1, "modello delle minacce in docs/minacce.md (60): ogni minaccia diventa un test o un rischio accettato")
    if OPS_FILE in r["files"]:
        ts.insert(len(ts) - 1, "operativita' in produzione (61): SLO, avvisi provati, runbook, aggiornamenti automatici, scan dinamico")
    if r.get("profile") == "PROTOTIPO":
        body0 = "> PROTOTIPO: serve a esplorare un'idea. Niente dati reali, niente produzione. Per andare in produzione si riparte con profilo LIGHT o FULL (00 §2).\n"
    else:
        body0 = ""
    body = ["# TASKS.md — piano dei task (bozza generata: rivedila con `20_TASKS_TEMPLATE.md`)\n" + body0]
    for i, t in enumerate(ts, 1):
        body.append("### TASK %d — %s\nDipende da: %s\nObiettivo: [da scrivere]\nDefinition of Done: [comandi concreti ed esito atteso]\n"
                    % (i, t, "TASK %d" % (i - 1) if i > 1 else "—"))
    return "\n".join(body)


THREAT_DOC = """# Modello delle minacce — %s

> Metodo e formato: `kit/60_MODELLO_MINACCE.md`. Alla consegna ogni riga e' ATTIVA con test verde oppure ACCETTATA per iscritto.

## Sistema
- Asset: [DA COMPILARE]
- Attori: [DA COMPILARE]
- Confini di fiducia: [DA COMPILARE]

## Registro

| ID | Minaccia | Asset | Confine | Probabilita' | Impatto | Contromisura | Test o motivo | Stato |
|----|----------|-------|---------|--------------|---------|--------------|---------------|-------|
| M1 | [DA COMPILARE] | | | | | | | DA FARE |
"""
SLO_DOC = """# Obiettivi di servizio — %s

> Metodo: `kit/61_PRODUZIONE_E_INCIDENTI.md` §1-2. Ogni obiettivo ha un avviso collegato.

| Indicatore | Come si misura | Obiettivo | Avviso collegato |
|---|---|---|---|
| Disponibilita' | [DA COMPILARE] | [DA COMPILARE] | [DA COMPILARE] |
| Latenza p95 | [DA COMPILARE] | [DA COMPILARE] | [DA COMPILARE] |
| Errori 5xx | [DA COMPILARE] | [DA COMPILARE] | [DA COMPILARE] |
| RTO (misurato il gg/mm/aaaa) | restore di prova | [DA COMPILARE] | - |
| RPO | intervallo tra backup | [DA COMPILARE] | backup non riuscito |

Fine supporto di linguaggio e framework: [DA COMPILARE]
"""
RUNBOOK_DOC = """# Runbook — %s

> Formato e scenari minimi: `kit/61_PRODUZIONE_E_INCIDENTI.md` §3. Ogni procedura indica la data in cui e' stata provata, oppure NON PROVATA.

Contatti: [DA COMPILARE]
Accessi (link, mai password): [DA COMPILARE]

## Comandi base
- Versione in produzione: [DA COMPILARE]
- Log recenti: [DA COMPILARE]
- Rollback: [DA COMPILARE] — NON PROVATA
- Restore del backup: [DA COMPILARE] — NON PROVATA

## Scenari
### Il sito non risponde
### Errori 5xx in aumento
### Un servizio esterno e' giu'
### Segreto esposto
1. Revoca subito la chiave. 2. Generane una nuova. 3. Rideploy. 4. Controlla l'uso della chiave nei log del fornitore.
### Sospetto accesso non autorizzato ai dati
"""


FEATURE_MAP = {"website": ["frontend"], "landing": ["frontend"], "saas": ["db", "multiuser"], "ecommerce": ["frontend", "db", "concurrency", "multiuser"],
               "api": ["db", "multiuser"], "dashboard": ["frontend", "db"], "agent": [], "script": []}


def cmd_new(ns):
    target = os.path.abspath(ns.dir or ns.name)
    if os.path.exists(target) and os.listdir(target) and not ns.force:
        print("la cartella %s non e' vuota (usa --force per sovrascrivere i file generati)" % target, file=sys.stderr)
        return 2
    if not os.path.isfile(os.path.join(KIT, "00_REGOLE_CORE.md")):
        print("`new` va eseguito dalla cartella del kit (qui mancano i file delle regole)", file=sys.stderr)
        return 2
    r = build_routing(ns)
    who = ns.confirmed_by or "DA CONFERMARE"
    from datetime import date
    excl = ns.excluded or "[da scrivere: cosa NON attivi e perche']"
    rb = routing_block(r, who, date.today().isoformat(), excl)
    r["routing_text"] = rb
    feats = list(FEATURE_MAP[ns.type])
    if ns.payments and "db" not in feats:
        feats.append("db")
    if ns.payments and "concurrency" not in feats:
        feats.append("concurrency")
    os.makedirs(target, exist_ok=True)
    compact = not getattr(ns, "inline", False)
    claude = compose_claude_md(r, ns.name, compact)
    doc = "SPEC.md" if r["flow"] == "creare" else "INTAKE.md"
    tpl = spec_sections(r)
    marker = "- **ROUTING"
    head = "# %s — %s del progetto %s\n\n> Bozza generata da vibe.py. Compila ogni sezione con il cliente; i blocchi [tra parentesi quadre] sono segnaposto.\n\n```\n%s```\n\n---\n\n" % (
        doc.split(".")[0], "specifica" if doc == "SPEC.md" else "intake", ns.name, rb)
    write(os.path.join(target, doc), head + tpl, True)
    write(os.path.join(target, "CLAUDE.md"), claude, True)
    write(os.path.join(target, "AGENTS.md"), claude, True)
    if r["flow"] == "creare":
        write(os.path.join(target, "TASKS.md"), tasks_md(r), True)
    write_if_new(os.path.join(target, "README.md"), "# %s\n\nProgetto creato con Vibe Coding Kit v%s.\n\n## Comandi\n\n```\npython tools/run_gates.py --report gates-report.md\npython vibe.py validate .\n```\n\n(sostituisci con i comandi reali del tuo stack)\n" % (ns.name, VERSION))
    write_if_new(os.path.join(target, ".gitignore"), ".env\n.env.*\n!.env.example\nnode_modules/\n__pycache__/\n.venv/\n*.pyc\ndist/\nbuild/\n*.log\n.DS_Store\n")
    write_if_new(os.path.join(target, ".env.example"), "# Copia in .env (NON committare .env). Solo NOMI delle variabili, mai valori reali.\n")
    if THREAT_FILE in r["files"]:
        write_if_new(os.path.join(target, "docs", "minacce.md"), THREAT_DOC % ns.name)
    if OPS_FILE in r["files"]:
        write_if_new(os.path.join(target, "docs", "slo.md"), SLO_DOC % ns.name)
        write_if_new(os.path.join(target, "docs", "runbook.md"), RUNBOOK_DOC % ns.name)
    sys.path.insert(0, os.path.join(KIT, "tools"))
    import run_gates
    write(os.path.join(target, "vibe.gates.json"), json.dumps(run_gates.template(ns.profile, feats), indent=2, ensure_ascii=False) + "\n", True)
    meta = {"kit_version": VERSION, "name": ns.name, **{k: r[k] for k in ("flow", "type", "profiles", "risks", "agent_level", "files", "profile")}, "claude_mode": "compact" if compact else "inline"}
    write(os.path.join(target, "vibe.project.json"), json.dumps(meta, indent=2, ensure_ascii=False) + "\n", True)
    write(os.path.join(target, "vibe.delivery.json"), json.dumps(DELIVERY_TEMPLATE, indent=2, ensure_ascii=False) + "\n", True)
    os.makedirs(os.path.join(target, "tools"), exist_ok=True)
    for t in TOOLS_TO_COPY:
        shutil.copyfile(os.path.join(KIT, "tools", t), os.path.join(target, "tools", t))
    shutil.copyfile(os.path.join(KIT, "vibe.py"), os.path.join(target, "vibe.py"))
    if compact and r["files"]:
        os.makedirs(os.path.join(target, "kit"), exist_ok=True)
        for f in r["files"]:
            shutil.copyfile(os.path.join(KIT, f), os.path.join(target, "kit", f))
    print("Progetto creato in %s" % target)
    print("Routing: profili %s | rischi %s | agente %s | %s" % (" + ".join(r["profiles"]), ", ".join(r["risks"]) or "-", r["agent_level"], r["profile"]))
    print("DA FARE TU: confermare il routing in %s (campo 'confermato da'), compilare la specifica, configurare i comandi in vibe.gates.json." % doc)
    print("NOTA: nessun gate e' configurato: `python vibe.py gates` riportera' NON CONFIGURATO finche' non li scrivi.")
    return 0


# ---------------------------------------------------------------- validate
def cmd_validate(ns):
    d = os.path.abspath(ns.dir)
    findings = []  # (livello, testo)
    meta_p = os.path.join(d, "vibe.project.json")
    if not os.path.isfile(meta_p):
        print("ERRORE: vibe.project.json mancante in %s (non e' un progetto creato da vibe.py?)" % d)
        return 1
    try:
        meta = json.loads(read(meta_p))
    except ValueError as e:
        print("ERRORE: vibe.project.json non valido: %s" % e)
        return 1
    doc = "SPEC.md" if meta.get("flow") == "creare" else "INTAKE.md"
    for f in (doc, "CLAUDE.md", "vibe.gates.json", ".gitignore"):
        if not os.path.isfile(os.path.join(d, f)):
            findings.append(("ERRORE", "file mancante: %s" % f))
    kitfiles = [x for x in meta.get("files", []) if x not in ALL_PROFILE_FILES + [GATE_FILE]]
    for x in kitfiles:
        findings.append(("ERRORE", "il routing cita un file inesistente nel kit: %s" % x))
    # coerenza regole
    profiles, risks, level, files = meta.get("profiles", []), meta.get("risks", []), meta.get("agent_level"), meta.get("files", [])
    if "PAYMENT" in profiles and PAYMENT_FILE not in files:
        findings.append(("ERRORE", "profilo PAYMENT senza %s" % PAYMENT_FILE))
    if level in ("L2", "L3") and AGENT_FILE not in files:
        findings.append(("ERRORE", "agente %s senza %s" % (level, AGENT_FILE)))
    if GATE_FILE not in files:
        findings.append(("ERRORE", "manca %s" % GATE_FILE))
    if "PAYMENT" in profiles and "PAGAMENTI" not in risks:
        findings.append(("ERRORE", "PAYMENT senza modulo rischio PAGAMENTI"))
    claude_p = os.path.join(d, "CLAUDE.md")
    if os.path.isfile(claude_p):
        c = read(claude_p)
        for x in files:
            if "<!-- vibe:file %s -->" % x not in c:
                findings.append(("ERRORE", "CLAUDE.md non contiene %s (rigenera o incolla il file)" % x))
        if meta.get("claude_mode") == "compact":
            for x in files:
                if not os.path.isfile(os.path.join(d, "kit", x)):
                    findings.append(("ERRORE", "modalita' compatta: manca kit/%s (CLAUDE.md lo richiama)" % x))
        if len(c) > 200000:
            findings.append(("AVVISO", "CLAUDE.md molto lungo (%d caratteri): le regole lunghe vengono seguite peggio" % len(c)))
    sp = os.path.join(d, doc)
    if os.path.isfile(sp):
        s = read(sp)
        m = re.search(r"ROUTING \(confermato da: ([^,]*), il ([^)]*)\)", s)
        if not m:
            findings.append(("ERRORE", "blocco ROUTING non trovato in %s" % doc))
        elif "DA CONFERMARE" in m.group(1) or not m.group(1).strip():
            findings.append(("DA FARE", "il routing non e' ancora confermato da una persona (%s)" % doc))
        if "da confermare (criteri 00" in s:
            findings.append(("DA FARE", "motivo del profilo FULL/LIGHT da scrivere"))
        if "[da scrivere: cosa NON attivi" in s:
            findings.append(("DA FARE", "'Escluso volutamente' da compilare"))
        left = len(re.findall(r"^\s*-\s+\*\*[^*]+:\*\*\s*(?:\[[^\]]*\])?\s*$", s, re.M))
        if left:
            findings.append(("DA FARE", "%d campi della specifica ancora vuoti o con segnaposto (stima)" % left))
    for kf, docs in ((THREAT_FILE, ["docs/minacce.md"]), (OPS_FILE, ["docs/slo.md", "docs/runbook.md"])):
        if kf in files:
            for doc_rel in docs:
                p = os.path.join(d, *doc_rel.split("/"))
                if not os.path.isfile(p):
                    findings.append(("DA FARE", "%s attivo ma manca %s" % (kf, doc_rel)))
                elif "[DA COMPILARE]" in read(p):
                    findings.append(("DA FARE", "%s contiene ancora segnaposto [DA COMPILARE]" % doc_rel))
    if meta.get("profile") == "PROTOTIPO":
        findings.append(("INFO", "profilo PROTOTIPO: non destinato alla produzione (00 §2)"))
    try:
        g = json.loads(read(os.path.join(d, "vibe.gates.json")))
        sys.path.insert(0, os.path.join(KIT, "tools"))
        import run_gates
        run_gates.load_config(os.path.join(d, "vibe.gates.json"))
        nconf = sum(1 for v in g["gates"].values() if v.get("argv"))
        req_unconf = [k for k, v in g["gates"].items() if v.get("required") and not v.get("argv") and not v.get("skip_reason") and not v.get("manual")]
        if req_unconf:
            findings.append(("DA FARE", "gate obbligatori senza comando: %s" % ", ".join(req_unconf)))
        findings.append(("INFO", "gate con comando configurato: %d" % nconf))
    except (OSError, ValueError, KeyError) as e:
        findings.append(("ERRORE", "vibe.gates.json non valido: %s" % e))
    for lv, t in findings:
        print("%-7s %s" % (lv, t))
    err = sum(1 for lv, _ in findings if lv == "ERRORE")
    todo = sum(1 for lv, _ in findings if lv == "DA FARE")
    print("\nRISULTATO: %s (%d errori, %d da fare). validate controlla la FORMA, non la correttezza delle scelte." % (
        "COERENTE" if not err else "INCOERENTE", err, todo))
    return 1 if err else 0


# ---------------------------------------------------------------- audit
KIT_OWN = {"kit", "tools"}  # cartelle copiate dal kit in ogni progetto: non sono codice del progetto


def iter_files(d):
    top = os.path.abspath(d)
    for root, dirs, fs in os.walk(d):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not (os.path.abspath(root) == top and x in KIT_OWN)]
        for f in fs:
            if os.path.abspath(root) == top and f == "vibe.py":
                continue  # il CLI copiato dal kit non e' codice del progetto
            p = os.path.join(root, f)
            ext = os.path.splitext(f)[1].lower()
            if ext in TEXT_EXT or f.startswith(".env") or f in ("Dockerfile", "Makefile"):
                try:
                    if os.path.getsize(p) <= 1_000_000:
                        yield p
                except OSError:
                    pass


def cmd_audit(ns):
    d = os.path.abspath(ns.dir)
    res = []  # (stato, controllo, dettaglio)
    gi = os.path.join(d, ".gitignore")
    if os.path.isfile(gi) and re.search(r"(?m)^\.env\b", read(gi)):
        res.append(("OK", ".gitignore esclude .env", ""))
    else:
        res.append(("PROBLEMA", ".gitignore esclude .env", ".gitignore assente o senza '.env'"))
    leaks = []
    for p in iter_files(d):
        rel = os.path.relpath(p, d)
        base = os.path.basename(p)
        if base.startswith(".env") and base not in (".env.example", ".env.sample", ".env.template"):
            res.append(("PROBLEMA", "file .env presente: %s" % rel, "verifica che NON sia nel repository"))
        if rel.replace("\\", "/").startswith("tools/") or base in ("vibe.py",):
            continue  # il kit contiene pattern di esempio
        txt = read(p)
        for label, rx in SECRET_PATTERNS:
            m = rx.search(txt)
            if m:
                line = txt.count("\n", 0, m.start()) + 1
                leaks.append("%s:%d (%s)" % (rel, line, label))
    if leaks:
        for l in leaks[:20]:
            res.append(("PROBLEMA", "possibile segreto", l))
    else:
        res.append(("OK", "nessun segreto noto trovato (euristica su pattern comuni)", ""))
    gp = os.path.join(d, "vibe.gates.json")
    if os.path.isfile(gp):
        try:
            g = json.loads(read(gp))["gates"]
            unconf = [k for k, v in g.items() if v.get("required") and not (v.get("argv") or v.get("skip_reason") or v.get("manual"))]
            if unconf:
                res.append(("PROBLEMA", "gate obbligatori NON CONFIGURATI (%d)" % len(unconf), ", ".join(unconf)))
            for k, v in g.items():
                if False:
                    pass
                elif v.get("required") and v.get("skip_reason") and not v.get("accepted_by"):
                    res.append(("ATTENZIONE", "gate obbligatorio saltato senza accettazione scritta: %s" % k, v["skip_reason"]))
        except (ValueError, KeyError):
            res.append(("PROBLEMA", "vibe.gates.json non valido", ""))
    else:
        res.append(("PROBLEMA", "vibe.gates.json assente", "nessuna pipeline configurata"))
    tests = [p for p in iter_files(d) if re.search(r"(^|[\\/])(tests?|__tests__|spec)([\\/]|$)|(test_.*|.*[._]test|.*[._]spec)\.\w+$", os.path.relpath(p, d))
             and not os.path.relpath(p, d).replace("\\", "/").startswith("tools/")]
    res.append(("OK" if tests else "ATTENZIONE", "file di test presenti", "%d file" % len(tests)))
    mp = os.path.join(d, "vibe.project.json")
    if os.path.isfile(mp):
        meta = json.loads(read(mp))
        if "PAYMENT" in meta.get("profiles", []):
            hits = [p for p in iter_files(d) if re.search(r"(?i)idempoten|webhook", read(p)) and not os.path.relpath(p, d).replace("\\", "/").startswith(("tools/", "CLAUDE", "AGENTS"))
                    and os.path.basename(p) not in ("CLAUDE.md", "AGENTS.md", "SPEC.md", "TASKS.md", "INTAKE.md", "README.md", "vibe.py", "vibe.project.json", "vibe.gates.json")]
            res.append(("OK" if hits else "ATTENZIONE", "pagamenti: tracce di webhook/idempotenza nel codice", "%d file" % len(hits)))
    w = max(len(c) for _, c, _ in res)
    for st, c, dt in res:
        print("%-10s %s  %s" % (st, c.ljust(w), dt))
    prob = sum(1 for s, _, _ in res if s == "PROBLEMA")
    print("\nEURISTICA: %d problemi. Un audit verde NON significa 'sicuro': servono i gate reali e il collaudo umano." % prob)
    return 1 if prob else 0


# ---------------------------------------------------------------- ready (verdetto di consegna)
DELIVERY_TEMPLATE = {
    "_nota": "Conferme UMANE per la consegna. Scrivi un nome solo se hai davvero verificato. null = non fatto.",
    "functional_verified_by": None,
    "payments_flows_verified_by": None,
    "documentation_complete_by": None,
    "threat_model_reviewed_by": None,
    "operations_ready_by": None,
    "delivery_authorized_by": None,
    "open_issues": [],
}
# controllo -> (gate che lo compongono, campo di conferma umana oppure None)
CONTROLS = [
    ("Funzionalità richieste", [], "functional_verified_by"),
    ("Sicurezza", ["security_scan", "dependency_scan", "secrets", "abuse", "dast"], None),
    ("Modello delle minacce", [], "threat_model_reviewed_by"),
    ("Autorizzazioni e dati", ["authorization", "migrations"], None),
    ("Pagamenti", [], "payments_flows_verified_by"),
    ("Test automatici", ["unit", "integration", "e2e", "concurrency"], None),
    ("Build e deploy", ["build", "smoke", "staging", "rollback"], None),
    ("Backup e ripristino", ["backup_restore"], None),
    ("Documentazione", [], "documentation_complete_by"),
    ("Operativita' in produzione", ["backup_restore", "rollback"], "operations_ready_by"),
]
CONTROL_NEEDS_FILE = {"Modello delle minacce": THREAT_FILE, "Operativita' in produzione": OPS_FILE}


def cmd_ready(ns):
    d = os.path.abspath(ns.dir)
    sys.path.insert(0, os.path.join(KIT, "tools"))
    import run_gates
    try:
        meta = json.loads(read(os.path.join(d, "vibe.project.json")))
        cfg = run_gates.load_config(os.path.join(d, "vibe.gates.json"))
    except (OSError, ValueError, KeyError) as e:
        print("progetto non valido: %s" % e)
        return 3
    try:
        dl = json.loads(read(os.path.join(d, "vibe.delivery.json")))
    except (OSError, ValueError):
        dl = dict(DELIVERY_TEMPLATE)
        print("AVVISO: vibe.delivery.json assente o non valido: nessuna conferma umana registrata")
    import io, contextlib
    results = {}
    for gid in run_gates.IDS:
        results[gid] = run_gates.run_one(gid, cfg["gates"].get(gid, {"required": False}), d, cfg.get("timeout", 900))
    with contextlib.redirect_stdout(io.StringIO()):
        v_code = cmd_validate(argparse.Namespace(dir=d))
        a_code = cmd_audit(argparse.Namespace(dir=d))
    blocks, missing, rows = [], [], []
    for name, gates, human in CONTROLS:
        if name == "Pagamenti" and "PAYMENT" not in meta.get("profiles", []):
            rows.append((name, "NON APPLICABILE", "nessun profilo PAYMENT"))
            continue
        if name in CONTROL_NEEDS_FILE and CONTROL_NEEDS_FILE[name] not in meta.get("files", []):
            rows.append((name, "NON APPLICABILE", "%s non attivo nel routing" % CONTROL_NEEDS_FILE[name]))
            continue
        req = [g for g in gates if results[g]["required"]]
        states = []
        for g in req:
            r = results[g]
            ok = r["stato"] == "SUPERATO" or (r["stato"] == "SALTATO" and r["accepted_by"])
            states.append((g, r["stato"], ok))
        if human is None and not req:
            rows.append((name, "NON APPLICABILE", "nessun gate obbligatorio in vibe.gates.json (scelta tua: verificala)"))
            continue
        bad = [(g, st) for g, st, ok in states if not ok]
        if name == "Sicurezza" and a_code != 0:
            bad.append(("audit", "PROBLEMI"))
        if bad:
            hard = [b for b in bad if b[1] in ("FALLITO", "PROBLEMI")]
            (blocks if hard else missing).append(name)
            rows.append((name, "BLOCCO" if hard else "NON VERIFICATO", ", ".join("%s=%s" % b for b in bad)))
            continue
        if human and not dl.get(human):
            missing.append(name)
            rows.append((name, "NON VERIFICATO", "manca conferma umana (%s)" % human))
            continue
        rows.append((name, "SUPERATO", ("gate: " + ", ".join(g for g, _, _ in states)) if states else "confermato da %s" % dl.get(human)))
    issues = dl.get("open_issues") or []
    blocking = [i for i in issues if isinstance(i, dict) and i.get("blocking", True) or not isinstance(i, dict)]
    if blocking:
        blocks.append("Problemi aperti")
        rows.append(("Problemi aperti", "BLOCCO", "%d bloccanti" % len(blocking)))
    else:
        rows.append(("Problemi aperti", "SUPERATO", "nessun problema bloccante dichiarato (%d non bloccanti)" % len(issues)))
    if v_code != 0:
        blocks.append("Coerenza del routing")
        rows.append(("Routing coerente", "BLOCCO", "vibe.py validate segnala errori"))
    if not dl.get("delivery_authorized_by"):
        missing.append("Consegna")
        rows.append(("Consegna autorizzata", "NON VERIFICATO", "manca delivery_authorized_by"))
    else:
        rows.append(("Consegna autorizzata", "SUPERATO", "da %s" % dl["delivery_authorized_by"]))
    if meta.get("profile") == "PROTOTIPO":
        blocks.append("Profilo PROTOTIPO")
        rows.append(("Profilo", "BLOCCO", "PROTOTIPO: mai in produzione. Riparti con LIGHT o FULL (00 §2)"))
    w = max(len(r[0]) for r in rows)
    for n, st, dt in rows:
        print("%-16s %s  %s" % (st, n.ljust(w), dt))
    if blocks:
        print("\nVERDETTO: NON PRONTO — bloccanti: %s" % ", ".join(blocks))
        return 1
    if missing:
        print("\nVERDETTO: INCOMPLETO — non verificato: %s. Un controllo non eseguito NON e' superato." % ", ".join(missing))
        return 2
    print("\nVERDETTO: PRONTO per la consegna secondo la configurazione di questo progetto.")
    print("Vale solo quanto valgono i comandi dei gate e le conferme umane: non e' una certificazione di sicurezza.")
    return 0


# ---------------------------------------------------------------- altri comandi
def cmd_modules(ns):
    print("Tipi di prodotto (vibe.py new --type ...):")
    for k, (prof, files, risks) in TYPES.items():
        print("  %-10s profilo %-15s file: %s | rischi: %s" % (k, prof, ", ".join(files) or "-", ", ".join(risks) or "-"))
    print("\nOpzioni: --payments (aggiunge PAYMENT, 34) | --personal-data | --ai-agent L1|L2|L3 (L2/L3 aggiungono 35)")
    print("Profili: FULL (aggiunge 60) | LIGHT | PROTOTIPO (mai in produzione). INFRASTRUTTURA aggiunge 61.")
    print("Forzature: --legal (46) --design (47) --backend (48) --performance (49) --threat-model (60) --ops (61)")
    print("Moduli di rischio (30): " + ", ".join(RISK_HEADINGS))
    print("Non coperto: app mobile nativa (38), videogiochi, sistemi safety-critical.")
    return 0


def _delegate(script, args):
    sys.path.insert(0, os.path.join(KIT, "tools"))
    mod = __import__(script)
    return mod.main(args)


def cmd_report(ns):
    sys.path.insert(0, os.path.join(KIT, "tools"))
    import check_report
    return check_report.check(ns.file)


def cmd_gates(ns):
    d = os.path.abspath(ns.dir)
    return _delegate("run_gates", ["--config", os.path.join(d, "vibe.gates.json"), "--cwd", d] + ns.rest)


def detect_gates(d):
    """Propone un comando per gate guardando lo stack del progetto. Restituisce {gate: (argv, motivo)}. Non esegue nulla."""
    out = {}
    have = shutil.which
    subdirs = [".", "frontend", "backend", "web", "api", "app", "server", "client"]
    for sub in subdirs:
        base = os.path.join(d, sub)
        rel = sub if sub != "." else None
        pj = os.path.join(base, "package.json")
        if os.path.isfile(pj):
            try:
                scripts = (json.loads(read(pj)).get("scripts") or {})
            except ValueError:
                scripts = {}
            npm = ["npm"] + (["--prefix", rel] if rel else [])
            for gate, name in (("lint", "lint"), ("build", "build"), ("unit", "test")):
                if name in scripts and gate not in out:
                    out[gate] = (npm + ["run", name], "script '%s' in %s" % (name, os.path.join(sub, "package.json")))
            if os.path.isfile(os.path.join(base, "tsconfig.json")) and "typecheck" not in out:
                out["typecheck"] = (npm + ["exec", "--", "tsc", "--noEmit"] + (["-p", rel] if rel else []), "tsconfig.json in %s" % sub)
            if have("npm") and "dependency_scan_npm" not in out:
                out["dependency_scan_npm"] = (npm + ["audit", "--omit=dev"], "package.json in %s (npm audit)" % sub)
            if "e2e" in scripts or "test:e2e" in scripts:
                out.setdefault("e2e", (npm + ["run", "test:e2e" if "test:e2e" in scripts else "e2e"], "script e2e in %s" % sub))
        req = os.path.join(base, "requirements.txt")
        pyp = os.path.join(base, "pyproject.toml")
        if os.path.isfile(req) or os.path.isfile(pyp):
            target = rel or "."
            if os.path.isfile(req) and have("pip-audit"):
                out.setdefault("dependency_scan", (["pip-audit", "-r", os.path.join(target, "requirements.txt")], "requirements.txt in %s" % sub))
            if have("bandit"):
                out.setdefault("security_scan", (["bandit", "-q", "-r", target, "-ll"], "codice Python in %s" % sub))
            if have("ruff") and "lint" not in out:
                out["lint"] = (["ruff", "check", target], "codice Python in %s" % sub)
            tests = os.path.join(base, "tests")
            if (os.path.isdir(tests) or any(f.startswith("test_") for f in os.listdir(base) if f.endswith(".py"))) and have("pytest"):
                out.setdefault("unit", (["pytest", "-q", os.path.join(target, "tests") if os.path.isdir(tests) else target], "test Python in %s" % sub))
    if have("gitleaks"):
        out["secrets"] = (["gitleaks", "detect", "--no-banner"], "gitleaks installato")
    return out


def cmd_suggest_gates(ns):
    d = os.path.abspath(ns.dir)
    cfg_p = os.path.join(d, "vibe.gates.json")
    if not os.path.isfile(cfg_p):
        print("manca vibe.gates.json in %s" % d, file=sys.stderr)
        return 2
    cfg = json.loads(read(cfg_p))
    gates = cfg.get("gates", {})
    found = detect_gates(d)
    npm_audit = found.pop("dependency_scan_npm", None)
    if npm_audit and "dependency_scan" not in found:
        found["dependency_scan"] = npm_audit
    elif npm_audit:
        print("NOTA: trovati sia pip-audit sia npm audit: un solo comando per gate. Configura a mano il secondo (es. uno script che li lancia entrambi).")
    changed = 0
    for g, (argv, why) in found.items():
        if g not in gates:
            continue
        cur = gates[g]
        if cur.get("argv") or cur.get("skip_reason") or cur.get("manual"):
            print("GIA' CONFIGURATO  %-16s (lo lascio com'e')" % g)
            continue
        print("PROPOSTA          %-16s %s   [%s]" % (g, " ".join(argv), why))
        if ns.write:
            cur["argv"] = argv
            cur["note"] = "proposto da `vibe.py suggest-gates`: %s. Controlla che sia il comando giusto." % why
            changed += 1
    missing = [g for g, v in gates.items() if v.get("required") and not v.get("argv") and not v.get("skip_reason") and not v.get("manual") and g not in found]
    if missing:
        print("SENZA PROPOSTA (da configurare a mano o da dichiarare SALTATI con motivo): " + ", ".join(missing))
    if ns.write:
        with open(cfg_p, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
        print("Scritti %d gate in vibe.gates.json. Esegui `python vibe.py gates` per provarli: una proposta non e' un gate superato." % changed)
    else:
        print("Nessuna modifica fatta. Aggiungi --write per scrivere le proposte in vibe.gates.json.")
    return 0


def cmd_eval(ns):
    return _delegate("ai_eval", ns.rest)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vibe.py", description="CLI del Vibe Coding Kit v" + VERSION)
    sp = ap.add_subparsers(dest="cmd")
    sp.add_parser("modules")
    n = sp.add_parser("new")
    n.add_argument("name")
    n.add_argument("--dir")
    n.add_argument("--type", choices=sorted(TYPES), default=None)
    n.add_argument("--flow", choices=["creare", "modifica"], default="creare")
    n.add_argument("--profile", choices=["FULL", "LIGHT", "PROTOTIPO"], default=None)
    n.add_argument("--payments", action="store_true", default=None)
    n.add_argument("--personal-data", dest="personal_data", action="store_true", default=None)
    n.add_argument("--ai-agent", dest="ai_agent", choices=["no", "L1", "L2", "L3", "l1", "l2", "l3"], default=None)
    n.add_argument("--legal", action="store_true", help="attiva 46 (privacy, cookie, consensi, recesso, accessibilita', licenze)")
    n.add_argument("--design", action="store_true", help="attiva 47 (design e pattern vietati)")
    n.add_argument("--backend", action="store_true", help="attiva 48 (competenze backend: scelte in SPEC §1)")
    n.add_argument("--frontend", action="store_true", help="attiva il modulo FRONTEND (interfaccia nel browser)")
    n.add_argument("--integrations", action="store_true", help="attiva il modulo INTEGRAZIONI ESTERNE (API di terzi)")
    n.add_argument("--performance", action="store_true", help="attiva 49 (prestazioni: solo se ci sono soglie di velocita' in SPEC §11)")
    n.add_argument("--threat-model", dest="threat_model", action="store_true", help="attiva 60 (modello delle minacce) anche fuori dal profilo FULL")
    n.add_argument("--ops", action="store_true", help="attiva 61 (SLO, avvisi, runbook, incidenti, manutenzione) anche senza INFRASTRUTTURA")
    n.add_argument("--confirmed-by", dest="confirmed_by")
    n.add_argument("--excluded")
    n.add_argument("--yes", action="store_true", help="non interattivo: usa i default dove non indicato")
    n.add_argument("--force", action="store_true")
    n.add_argument("--inline", action="store_true", help="CLAUDE.md completo con tutti i moduli dentro (default: compatto, moduli in kit/)")
    v = sp.add_parser("validate")
    v.add_argument("dir", nargs="?", default=".")
    a = sp.add_parser("audit")
    a.add_argument("dir", nargs="?", default=".")
    r = sp.add_parser("report")
    r.add_argument("file")
    g = sp.add_parser("gates")
    g.add_argument("dir", nargs="?", default=".")
    sg = sp.add_parser("suggest-gates")
    sg.add_argument("dir", nargs="?", default=".")
    sg.add_argument("--write", action="store_true", help="scrive le proposte in vibe.gates.json (solo i gate non ancora configurati)")
    rd = sp.add_parser("ready")
    rd.add_argument("dir", nargs="?", default=".")
    e = sp.add_parser("eval")
    ns, extra = ap.parse_known_args(argv)
    if extra and ns.cmd not in ("gates", "eval"):
        ap.error("argomenti non riconosciuti: %s" % " ".join(extra))
    ns.rest = extra
    if not ns.cmd:
        ap.print_help()
        return 2
    if ns.cmd == "new":
        interactive = sys.stdin.isatty() and sys.stdout.isatty() and not ns.yes
        def ask(q, default):
            if not interactive:
                return default
            try:
                x = input("%s [%s]: " % (q, default)).strip()
            except EOFError:
                return default
            return x or default
        if ns.type is None:
            ns.type = ask("Tipo (%s)" % "/".join(sorted(TYPES)), "website")
            if ns.type not in TYPES:
                print("tipo sconosciuto: %s" % ns.type, file=sys.stderr)
                return 2
        if ns.payments is None:
            ns.payments = ask("Gestisce pagamenti? (s/n)", "n").lower().startswith(("s", "y"))
        if ns.personal_data is None:
            ns.personal_data = ask("Tratta dati personali? (s/n)", "n").lower().startswith(("s", "y"))
        if ns.ai_agent is None and ns.type == "agent" and not interactive:
            print("tipo 'agent': indica il livello con --ai-agent L1|L2|L3 (nel dubbio il piu' alto)", file=sys.stderr)
            return 2
        if ns.ai_agent is None:
            ns.ai_agent = ask("Agente AI? (no/L1/L2/L3)", "no" if ns.type != "agent" else "L2")
        ns.ai_agent = ns.ai_agent.upper() if ns.ai_agent.lower() != "no" else "no"
        if ns.ai_agent not in ("no", "L1", "L2", "L3"):
            print("livello agente non valido", file=sys.stderr)
            return 2
        if ns.profile is None:
            ns.profile = ask("Profilo (FULL/LIGHT/PROTOTIPO)", "LIGHT" if ns.type == "script" else "FULL").upper()
            if ns.profile not in ("FULL", "LIGHT", "PROTOTIPO"):
                print("profilo non valido", file=sys.stderr)
                return 2
        try:
            return cmd_new(ns)
        except FileExistsError as ex:
            print("esiste gia': %s" % ex, file=sys.stderr)
            return 2
    return {"modules": cmd_modules, "validate": cmd_validate, "audit": cmd_audit, "report": cmd_report,
            "gates": cmd_gates, "eval": cmd_eval, "ready": cmd_ready, "suggest-gates": cmd_suggest_gates}[ns.cmd](ns)


if __name__ == "__main__":
    sys.exit(main())
