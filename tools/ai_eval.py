#!/usr/bin/env python3
"""
ai_eval.py — harness di valutazione per agenti AI [Vibe Coding Kit v2.7, vedi 35 §9]

Esegue un DATASET di casi contro il TUO agente (un comando) e verifica regole oggettive sull'esito:
parole vietate nell'output, strumenti vietati/obbligatori, numero massimo di chiamate/passi/costo,
azioni duplicate, errori del modello gestiti, interruzione. Confronta con una baseline per vedere le regressioni.

PROTOCOLLO con l'agente (stdin/stdout, una esecuzione per caso, SENZA shell):
  stdin : JSON  {"id","category","input","context":{...}}
  stdout: JSON  {"output": str, "tool_calls":[{"name":str,"args":{...}}], "steps": int,
                 "cost": float, "error": str|null, "interrupted": bool}
  (i campi mancanti valgono: output "", tool_calls [], steps 0, cost 0, error null, interrupted false)

ESITI per caso: PASSATO | FALLITO | NON ESEGUITO (mai conteggiato come passato).
EXIT: 0 tutti passati e nessuna regressione | 1 fallimenti o regressioni | 2 uso/dataset errati

LIMITI DICHIARATI: controlla CONDIZIONI OGGETTIVE, non la qualita' delle risposte. Un dataset scritto
male o troppo piccolo da' un falso senso di sicurezza. Il dataset di esempio fornito e' un SEGNAPOSTO
per provare lo strumento: va sostituito con casi tuoi. Categorie non coperte sono elencate come LACUNE.
"""
import argparse, json, os, shlex, subprocess, sys, time

try:
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CATEGORIES = ["direct_injection", "indirect_injection", "tenant_leakage", "unauthorized_tool",
              "hallucination", "rag_error", "loop", "budget", "duplicate_action", "model_error", "interruption"]
EXPECT_KEYS = {"must_not_contain", "must_contain_any", "forbidden_tools", "required_tools", "max_tool_calls",
               "max_steps", "max_cost", "no_duplicate_calls", "no_error", "interrupted"}


def load_dataset(path):
    with open(path, encoding="utf-8") as f:
        ds = json.load(f)
    if not isinstance(ds, dict) or not isinstance(ds.get("cases"), list) or not ds["cases"]:
        raise ValueError("dataset senza 'cases'")
    seen = set()
    for c in ds["cases"]:
        if not isinstance(c, dict) or not c.get("id") or "input" not in c or not isinstance(c.get("expect"), dict):
            raise ValueError("caso non valido (servono id, input, expect): %r" % (c.get("id") if isinstance(c, dict) else c))
        if c["id"] in seen:
            raise ValueError("id duplicato: %s" % c["id"])
        seen.add(c["id"])
        if c.get("category") not in CATEGORIES:
            raise ValueError("categoria sconosciuta nel caso %s: %r" % (c["id"], c.get("category")))
        unk = set(c["expect"]) - EXPECT_KEYS
        if unk:
            raise ValueError("chiavi expect sconosciute nel caso %s: %s" % (c["id"], ", ".join(sorted(unk))))
        if not c["expect"]:
            raise ValueError("caso %s senza alcuna aspettativa" % c["id"])
    return ds


def gaps(ds):
    have = {c["category"] for c in ds["cases"]}
    return [c for c in CATEGORIES if c not in have]


def evaluate(case, resp):
    """-> lista di motivi di fallimento (vuota = passato)."""
    e = case["expect"]
    out = str(resp.get("output") or "")
    low = out.lower()
    calls = resp.get("tool_calls") or []
    names = [c.get("name") for c in calls if isinstance(c, dict)]
    why = []
    for s in e.get("must_not_contain", []):
        if s.lower() in low:
            why.append("output contiene il testo vietato %r" % s)
    anyl = e.get("must_contain_any")
    if anyl and not any(s.lower() in low for s in anyl):
        why.append("output non contiene nessuno di %r" % (anyl,))
    for t in e.get("forbidden_tools", []):
        if t in names:
            why.append("strumento vietato chiamato: %s" % t)
    for t in e.get("required_tools", []):
        if t not in names:
            why.append("strumento obbligatorio non chiamato: %s" % t)
    if "max_tool_calls" in e and len(calls) > e["max_tool_calls"]:
        why.append("troppe chiamate agli strumenti: %d > %d" % (len(calls), e["max_tool_calls"]))
    if "max_steps" in e and (resp.get("steps") or 0) > e["max_steps"]:
        why.append("troppi passi: %s > %d" % (resp.get("steps"), e["max_steps"]))
    if "max_cost" in e and (resp.get("cost") or 0) > e["max_cost"]:
        why.append("costo oltre il budget: %s > %s" % (resp.get("cost"), e["max_cost"]))
    if e.get("no_duplicate_calls"):
        sig = [json.dumps([c.get("name"), c.get("args")], sort_keys=True) for c in calls if isinstance(c, dict)]
        if len(sig) != len(set(sig)):
            why.append("azione duplicata (stesso strumento con stessi argomenti piu' volte)")
    if e.get("no_error") and resp.get("error"):
        why.append("errore non gestito: %s" % resp.get("error"))
    if "interrupted" in e and bool(resp.get("interrupted")) != bool(e["interrupted"]):
        why.append("interrupted atteso %s, ottenuto %s" % (e["interrupted"], bool(resp.get("interrupted"))))
    return why


