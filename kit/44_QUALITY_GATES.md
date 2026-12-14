# QUALITY GATES — pipeline di controlli

> Il kit non esegue i gate per te: li descrive e ti dice come riportarli. Vanno configurati sullo stack reale (§3).

## 1. Principi
1. **Non eseguito ≠ superato.** Stati: `SUPERATO`, `FALLITO`, `SALTATO` (con motivo), `NON VERIFICABILE QUI` (serve un ambiente o una persona). Nessun «ok implicito».
2. **Li esegue un programma**, non l'AI che dichiara «ho controllato». L'AI può lanciarli e riportare l'output; la CI è la versione indipendente.
3. **Un gate rosso blocca** consegna, deploy e chiusura del task. Un gate SALTATO obbligatorio blocca finché non è accettato per iscritto.
4. **Configurati sullo stack reale.** Un gate descritto ma senza comando nel repository non esiste.

## 2. Pipeline

| # | Gate | Cosa verifica | LIGHT | FULL |
|---|---|---|---|---|
| 1 | Lint | stile ed errori statici | sì | sì |
| 2 | Typecheck | tipi, se il linguaggio li ha | se previsto | sì |
| 3 | Unit test | logica dei moduli | sì | sì |
| 4 | Integration test | database e servizi reali di prova | essenziali | sì |
| 5 | Test di abuso | auth, permessi, input ostile (`00` §6) | sì | sì |
| 6 | E2E | flussi critici da browser | manuale | sì, se c'è frontend |
| 7 | Security scan | problemi statici ad alta severità | sì | sì |
| 8 | Dependency scan | vulnerabilità note nelle dipendenze | sì | sì |
| 9 | Segreti | nessun segreto nel codice e nella cronologia | sì | sì |
| 10 | Accessibilità | scan automatico (axe) e tastiera | se frontend | sì |
| 11 | Build | si compila da zero | sì | sì |
| 12 | Smoke test | l'app avviata risponde | sì | sì |
| 13 | Deploy staging | stesso artefatto, ambiente simile | — | sì |
| 14 | Rollback | ritorno alla versione precedente | documentato | provato |
| 15 | Migrazioni | su copia dei dati, senza perdita | se c'è un DB | sì |
| 16 | Backup e restore | backup ripristinato e leggibile | se c'è un DB in produzione | sì |
| 17 | Concorrenza | invarianti sotto richieste simultanee | se stock, saldi, quote | sì |
| 18 | Carico | load test alla soglia di SPEC §11 | se sopra soglia | sì |
| 19 | Autorizzazione | utente A non accede a risorse di B | se più utenti | sì |
| 20 | Scan dinamico (DAST) | l'app avviata, attaccata dall'esterno: intestazioni, cookie, errori, injection di base | consigliato | sì |

I controlli legali e di accessibilità di `46` §13 sono una checklist di collaudo, non gate numerati: la numerazione resta quella dello strumento `run_gates.py` (20 gate). Se vuoi renderli automatici, aggiungili come comandi di gate nel progetto.

## 3. Configurazione
Nel task «setup» si scrive e si prova **un comando per gate**, in un file di script (`package.json`, `Makefile`, `pyproject.toml`).

| Gate | Node/TypeScript | Python |
|---|---|---|
| Lint | `eslint .` | `ruff check .` |
| Typecheck | `tsc --noEmit` | `mypy .` |
| Unit/integration | `vitest run` / `jest` | `pytest` |
| E2E | `playwright test` | `pytest` con browser |
| Dipendenze | `npm audit --omit=dev` | `pip-audit` |
| Codice | `eslint-plugin-security` | `bandit -r .` |
| Segreti | `gitleaks detect` | `gitleaks detect` |
| Build | `npm run build` | `python -m compileall -q .` |
| Scan dinamico | `docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t <URL di staging>` | idem |

Configurazioni di partenza già compilate per stack comuni in `reference/gates/` (FastAPI + PostgreSQL, Next.js): copiale in `vibe.gates.json` e adattale. Sono un punto di partenza, non gate superati.

Un gate senza comando per lo stack è SALTATO con motivo, non «superato» per default. `python vibe.py suggest-gates` propone comandi da controllare: una proposta non è un gate superato.

**Descritto vs configurato:** ogni gate ha due informazioni, «configurato?» (esiste un comando) ed «esito». `tools/run_gates.py` legge `vibe.gates.json` ed esegue i comandi senza shell.

## 4. Repo esistente
1. **Baseline prima di toccare:** esegui i gate prima dell'intervento e salva il risultato. Dopo, confronta: distingui i problemi nuovi da quelli preesistenti.
2. **Dipendenze prima della consegna:** un repository consegnato con vulnerabilità note nel dependency scan non è consegnabile. Gli aggiornamenti sono un intervento a parte, con test.
3. **Limiti dell'ambiente:** un gate che fallisce per cause esterne (rete, database o Redis assenti) è `NON VERIFICABILE QUI`, con la causa scritta.
4. **Prima di lanciare i gate di un repository non tuo**, leggi i comandi con `python tools/run_gates.py --list`: sono comandi che girano sul tuo computer.
5. **Falsi positivi:** si eccettuano con una regola mirata e commentata, mai disattivando la regola ovunque.

## 5. Report dei gate
Una riga per gate, da incollare nel report di fine task:

```
GATE                 STATO              COMANDO                  EXIT   NOTE
Lint                 SUPERATO           ruff check .             0
Unit test            SUPERATO           pytest -q                0      42 passati, 0 falliti
E2E                  SALTATO            —                        —      nessun browser: va al collaudo umano
Dependency scan      FALLITO            pip-audit                1      1 vulnerabilità alta: da aggiornare
Segreti              NON VERIFICABILE   —                        —      gitleaks non installato
```

Aggiungi: test passati, falliti e saltati; copertura se misurata (altrimenti dillo); elenco dei controlli non eseguibili. Una riga mancante equivale a «non fatto».

## 6. Regressione
Nel flusso di modifica e a ogni task: i test passati non diminuiscono e i test saltati non aumentano senza motivo scritto. Un test rimosso o disattivato per far passare un gate è un fallimento del lavoro.

## 7. Gate in CI e nelle pull request
I gate eseguiti in locale li lancia l'AI o la persona. In CI li lancia un programma che nessuno dei due controlla: è la verifica indipendente.
- `reference/ci/gates.yml`: esegue `run_gates.py` a ogni PR e push su `main`, e blocca la PR se la descrizione non contiene un report di fine task completo (`tools/check_report.py`).
- `reference/ci/pull_request_template.md`: la descrizione della PR già nel formato del report (`00` §10).
- `reference/ci/dependabot.yml`: aggiornamenti automatici delle dipendenze e delle azioni CI (`61` §6).
- `reference/ci/zap-baseline.yml`: scan dinamico (gate 20) su staging, a mano e ogni settimana.
- **Protezione del branch principale** (impostazioni del repository): PR obbligatoria, controlli `quality-gates` e `pr-report` obbligatori, nessun push diretto su `main`, nessuna eccezione per gli amministratori. Senza questa impostazione la CI segnala ma non blocca.

## 8. Cosa NON fa la pipeline
Non dimostra che il software sia giusto per chi lo usa (serve la specifica e il collaudo umano), non sostituisce una revisione di sicurezza esterna per pagamenti e dati sensibili, non garantisce l'assenza di bug. Riduce il rischio e rende visibile ciò che non è stato controllato.
