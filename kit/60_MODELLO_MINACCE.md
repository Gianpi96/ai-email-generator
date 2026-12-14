# MODELLO DELLE MINACCE — prima del codice [v3.1]

> Si attiva in automatico con il profilo FULL, oppure con `--threat-model`. Si scrive una volta dopo la SPEC confermata e prima del setup. Si aggiorna quando cambia il perimetro (`02` §7.3).
> Risultato: il file `docs/minacce.md` nel repository, una o due pagine. Ogni minaccia accettata ha un test o un motivo scritto.
> Non serve un esperto per scriverlo: servono le quattro domande del §1, fatte sul sistema reale e non su un sistema generico.

## 1. Le quattro domande
1. **Cosa stiamo costruendo?** Il diagramma del §2.
2. **Cosa può andare storto?** Le minacce del §3, una per riga.
3. **Cosa facciamo?** Una contromisura per ogni minaccia: un controllo nel codice con il suo test, oppure un rischio accettato per iscritto.
4. **Abbiamo fatto un buon lavoro?** La verifica del §5, alla consegna.

## 2. Il sistema in una pagina
- **Asset:** cosa vale la pena rubare, alterare o bloccare. Dati personali (quali), denaro, credenziali, chiavi API, segreti di terzi, disponibilità del servizio, reputazione dei dati (un KPI falsificato è un asset compromesso).
- **Attori:** chi usa il sistema e chi può attaccarlo. Visitatore anonimo, utente registrato, utente di un altro tenant, amministratore, servizio esterno, agente AI, persona con accesso al server, dipendenza compromessa.
- **Confini di fiducia:** dove i dati passano da una zona all'altra. Browser → server, server → database, server → API di terzi, webhook in ingresso, documenti letti da un agente, pannello di amministrazione, pipeline CI/CD.
- **Diagramma:** un riquadro per componente, una freccia per flusso di dati, una linea tratteggiata per ogni confine di fiducia. Mermaid nel file va bene:

```mermaid
flowchart LR
  U[Browser utente] -- HTTPS --> A[App]
  A -- SQL/TLS --> D[(Database)]
  A -- HTTPS --> P[Provider esterno]
  P -- webhook firmato --> A
```

## 3. Cosa può andare storto (STRIDE)
Per ogni confine di fiducia e ogni asset, passa le sei categorie. Scrivi solo le minacce plausibili per QUESTO sistema.

| Categoria | Domanda | Esempi tipici | Contromisure di riferimento |
|---|---|---|---|
| **S**poofing | Qualcuno può fingersi un altro? | login rubato, webhook falso, token riusato | `45` §1-2, firma dei webhook (`34`, `36`) |
| **T**ampering | Qualcuno può alterare dati o richieste? | prezzo modificato dal client, ID cambiato nell'URL, file sostituito | `00` §3, `45` §3, validazione lato server |
| **R**epudiation | Un'azione può essere negata dopo? | rimborso contestato, azione admin senza traccia | log degli eventi di sicurezza `45` §6, registro azioni agente `35` |
| **I**nformation disclosure | Dati possono finire a chi non deve? | IDOR, stacktrace, log con dati personali, backup in chiaro, prompt injection che esfiltra | `45` §3-4-6, `46`, `35` |
| **D**enial of service | Il servizio può essere bloccato o reso costoso? | brute force, upload enormi, query senza limite, loop dell'agente, fattura cloud gonfiata | rate limit `00` §3, limiti di `35` §6, budget di spesa `48` F |
| **E**levation of privilege | Un utente può ottenere più permessi? | ruolo nel body della richiesta, admin raggiungibile via URL, SSRF verso i metadati cloud | `45` §3-5, autorizzazione per risorsa |

Aggiungi sempre le minacce della supply chain: dipendenza compromessa, azione CI di terzi non bloccata a una versione, segreto della pipeline con troppi permessi.

## 4. Formato del registro (`docs/minacce.md`)

```
| ID | Minaccia | Asset | Confine | Probabilità | Impatto | Contromisura | Test o motivo | Stato |
|----|----------|-------|---------|-------------|---------|--------------|---------------|-------|
| M1 | Utente A legge le fatture di B cambiando l'ID | dati fatturazione | browser → API | alta | alto | controllo di proprietà per risorsa | test_idor_fatture | ATTIVA |
| M2 | Webhook di pagamento falsificato | denaro | provider → app | media | alto | verifica firma + idempotenza | test_webhook_firma | ATTIVA |
| M3 | DoS con upload da 2 GB | disponibilità | browser → app | media | medio | limite 10 MB prima del caricamento | test_upload_limite | ATTIVA |
| M4 | Furto del portatile dello sviluppatore | segreti | sviluppo | bassa | alto | nessun segreto di produzione in locale, MFA | motivo: procedura in 61 §5 | ACCETTATA da [nome], [data] |
```

- **Probabilità e impatto:** bassa, media, alta. Niente punteggi decimali: danno un'illusione di precisione.
- **Stato:** ATTIVA (contromisura implementata e testata), DA FARE (con task in `TASKS.md`), ACCETTATA (rischio accettato per iscritto, con nome e data). Una riga senza stato è una dimenticanza.
- **Alto impatto + alta probabilità** non si accetta: si mitiga o si toglie la funzione.

## 5. Uso nel lavoro
- Ogni minaccia DA FARE diventa un task o una voce di DoD di un task esistente. I test di abuso di `00` §6 vengono da qui.
- Il report di fine task cita le minacce chiuse dal task (es. «chiude M1, M3»).
- **Alla consegna:** ogni riga è ATTIVA con test verde oppure ACCETTATA per iscritto. Nessuna DA FARE. Lo conferma una persona in `vibe.delivery.json` (`threat_model_reviewed_by`).
- **Revisione:** a ogni cambio di perimetro, a ogni incidente (`61` §4) e almeno una volta l'anno.

## 6. Agente AI (se attivo)
Aggiungi sempre, con test dedicati (`35`): prompt injection da documenti e pagine esterne, strumenti usati fuori scopo, esfiltrazione tramite URL o email generati dall'agente, loop e costi fuori controllo, azioni irreversibili senza approvazione.

**Limite:** il modello delle minacce trova i rischi che qualcuno immagina. Non sostituisce un penetration test indipendente per pagamenti, dati sensibili o grandi volumi (`45` §8).
