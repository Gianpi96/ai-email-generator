# PRODUZIONE E INCIDENTI — dopo il go-live [v3.1]

> Si attiva in automatico con il modulo INFRASTRUTTURA (il software resta acceso dopo la consegna), oppure con `--ops`.
> `30` INFRASTRUTTURA dice come si mette in produzione. Questo file dice come ci si resta: obiettivi misurati, avvisi, incidenti, aggiornamenti.
> Risultato nel repository: `docs/slo.md`, `docs/runbook.md`, `docs/postmortem/`, `.github/dependabot.yml` (o Renovate).

## 1. Obiettivi di servizio (SLO) — `docs/slo.md`
Pochi numeri, misurati davvero, scritti prima del go-live.

| Indicatore (SLI) | Come si misura | Obiettivo (SLO) | Esempio di partenza |
|---|---|---|---|
| Disponibilità | controllo esterno su `/health` ogni minuto | % di controlli riusciti su 30 giorni | 99,5% (circa 3,6 h di fermo al mese) |
| Latenza | p95 del tempo di risposta delle richieste principali | sotto la soglia di SPEC §11 | p95 < 500 ms |
| Errori | % di risposte 5xx sul totale | sotto la soglia | < 0,5% |
| Ripristino (RTO) | tempo da «giù» a «su», misurato nelle prove | massimo dichiarato | 4 h |
| Perdita dati (RPO) | intervallo tra due backup | massimo dichiarato | 24 h |

- Gli obiettivi si scelgono in base all'uso reale, non al massimo possibile. 99,99% richiede un'architettura che un piccolo progetto non ha: non scriverlo.
- **RTO e RPO** si provano con un restore reale (gate 16). Un RTO mai misurato è un desiderio.
- Ogni SLO ha un avviso collegato (§2). Un obiettivo senza avviso non si rispetta.

## 2. Osservabilità e avvisi
- **Tre fonti minime:** controllo di raggiungibilità esterno; error tracking delle eccezioni non gestite (Sentry o equivalente, con dati personali filtrati); log strutturati con un ID di richiesta che li collega.
- **`/health`** controlla le dipendenze essenziali (database, servizi critici) e risponde in pochi millisecondi. Nessun dato interno nella risposta.
- **Avvisi che svegliano una persona** solo per ciò che richiede un'azione subito: servizio giù, errori 5xx sopra soglia, backup non riuscito, certificato TLS in scadenza entro 14 giorni, disco sopra l'85%, spesa cloud o AI oltre il tetto.
- Tutto il resto va in un riepilogo giornaliero o settimanale. Un avviso che suona e si ignora è peggio di nessun avviso.
- **Ogni avviso ha una riga nel runbook** (§3): cosa significa e cosa fare per primo.
- **Test:** spegni il database di staging → l'avviso arriva al canale giusto entro il tempo dichiarato.

## 3. Runbook — `docs/runbook.md`
Scritto per chi lo apre alle 3 di notte, stanco, senza aver scritto il codice.

```
# Runbook — [nome progetto]
Contatti: [chi è reperibile, come raggiungerlo, chi ha le credenziali di produzione e dove sono]
Accessi: [console hosting, database, DNS, provider esterni: link, non password]
Stato dei servizi esterni: [link alle pagine di stato dei fornitori]

## Comandi base
- Versione in produzione: [comando]
- Log degli ultimi 15 minuti: [comando]
- Rollback alla versione precedente: [comando, provato il gg/mm/aaaa]
- Modalità manutenzione on/off: [comando]
- Restore del backup: [procedura, provata il gg/mm/aaaa, durata misurata]

## Scenari
### Il sito non risponde
1. Controlla la pagina di stato dell'hosting. 2. `/health`: quale dipendenza è giù? 3. Ultimo deploy nelle ultime 2 ore? → rollback. 4. ...
### Errori 5xx in aumento
### Database pieno o lento
### Un servizio esterno è giù (pagamenti, email, AI)
### Segreto esposto (chiave in un commit, in un log, in uno screenshot)
1. Revoca SUBITO la chiave dal pannello del fornitore. 2. Generane una nuova e aggiorna il secret manager. 3. Rideploy. 4. Controlla nei log del fornitore l'uso della chiave dal momento dell'esposizione. 5. Rimuovere il commit dalla cronologia NON basta: la chiave è da considerarsi compromessa.
### Sospetto accesso non autorizzato ai dati
### Certificato TLS scaduto
```

