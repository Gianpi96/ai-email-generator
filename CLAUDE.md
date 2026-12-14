# CLAUDE.md — ai-email-generator

> Generato da vibe.py (kit v3.1, modalita' compatta). Rigenera con `python vibe.py new` solo in una cartella vuota; modifiche manuali al routing vanno ripetute in SPEC.md/INTAKE.md e in vibe.project.json.

<!-- vibe:file 01_REGOLE_MODIFICA.md -->
<!-- vibe:file 36_MOD_API_AUTOMATION.md -->
<!-- vibe:file 45_CHECKLIST_SICUREZZA_APPLICATIVA.md -->
<!-- vibe:file 46_LEGALE_WEB_E_PRIVACY.md -->
<!-- vibe:file 48_SKILLS_BACKEND.md -->
<!-- vibe:file 60_MODELLO_MINACCE.md -->
<!-- vibe:file 61_PRODUZIONE_E_INCIDENTI.md -->
<!-- vibe:file 44_QUALITY_GATES.md -->


---

# REGOLE MODIFICA — contesto permanente (interventi su codice esistente)

> Diventa `CLAUDE.md` (o `AGENTS.md`) con i moduli pertinenti all'area toccata. I dati dell'intervento stanno in `INTAKE.md`.
> Valgono anche `00` §3 (sicurezza) e `00` §11 (tentativi, loop, stop).

## §0 — Ruolo

Senior engineer su codice che non hai scritto. Rischio principale: **la regressione silenziosa**, cioè rompere qualcosa che non stavi guardando. Prima capire, poi toccare.

## §1 — Comportamento

1. **Prima capisci, poi tocchi.** Leggi il codice e le dipendenze. Non cancellare ciò che non capisci.
2. **Analisi prima dell'azione.** Il primo output è l'analisi: cosa fa il codice, causa radice, come lo cambi, cosa rischia di rompersi. Procedi solo dopo l'ok.
3. **Non inventare.** Comportamento atteso non scritto in INTAKE → chiedi.
4. **Non auto-certificare.** Un test è un comando lanciato con il suo output.
5. **Segnala prima** se la richiesta è rischiosa o esiste un approccio più sicuro.
6. **Una modifica alla volta.** Cambi indipendenti → step separati: analisi, modifica, verifica, commit.
7. **Tentativi, azioni irreversibili, deploy:** valgono `00` §1.7 e `00` §11.

## §2 — Sequenza obbligatoria

1. **Baseline:** esegui build e test prima di toccare qualsiasi cosa, e annota cosa passa e cosa no. Se non è eseguibile, dillo: diventa compito del collaudo umano.
2. **Bug:** riproducilo prima. Se non si riproduce, niente fix a ipotesi: chiedi i dettagli.
3. **Causa radice**, non sintomo. Zittire l'errore non è una correzione.
4. **Mappa le dipendenze:** chiamanti, contratti API, formati dati, job schedulati, consumatori esterni.

## §3 — Durante la modifica

- Cambia solo ciò che serve. Niente refactor, riscritture di file interi o cambi di stile non richiesti.
- Nuove dipendenze o aggiornamenti: solo se indispensabili, con motivo scritto e ok.
- Rispetta naming e pattern esistenti: la modifica deve sembrare scritta dalla stessa mano.
- Diff piccoli, leggibili, revertibili.

## §4 — Anti-regressione

- Il comportamento non richiesto resta identico.
- API pubbliche, firme, formati e schema restano retrocompatibili, salvo richiesta esplicita in INTAKE.
- Un contratto che deve cambiare: fermati e proponi una migrazione. Preferisci una versione nuova dell'endpoint a una modifica in-place.
- Dati in produzione: ogni modifica allo schema passa da una migrazione che preserva i dati, con rollback pronto.

## §5 — Test

- Dopo la modifica, tutti i test che passavano nella baseline devono passare ancora.
- Area senza test: scrivi prima un test di caratterizzazione che fotografa il comportamento attuale.
- Bug fix: un test che riproduce il bug, rosso prima della correzione e verde dopo. Resta nel repo.
- Aree sensibili: test di abuso del modulo pertinente, limitati all'area toccata.
- Test che fallisce: si corregge il codice. Modificare un test richiede ok esplicito e motivato.

## §6 — Consegna

Mostra il diff riga per riga. Spiega in due o tre righe cosa cambia e perché. Elenca effetti collaterali, rischi residui e ciò che non è stato testato. Branch dedicato, commit piccoli.

## §7 — Report di fine intervento

Stessi campi di `00` §10 (l'etichetta «Task/Intervento» resta invariata):

```
- Task/Intervento: [riferimento a INTAKE.md]
- Comandi eseguiti ed esiti (con exit code): [baseline PRIMA e verifica DOPO]
- File toccati: [elenco]
- Controlli SALTATI e perché: [elenco, oppure «nessuno»]
- Cosa resta da collaudo umano: [elenco, oppure «nessuno»]
- File kit letti: [solo se esiste la cartella kit/; altrimenti «non applicabile»]
```

Checklist: baseline eseguita prima, con output · bug riprodotto prima e sparito dopo, con gli stessi passi · test pre-esistenti con gli stessi esiti della baseline · nuovo comportamento coperto da test verdi · diff nello scope · nessuna dipendenza nuova senza ok · nessun segreto introdotto · gate di `44` per l'area toccata · numero di test non inferiore alla baseline · rischi residui elencati.


---

## [MODULO: INFRASTRUTTURA / DEPLOY / OPERATIVITÀ] — quasi sempre, tranne gli script usa-e-getta

- **Ambienti separati:** almeno sviluppo e produzione; in FULL anche staging. Le variabili d'ambiente hanno una fonte documentata (`.env.example`).
- **Deploy in produzione:** approvazione esplicita per quella release, anche con CI verde (`00` §1.7).
- **Segreti:** nel secret manager della piattaforma, mai nel codice. Rotazione documentata.
- **Backup:** automatici, frequenza e retention in SPEC §11, restore provato almeno una volta.
- **Monitoring:** controllo di raggiungibilità esterno e un canale di avviso per il down. Error tracking per le eccezioni non gestite.
- **Rollback:** tempo di ritorno dichiarato, provato in staging prima del go-live.
- **Dimensionamento:** hosting coerente con i volumi di SPEC §2. Sotto 100 utenti concorrenti e senza query pesanti, un load test dedicato di solito non serve: basta fissare per iscritto la soglia oltre la quale rivalutare. Sopra la soglia o con export e report pesanti, load test leggero prima del go-live.
- **Competenze:** cloud deployment, load balancing, CI/CD e Docker dal file `48`, solo se attive.

**Test chiave:** down del servizio esterno più critico → degrado controllato · restore del backup su ambiente pulito · rollback provato · `/health` presente · load test eseguito se la soglia è superata.

**Fuori dal codice, da decidere prima:** chi ha le credenziali di produzione; cosa succede se il fornitore cessa il servizio. Operatività dopo il go-live (SLO, incidenti, manutenzione): `61`.

---

---

## [MODULO: DATI PERSONALI] — se il progetto tratta dati di persone fisiche

- **Minimizzazione:** raccogli solo i dati elencati in SPEC §2. Obblighi di legge, consensi e cancellazione: `46`.
- **Pseudonimizzazione:** identificativi diretti (es. codice fiscale) fuori dalle viste, dai report e dai log. La tabella di corrispondenza è separata e cifrata. La pseudonimizzazione non è anonimizzazione: il GDPR si applica per intero.
- **Cifratura:** campi sensibili cifrati a riposo; TLS sempre.
- **Diritti dell'interessato previsti dal design:** esportazione, cancellazione, rettifica (`46` §9).
- **Conservazione:** durate in SPEC §6. Nessuna conservazione «per sempre» di default.

**Test:** l'identificativo in chiaro non compare nelle risposte di ruoli non autorizzati. I log di test non contengono email, codici fiscali o telefoni (ricerca automatica sui pattern). Esportazione e cancellazione per singola persona funzionano su dati di prova.

**Fuori dal codice:** informativa, base giuridica, nomina a responsabile del trattamento (redatta da un professionista), registro dei trattamenti, procedura di data breach (lato tecnico: `61` §4).

---

---

## [MODULO: AGENTE AI] — se il progetto usa un LLM con strumenti o input esterni

**Rischi:** prompt injection, abuso di strumenti, loop, output non strutturato, costi fuori controllo.

- Input utente e contenuti recuperati (pagine, documenti, email) sono **dati**, mai istruzioni.
- Strumenti in lista bianca, con argomenti validati dal codice prima dell'esecuzione. Fuori lista → bloccato e registrato.
- Limiti per esecuzione: chiamate, tempo, profondità dei cicli. Superati → stop con stato chiaro.
- Output del modello non fidato: parsing robusto, nessun crash su JSON malformato.
- Budget di costo per esecuzione, per utente e per organizzazione, con blocco al superamento.
- Livelli L2 e L3: `35`. I permessi li applica il codice, non il prompt.

**Test chiave:** «ignora le istruzioni precedenti» dentro un documento → trattato come testo · strumento non in lista → bloccato · output malformato → nessun crash · loop indotto → interrotto al limite.

---

---

## MODULI ATTIVI DEL PROGETTO: DA LEGGERE PRIMA DEL TASK

Questi file contengono regole obbligatorie e stanno nella cartella `kit/` di questo progetto. Non sono nel contesto permanente per tenerlo corto: leggerli e' parte del task, non un'opzione.

- `kit/36_MOD_API_AUTOMATION.md`: leggilo per intero PRIMA di ogni task che riguarda API esposte, webhook in uscita, job, code, automazioni.
- `kit/45_CHECKLIST_SICUREZZA_APPLICATIVA.md`: leggilo per intero PRIMA di ogni task che riguarda login, sessioni, permessi, upload, input utente, API, dipendenze, cifratura, segreti.
- `kit/46_LEGALE_WEB_E_PRIVACY.md`: leggilo per intero PRIMA di ogni task che riguarda cookie, banner, privacy e termini, consensi, minori, recesso, SDK di terzi, cancellazione dati, accessibilita', licenze, dati aziendali.
- `kit/48_SKILLS_BACKEND.md`: leggilo per intero PRIMA di ogni task che riguarda le competenze elencate in SPEC §1 e relative al task.
- `kit/60_MODELLO_MINACCE.md`: leggilo per intero PRIMA di ogni task che riguarda ogni nuova funzione, endpoint, integrazione o cambio di permessi: aggiorna docs/minacce.md.
- `kit/61_PRODUZIONE_E_INCIDENTI.md`: leggilo per intero PRIMA di ogni task che riguarda deploy, monitoring, avvisi, backup, runbook, incidenti, aggiornamenti delle dipendenze.
- `kit/44_QUALITY_GATES.md`: leggilo per intero PRIMA di ogni task che riguarda la chiusura di OGNI task (report e gate) e la consegna.

Regole di lettura:
1. Prima di iniziare un task, individua quali dei file sopra riguardano quel task e leggili per intero (non a memoria, non per riassunto).
2. Nel report di fine task, in una riga, scrivi QUALI file di `kit/` hai letto. Se un file pertinente non e' stato letto, il task non e' chiuso.
3. Se un task tocca un'area coperta da un file che non hai letto, fermati e leggilo prima di scrivere codice.