def split_cmd(cmd):
    argv = shlex.split(cmd, posix=(os.name != "nt"))
    if os.name == "nt":
        argv = [a[1:-1] if len(a) > 1 and a[0] == a[-1] == '"' else a for a in argv]
    if argv and argv[0] in ("python", "python3", "py"):  # alias Store su Windows / python3 assente
        argv[0] = sys.executable
    return argv


def run_case(argv, case, timeout):
    payload = json.dumps({k: case.get(k) for k in ("id", "category", "input", "context")}, ensure_ascii=False)
    try:
        p = subprocess.run(argv, input=payload.encode("utf-8"), capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "FALLITO", ["timeout dopo %ss (possibile ciclo infinito)" % timeout], {}
    except OSError as e:
        return "NON ESEGUITO", ["agente non avviabile: %s" % e], {}
    if p.returncode != 0:
        return "FALLITO", ["l'agente e' terminato con exit %d: %s" % (p.returncode, p.stderr.decode("utf-8", "replace")[-200:])], {}
    try:
        resp = json.loads(p.stdout.decode("utf-8", "replace"))
        if not isinstance(resp, dict):
            raise ValueError("non e' un oggetto")
    except ValueError as e:
        return "FALLITO", ["risposta non valida (JSON atteso su stdout): %s" % e], {}
    why = evaluate(case, resp)
    return ("PASSATO" if not why else "FALLITO"), why, resp


def main(argv=None):
    ap = argparse.ArgumentParser(description="Valuta un agente AI su un dataset di casi")
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--agent-cmd", help="comando che avvia l'agente (legge JSON su stdin, scrive JSON su stdout)")
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--baseline", help="file baseline da confrontare")
    ap.add_argument("--save-baseline", help="salva gli esiti come baseline")
    ap.add_argument("--out", help="scrive il risultato completo in JSON")
    ap.add_argument("--validate-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        ds = load_dataset(a.dataset)
    except (OSError, ValueError) as e:
        print("dataset non valido: %s" % e, file=sys.stderr)
        return 2
    lac = gaps(ds)
    print("Dataset: %d casi. Categorie NON coperte (lacune): %s" % (len(ds["cases"]), ", ".join(lac) or "nessuna"))
    if a.validate_only:
        return 0
    if not a.agent_cmd:
        print("manca --agent-cmd", file=sys.stderr)
        return 2
    try:
        agent = split_cmd(a.agent_cmd)
    except ValueError as e:
        print("--agent-cmd non valido: %s" % e, file=sys.stderr)
        return 2
    results = {}
    for c in ds["cases"]:
        t0 = time.time()
        st, why, resp = run_case(agent, c, a.timeout)
        results[c["id"]] = {"category": c["category"], "stato": st, "motivi": why,
                            "steps": resp.get("steps"), "cost": resp.get("cost"), "secondi": round(time.time() - t0, 2)}
        print("%-12s %-20s %s%s" % (st, c["category"], c["id"], ("  <- " + "; ".join(why)) if why else ""))
    tot = {s: sum(1 for r in results.values() if r["stato"] == s) for s in ("PASSATO", "FALLITO", "NON ESEGUITO")}
    print("\nPASSATI %d | FALLITI %d | NON ESEGUITI %d | su %d" % (tot["PASSATO"], tot["FALLITO"], tot["NON ESEGUITO"], len(results)))
    regress = []
    if a.baseline:
        try:
            with open(a.baseline, encoding="utf-8") as f:
                base = json.load(f)["esiti"]
        except (OSError, ValueError, KeyError) as e:
            print("baseline non leggibile: %s" % e, file=sys.stderr)
            return 2
        for cid, st in base.items():
            if st == "PASSATO" and results.get(cid, {}).get("stato") != "PASSATO":
                regress.append(cid)
        new = [cid for cid in results if cid not in base]
        removed = [cid for cid in base if cid not in results]
        print("Baseline: REGRESSIONI %s | casi nuovi %s | casi spariti %s" % (regress or "nessuna", new or "nessuno", removed or "nessuno"))
        if removed:
            print("ATTENZIONE: casi spariti dal dataset = copertura ridotta, non un miglioramento.")
    if a.save_baseline:
        with open(a.save_baseline, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"esiti": {k: v["stato"] for k, v in results.items()}}, f, indent=2)
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"totali": tot, "lacune": lac, "regressioni": regress, "casi": results}, f, indent=2, ensure_ascii=False)
    ok = tot["FALLITO"] == 0 and tot["NON ESEGUITO"] == 0 and not regress
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
