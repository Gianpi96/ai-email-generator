# COMPETENZE BACKEND — skill richieste [v3.0]

> Si attiva con il router (ogni tipo con backend) o con `--backend`. La SPEC §1 dichiara quali competenze sono attive e perché.
> Il task che le tocca le cita. Le competenze non dichiarate restano fuori: nessuna tecnologia entra «per sicurezza» senza una riga di motivo.

**Regola generale: boring first.** Scegli lo strumento più semplice che soddisfa la SPEC. Ogni tecnologia nuova richiede una riga di motivo in SPEC §1.
Se non c'è un volume, un requisito o una scala che la richiede, non serve.

---

## A. Linguaggi

### Python — se il backend è Python
- Versione fissata (es. 3.12), ambiente virtuale, dipendenze con lockfile (uv, pip-tools o poetry).
- Type hints; lint (ruff); typecheck (mypy) in profilo FULL.
- Eccezioni specifiche. Nessun `except:` nudo. Niente stato globale mutabile.
- `async` solo dove l'I/O lo richiede; nessuna chiamata bloccante dentro un event loop.

### Java — se il backend è Java
- JDK LTS fissato (17 o 21); build con Maven o Gradle e versioni bloccate.
- Config da variabili d'ambiente, con profili per ambiente. Con Spring Boot: validazione con Bean Validation.
- `Optional` solo come valore di ritorno. Nessun `null` esposto dalle API.
- Test con JUnit 5 e Testcontainers per un database reale.

### Node.js e Git — se il backend è Node o per il controllo di versione
- Node LTS fissato (campo `engines`); lockfile committato; `npm ci` in CI.
- TypeScript in modalità strict, se il progetto lo usa.
- Git: un branch per task, commit piccoli con messaggi chiari, protezione del branch principale con CI verde obbligatoria.
- `.gitignore` con `.env`, build, dipendenze. Nessun file binario o segreto nel repository.

---

## B. API e protocolli

### REST API — se espone HTTP
- Risorse al plurale. Metodi con semantica corretta: GET senza effetti, PUT e DELETE idempotenti.
- Codici corretti: 201 per la creazione, 204 senza corpo, 400, 401, 403, 404, 409, 422, 429.
- Contratto OpenAPI nel repository, testato. Versionamento dichiarato (`36` §1).
- Paginazione a cursore; filtri e ordinamenti in lista bianca; errori in un formato unico (es. problem details, RFC 9457).

### HTTP — sempre se c'è HTTP
- HTTPS obbligatorio, HSTS, redirect da HTTP.
- `Cache-Control` ed `ETag` dove hanno senso. Risposte personali con `private` o `no-store`.
- Timeout su client e server. Limiti di dimensione del corpo. Gestione di 429 e `Retry-After`.
- `Idempotency-Key` su ogni richiesta che crea o muove denaro (`36` §3).

### WebSocket — solo se la SPEC richiede comunicazione bidirezionale in tempo reale
- Autenticazione al momento dell'handshake, con rinnovo. Autorizzazione per canale o stanza, non solo per connessione.
- Heartbeat, riconnessione con backoff, limiti di messaggi e di dimensione.
- I messaggi si validano come un input HTTP. Nessun broadcast di dati di altri tenant.
- Più istanze: lo stato di sessione sta fuori dal processo (Redis o database).
- Se bastano polling o Server-Sent Events, preferiscili.

---

## C. Dati

### PostgreSQL — se è il database
- Migrazioni versionate. Vincoli nel database (NOT NULL, UNIQUE, CHECK, foreign key), non solo nel codice.
- Transazioni per le operazioni su più tabelle. Per gli invarianti (es. giacenza non negativa): `UPDATE` condizionale o `SELECT ... FOR UPDATE`, scelta motivata.
- Indici sulle colonne di filtro e di join; verifica con `EXPLAIN` su volumi realistici.
- Ruoli separati: applicazione, migrazioni, sola lettura. Connessioni con TLS. Pool dimensionato.
- Backup e restore provati prima del go-live.

### Redis — solo per cache, sessioni, rate limit, code leggere o lock
- Ogni chiave ha un TTL e un namespace (per tenant, dove serve).
- Non è mai la fonte di verità: se Redis cade, l'app degrada, non perde dati.
- Accesso con password o ACL, rete privata, TLS se disponibile.
- Lock distribuiti solo con motivo scritto, con scadenza e token. Preferisci un vincolo nel database.

### Database design — sempre se c'è un database
- Normalizzazione di base (terza forma normale), salvo deroga motivata per prestazioni.
- Chiavi: surrogate (UUID o bigint) più vincoli naturali dove servono. Per le risorse sensibili non esporre ID sequenziali.
- Stati come enum o tabella con transizioni ammesse, mai stringhe libere.
- Denaro in interi (centesimi) con valuta esplicita (`34` §7).
- Ogni tabella con dati utente: `created_at` e `updated_at`. Cancellazione secondo SPEC §6 e `46` §9.

---

## D. Sicurezza e identità

### Authentication — sempre se ci sono utenti
- Password con argon2id o bcrypt. Mai algoritmi veloci. Limite di tentativi. Reset monouso e a scadenza breve.
- Sessioni: cookie `HttpOnly`, `Secure`, `SameSite`, invalidati lato server al logout. Oppure token a breve durata con refresh ruotato e revocabile.
- Login con terzi (OAuth, OIDC): libreria consolidata; verifica di `state`, `nonce`, audience e firma.
- JWT: algoritmo fissato lato server, scadenza breve, nessun dato sensibile nel payload, revoca prevista.
- MFA per gli amministratori. Nessun messaggio che riveli se un account esiste.