- Ogni procedura del runbook è stata eseguita almeno una volta in staging. Una procedura mai provata va marcata «NON PROVATA».
- Il runbook sta nel repository ed è versionato con il codice.

## 4. Gestione di un incidente
**Gravità**
- **SEV1:** servizio giù per tutti, dati persi o esposti, denaro mosso in modo errato. Si agisce subito.
- **SEV2:** funzione principale degradata o rotta per una parte degli utenti. Si agisce in giornata.
- **SEV3:** difetto con aggiramento possibile. Si pianifica.

**Sequenza**
1. **Riconosci e annota l'ora.** Apri un file `docs/postmortem/AAAA-MM-GG-titolo.md` e scrivi la cronologia mentre succede.
2. **Contieni prima di capire.** Rollback, modalità manutenzione, disattivazione della funzione (feature flag) o revoca della chiave. La causa si cerca dopo.
3. **Comunica.** Una persona aggiorna chi usa il sistema: cosa non funziona, cosa fare intanto, quando il prossimo aggiornamento. Fatti, non ipotesi.
4. **Ripristina e verifica** con gli stessi controlli dello smoke test (gate 12).
5. **Dati personali coinvolti** (accesso, perdita, alterazione): avvisa subito chi decide per il titolare del trattamento. Il GDPR prevede 72 ore dalla scoperta per la notifica all'autorità, quando dovuta (`46`). Conserva log e prove: non cancellare nulla.
6. **Post-mortem** entro 5 giorni lavorativi (§5).

**Regola per l'AI:** durante un incidente l'AI propone, una persona esegue. Nessun comando in produzione in autonomia (`00` §1.7), nemmeno «per fare prima».

## 5. Post-mortem — senza colpe
```
# Post-mortem — [titolo] ([data])
Gravità: SEV[1-3] · Durata: [da hh:mm a hh:mm] · Utenti coinvolti: [stima] · Dati coinvolti: [sì/no, quali]
## Cronologia (orari)
## Impatto
## Causa radice (chiedi «perché?» finché arrivi a un processo, non a una persona)
## Cosa ha funzionato / cosa no (rilevazione, avvisi, runbook, rollback)
## Azioni (ognuna con responsabile e data, e un test che impedisce il ritorno del problema)
```
- Si cerca il processo che ha permesso l'errore, non il colpevole.
- Ogni azione diventa un task con test di regressione. La lezione va in `LEZIONI.md` e, se serve, in una regola del kit.
- Se l'incidente rivela una minaccia nuova, aggiorna `docs/minacce.md` (`60`).

## 6. Manutenzione continua
- **Aggiornamenti delle dipendenze automatici:** Dependabot o Renovate attivi dal primo giorno (`reference/ci/dependabot.yml`). Le PR di aggiornamento passano dagli stessi gate di qualsiasi altra modifica.
- **Ritmo:** vulnerabilità critiche e alte entro 7 giorni; aggiornamenti minori ogni mese; versioni major del linguaggio e del framework pianificate prima della fine del supporto (annota le date in `docs/slo.md`).
- **Scan dinamico** (gate 20, `reference/ci/zap-baseline.yml`) a ogni rilascio e almeno una volta al mese sull'ambiente di staging.
- **Controlli periodici** (calendario in `docs/runbook.md`):
  - mensile: restore di prova del backup, lettura degli avvisi ignorati, spesa del provider;
  - trimestrale: revoca degli accessi non più necessari, rotazione delle chiavi dove prevista, rilettura del runbook;
  - annuale: revisione del modello delle minacce (`60`), prova completa di disaster recovery.
- **Dismissione:** quando un servizio si spegne, si cancellano dati, backup, chiavi e DNS secondo SPEC §6. Un servizio dimenticato acceso è una superficie d'attacco.

## 7. Verifica prima del go-live
- [ ] `docs/slo.md` con SLO, avvisi collegati, RTO e RPO misurati.
- [ ] `docs/runbook.md` con comandi provati e data della prova.
- [ ] Avviso di prova ricevuto sul canale giusto.
- [ ] Rollback e restore eseguiti in staging (gate 14 e 16).
- [ ] Aggiornamenti automatici delle dipendenze attivi.
- [ ] Scan dinamico eseguito, nessun risultato alto aperto (gate 20).
- [ ] Una persona lo conferma in `vibe.delivery.json` (`operations_ready_by`).

**Limite:** questo modulo è pensato per progetti piccoli e medi, con una o poche persone reperibili. Turni di reperibilità strutturati, SLA contrattuali e certificazioni (ISO 27001, SOC 2) richiedono un processo dedicato.
