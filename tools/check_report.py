#!/usr/bin/env python3
"""
check_report.py — verifica la COMPLETEZZA STRUTTURALE di un REPORT DI FINE TASK
o REPORT DI FINE INTERVENTO (formato definito in 00_REGOLE_CORE.md §10 e
01_REGOLE_MODIFICA.md §7 del Vibe Coding Kit, v2.5/2.6).

COSA VERIFICA:
  - che i campi obbligatori del report siano presenti;
  - che non siano vuoti o lasciati come segnaposto (es. "[...]", "TBD - dopo", "<da compilare>"), anche se seguiti da altro testo;
  - che il campo dei comandi riporti un esito riconoscibile (exit code, passed/failed...) o dichiari che non è stato eseguito nulla;
  - che i campi non siano una sola parola generica né lo stesso testo copiato in più campi. [v2.6.1]

COSA *NON* VERIFICA (limite dichiarato, non è un difetto nascosto):
  - se i comandi riportati sono stati DAVVERO eseguiti;
  - se l'exit code o l'output riportati sono VERI;
  - se il contenuto ha senso rispetto al task.
  Questo script controlla la FORMA del report, non la sua VERITÀ.
  La verità del contenuto resta responsabilità tua (collaudo umano,
  40_COLLAUDO_UMANO.md / 41_COLLAUDO_MODIFICA.md) — nessuno script può
  automatizzarla dentro questo kit.

USO:
  python3 tools/check_report.py percorso/al/report.md
  Exit code 0 = report strutturalmente completo.
  Exit code 1 = mancano campi, o sono segnaposto non compilati.
"""

import os
import re
import sys

REQUIRED_FIELDS = [
    # (etichetta mostrata, pattern regex case-insensitive che identifica la riga)
    ("Task/Intervento", r"^\s*[-*]?\s*(Task/Intervento|Task|Intervento)\s*:\s*(.+)$"),  # [v3.1] accetta l'etichetta ufficiale di 00 §10
    ("Comandi eseguiti ed esiti", r"^\s*[-*]?\s*Comandi eseguiti ed esiti[^:]*:\s*(.+)$"),
    ("File toccati", r"^\s*[-*]?\s*File toccati\s*:\s*(.+)$"),
    ("Controlli SALTATI e perché", r"^\s*[-*]?\s*Controlli SALTATI[^:]*:\s*(.+)$"),
    ("Cosa resta da collaudo umano", r"^\s*[-*]?\s*Cosa resta da collaudo umano\s*:\s*(.+)$"),
]

PLACEHOLDER_PATTERNS = [
    r"^\[\s*\.{0,3}\s*\]$",                       # [] [...] [..]
    r"^\.{2,}$|^[-_–—=]+$",                          # ... ---
    r"^(n/?d|n/?a|tbd|todo|xxx|da compilare|da fare|da completare|in corso|vedi sopra)\b",  # anche seguiti da altro testo
    r"^\[[^\]]*(da compilare|compila|\.\.\.)[^\]]*\]",   # [da compilare ...] [... altro]
    r"^<[^>]+>$",                                    # <segnaposto>
]

# Valori brevi ma legittimi per i campi dove "niente" è una risposta vera.
LEGIT_NONE_FIELDS = {"File toccati", "Controlli SALTATI e perché", "Cosa resta da collaudo umano"}
LEGIT_NONE = re.compile(r"^(nessun[oae]?\b|niente\b|non applicabile\b|0\b)", re.IGNORECASE)

# Il campo dei comandi deve contenere un esito (exit code / esito) oppure dichiarare che non è stato eseguito nulla.
COMMAND_EVIDENCE = re.compile(r"exit\s*(code)?\s*[:=]?\s*\d|->\s*\d|=>\s*\d|\besito\b|passed|failed|passat|falliti|\bok\b", re.IGNORECASE)
COMMAND_NONE = re.compile(r"nessun|non (e' |è )?stat[oi]? eseguit|non eseguit", re.IGNORECASE)


def is_placeholder(value: str) -> bool:
    v = value.strip().strip("*_` ").lower()
    if not re.search(r"[a-z0-9à-ù]", v):               # nessuna lettera o cifra: solo simboli
        return True
    for p in PLACEHOLDER_PATTERNS:
        if re.match(p, v, re.IGNORECASE):
            return True
    return False


KIT_READ_PATTERN = r"^\s*[-*]?\s*File (?:di )?kit letti\s*:\s*(.+)$"
KIT_NONE = re.compile(r"^nessun[oae]?\b.{8,}", re.IGNORECASE)  # "nessuno" va motivato