### Security — sempre (dettagli in `45`)
- Principi: input non fidato, output escapato, privilegio minimo, segreti fuori dal codice.
- Riferimento per la revisione: OWASP Top 10 e ASVS.
- Scan delle dipendenze, scan statico e scan dei segreti, anche sulla cronologia git, prima di ogni consegna.

---

## E. Qualità e rilascio

### Testing — sempre
- Piramide: molti unit test, integrazione con database reale (Testcontainers o equivalente), pochi E2E sui flussi critici.
- Test di abuso e di autorizzazione (`00` §6) sempre inclusi.
- Dati di test generati o in fixture dedicate. Nessuna copia di produzione senza anonimizzazione (`46` §9).
- Test deterministici: orologio iniettato, nessun ordine implicito tra test.
- Coverage misurata e dichiarata se possibile. È un indicatore, non un obiettivo da gonfiare.

### Docker — se il progetto gira in container
- Immagini con base minimale e versione fissata. Build multi-stage. Utente non root.
- Nessun segreto nell'immagine (verifica con scan). `.dockerignore` presente.
- Healthcheck. Un processo per container. Configurazione da variabili d'ambiente.
- Stesso Dockerfile in CI e in produzione.

### CI/CD — sempre se c'è un deploy
- La pipeline esegue i controlli richiesti; ogni step blocca il merge o il deploy se fallisce.
- Artefatto costruito una sola volta, lo stesso in staging e in produzione.
- Staging simile alla produzione. Deploy in produzione con approvazione esplicita per quella release (`00` §1.7; `30`, INFRASTRUTTURA).
- Segreti dal secret manager della pipeline; permessi minimi per il token di pipeline.
- Rollback: la versione precedente è identificabile e rilanciabile.

---

## F. Infrastruttura e scala

### Cloud deployment — se c'è un hosting
- Piattaforma scelta e motivata in SPEC §11: costo, dipendenza dal fornitore, residenza dei dati, supporto.
- Con più di un ambiente, l'infrastruttura è descritta come codice (Terraform, OpenTofu o file del provider).
- Regione coerente con i dati personali dichiarati nella privacy policy (`46` §1), e verificata per i trasferimenti extra-UE.
- Backup gestiti con restore provato. Monitoring e alert su uptime ed errori 5xx.
- Budget di spesa e alert di costo configurati sul provider.

### Load balancing — se ci sono più istanze o la soglia di SPEC §11 è superata
- Health check che verifica le dipendenze essenziali, non solo che il processo sia vivo.
- Niente sticky session: la sessione sta fuori dal processo (database, Redis) oppure è un token.
- Timeout coerenti tra load balancer, applicazione e database. Drain prima dello spegnimento.
- Load test alla soglia di SPEC §11 prima del go-live.

---

## G. Architettura distribuita

### Kafka — solo con motivo scritto: volume alto, più consumer indipendenti, bisogno di replay
- Prima di Kafka, valuta lo scenario più semplice: una coda gestita del provider, oppure una tabella outbox nel database.
- Eventi versionati con contratto o schema registry. Consumer idempotenti. Ordine garantito solo per chiave di partizione.
- Dead-letter topic, monitoraggio del lag, retention dichiarata.
- Transactional outbox per la coerenza tra database ed evento.

### Microservices — solo se la SPEC giustifica la separazione (team multipli, deploy indipendenti, scale diverse)
- Default: monolite modulare con confini chiari. Si divide quando un confine reale lo richiede.
- Ogni servizio ha il proprio database. Nessun database condiviso tra servizi.
- Contratti tra servizi con versionamento, timeout e circuit breaker.
- Osservabilità obbligatoria: trace id che attraversa tutti i servizi.

### Distributed systems — se più nodi o servizi comunicano
- Si assumono errori di rete: timeout, retry con backoff e jitter, idempotenza su ogni retry.
- Si dichiara la garanzia di consistenza richiesta (forte nel database locale, eventuale tra servizi) e il motivo.
- Transazioni tra servizi con saga o compensazioni. Mai assumere «tutto o niente» senza un meccanismo.
- Ordinamento degli eventi con versioni o sequenze, non con l'orologio locale.
- In staging: fault injection leggera sulle dipendenze.

### System architecture — sempre, prima della prima riga di codice
- Documento breve `docs/architettura.md` (1-2 pagine): componenti, flussi principali, dati, confini di fiducia, scelte e alternative scartate.
- Diagramma dei flussi principali, in testo o Mermaid.
- Decisioni come ADR: una voce per decisione, con data e motivo.
- Ogni componente nuovo aggiorna il documento.

---

## H. Come si sceglie (esempi)

| Progetto | Competenze tipiche |
|---|---|
| Sito con form e area riservata | Python o Node, REST, HTTP, PostgreSQL, Authentication, Security, Testing, Docker, CI/CD, Cloud deployment |
| SaaS multi-cliente con abbonamenti | come sopra, più Database design, Redis se serve il rate limit, System architecture |
| Dashboard con report | REST, PostgreSQL, Database design, Testing, Cloud deployment |
| Agente che legge e scrive dati | REST, PostgreSQL, Authentication, Security, Testing, System architecture |
| Sistema con molti servizi e volumi alti | competenze della riga sopra più Kafka, Microservices, Distributed systems, Load balancing: solo con motivo scritto in SPEC §1 |
