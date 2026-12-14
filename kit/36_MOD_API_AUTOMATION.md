# PROFILO: API E AUTOMAZIONI [v3.0]

> Per API pubbliche o usate da terzi, backend di integrazione, job, code e webhook. Si aggiunge al CORE, a `45` e, se chiama servizi esterni, a INTEGRAZIONI di `30`.
> Competenze: `48` (REST, HTTP, Redis, Kafka solo se giustificati). Se i workflow li decide un modello linguistico: anche `35`.

## 1. Decisioni in SPEC
- **Chi chiama l'API:** frontend proprio, app, clienti sviluppatori, altri sistemi. Pubblica o privata.
- **Contratto:** risorse, metodi, schemi, errori. Sta in un file OpenAPI versionato nel repository. Il codice lo rispetta e un test lo verifica. L'AI non inventa campi.
- **Versionamento:** come si cambia senza rompere i client; periodo di deprecazione dichiarato.
- **Autenticazione:** chiavi o token a breve durata; per ogni chiave, scopo, permessi, scadenza e revoca.
- **Limiti:** richieste per chiave e per IP, dimensione del corpo, paginazione obbligatoria.

## 2. Sicurezza
- Autorizzazione per singola risorsa su ogni endpoint (`45` §3). Una chiave API non dà accesso ad altri tenant.
- Validazione rigorosa. Il client non imposta ruolo, tenant o prezzo (niente mass assignment).
- Errori in formato unico, senza dettagli interni. Chiavi mostrate una sola volta e conservate con hash.

## 3. Idempotenza e coerenza
- Operazioni che creano o modificano, soprattutto con denaro o effetti esterni, accettano una chiave di idempotenza: stessa chiave, stesso risultato.
- Il client può ritentare dopo un timeout senza effetti doppi.
- Paginazione a cursore. Controllo di versione (ETag o numero di versione) dove due client possono modificare la stessa risorsa.

## 4. Webhook in uscita
- Messaggi firmati, con id evento e timestamp. Tentativi con backoff limitato, coda dei morti con allarme.
- Destinatari registrati dal cliente e validati contro SSRF (`45` §5). Nessun redirect verso reti interne.
- Consegna «almeno una volta»: il ricevente gestisce i duplicati (`34` §4).

## 5. Automazioni: job, code, trigger
- Ogni job ha un proprietario, un trigger, un limite di tempo, un numero massimo di tentativi e un comportamento al fallimento.
- **Idempotente per costruzione:** rilanciare un job non duplica email, addebiti o record. Chiave naturale o registro delle esecuzioni.
- Coda dei morti oltre il limite; avviso a una persona; ripresa manuale documentata.
- Job pianificati: UTC internamente, nessuna sovrapposizione, recupero dopo un fermo.
- Backfill senza duplicati. Segreti nel secret manager. Interruttore per sospendere tutte le automazioni senza deploy.

## 6. Osservabilità
- Ogni richiesta ed esecuzione ha un identificativo che collega richiesta, job ed effetti.
- Metriche minime: errori, latenza, profondità delle code, età del job più vecchio. Soglie in SPEC §11.
- Documentazione generata dal contratto, con esempi che passano i test.

## 7. Test chiave
- Ogni endpoint rispetta il contratto, anche per gli errori.
- Senza chiave → 401. Chiave di un altro tenant → 403 o 404. Permesso mancante → 403.
- Campi non ammessi (`role`, `tenant_id`, `price`) nel corpo → ignorati o rifiutati.
- Stessa chiave di idempotenza due volte → un solo effetto.
- Limite superato → 429 con tempo di attesa.
- Job rilanciato dopo un errore a metà → nessun effetto doppio. Tentativi esauriti → coda dei morti e allarme.
- Dipendenza esterna giù → il job rallenta o si ferma in modo controllato.

## 8. Collaudo umano
Lettura della documentazione da parte di chi la usa, prova con un client reale, chiavi emesse e revocate, simulazione di un fermo e della ripresa dei job.

## Limiti
Non copre: gateway complessi, streaming su larga scala, GraphQL con schemi federati, saga tra molti servizi. Sono progetti con architettura dedicata (`48`, System architecture).