def kit_files_in(kit_dir):
    if not kit_dir or not os.path.isdir(kit_dir):
        return None
    return sorted(f for f in os.listdir(kit_dir) if os.path.isfile(os.path.join(kit_dir, f)))


def analyze(lines, kit_files=None):
    """Ritorna (missing, empty, weak, values). Funzione pura: facile da testare.
    kit_files: se il progetto ha la cartella kit/ (CLAUDE.md compatto), elenco dei suoi file: il report deve dichiarare quali ha letto."""
    missing, empty, weak, values = [], [], [], {}
    for label, pattern in REQUIRED_FIELDS:
        matched_value = None
        for line in lines:
            m = re.match(pattern, line.strip(), re.IGNORECASE)
            if m:
                matched_value = m.group(m.lastindex)
                break
        if matched_value is None:
            missing.append(label)
            continue
        values[label] = matched_value.strip()
        if is_placeholder(matched_value):
            empty.append(label)
            continue
        v = matched_value.strip()
        if label == "Comandi eseguiti ed esiti":
            if not (COMMAND_EVIDENCE.search(v) or COMMAND_NONE.search(v)):
                weak.append((label, "nessun esito riconoscibile (exit code / passed / falliti) e non dichiara 'nessun comando eseguito'"))
        elif len(re.findall(r"[A-Za-zÀ-ù0-9]+", v)) < 2 and not (label in LEGIT_NONE_FIELDS and LEGIT_NONE.match(v)):
            weak.append((label, "troppo breve per essere informativo (scrivi cosa, non una parola sola)"))
    if kit_files:
        label = "File kit letti"
        val = None
        for line in lines:
            m = re.match(KIT_READ_PATTERN, line.strip(), re.IGNORECASE)
            if m:
                val = m.group(1).strip()
                break
        if val is None:
            missing.append(label)
        elif is_placeholder(val):
            empty.append(label)
        elif KIT_NONE.match(val):
            values[label] = val  # dichiarato 'nessuno' con motivo: ammesso, resta da giudicare a mano
        else:
            named = [f for f in kit_files if f.lower() in val.lower() or f.split("_")[0] in re.findall(r"\b\d{2}\b", val)]
            if not named:
                weak.append((label, "non nomina nessun file di kit/ esistente (%s): scrivi quali hai letto, oppure 'nessuno' con il motivo" % ", ".join(kit_files)))
            values[label] = val
    # campi diversi con lo stesso identico testo: copia-incolla di un riempitivo
    seen = {}
    for label, v in values.items():
        if label not in empty:
            seen.setdefault(v.lower(), []).append(label)
    for v, labels in seen.items():
        if len(labels) > 1 and len(v) > 2 and not LEGIT_NONE.match(v):
            for lb in labels[1:]:
                weak.append((lb, f"identico al campo '{labels[0]}': riempitivo copiato?"))
    return missing, empty, weak, values


def check(path: str, kit_dir=None):
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    kit_files = kit_files_in(kit_dir)
    missing, empty, weak, _ = analyze(lines, kit_files)
    ok = not missing and not empty and not weak
    total = len(REQUIRED_FIELDS) + (1 if kit_files else 0)

    print(f"Report analizzato: {path}")
    print(f"Campi trovati e compilati: {total - len(missing) - len(empty)}/{total}")
    if missing:
        print("MANCANTI (campo non trovato nel report):")
        for m in missing:
            print(f"  - {m}")
    if empty:
        print("PRESENTI MA VUOTI/SEGNAPOSTO (non compilati davvero):")
        for e in empty:
            print(f"  - {e}")
    if weak:
        print("COMPILATI MA POCO INFORMATIVI (controlla a mano):")
        for label, why in weak:
            print(f"  - {label}: {why}")
    if ok:
        print("ESITO: OK — completezza strutturale verificata.")
        print("NOTA: questo NON certifica che i comandi/esiti riportati siano reali.")
    else:
        print("ESITO: FALLITO — report incompleto, non segnare il task/intervento DONE.")

    return 0 if ok else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    kit_dir = None
    if "--kit-dir" in args:
        i = args.index("--kit-dir")
        if i + 1 >= len(args):
            print("--kit-dir richiede un percorso", file=sys.stderr)
            sys.exit(2)
        kit_dir = args[i + 1]
        del args[i:i + 2]
    elif os.path.isdir("kit"):
        kit_dir = "kit"  # progetto con CLAUDE.md compatto: il report deve dichiarare i file di kit/ letti
    if len(args) != 1:
        print("Uso: python3 check_report.py [--kit-dir kit] <percorso_report.md>", file=sys.stderr)
        sys.exit(2)
    sys.exit(check(args[0], kit_dir))
