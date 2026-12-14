# CHECKLIST DI SICUREZZA APPLICATIVA [v3.1]

> Si affianca a `00` §3, che vale sempre. Qui ci sono i controlli specifici: si attivano per architettura e rischio. Una voce non attivata va motivata in SPEC («nessuna sessione: sito statico»).
> Una voce implementata va provata con un test, non solo scritta.

## 1. Account e autenticazione
- **Password:** argon2id, bcrypt o scrypt. Mai MD5 o SHA semplici. Controllo contro password note violate, se possibile.
- **Brute force:** limite per account e per IP, ritardi progressivi o blocco temporaneo, avvisi su accessi anomali.
- **Enumerazione:** login, registrazione e recupero rispondono nello stesso modo, esista o no l'account.
- **Reset:** token monouso, a scadenza breve, invalidato dopo l'uso; chiude le sessioni aperte.
- **MFA** per amministratori (e per utenti se i dati sono sensibili). Codici di recupero protetti come password.
- **Revoca:** chiavi e token revocabili e ruotabili senza fermo. Credenziali di chi lascia il progetto revocate.

*Test:* sei tentativi errati → limitati · account esistente e inesistente → risposte indistinguibili · token riusato o scaduto → rifiutato · admin senza MFA → non entra.

## 2. Sessioni, cookie, CSRF
- Cookie `HttpOnly`, `Secure`, `SameSite`. Identificativo rigenerato al login. Scadenza assoluta e per inattività. Logout che invalida lato server.
- Richieste che modificano dati: token anti-CSRF o controllo di origine, e metodi non GET. Le API con token nell'intestazione hanno una superficie diversa: dichiarala.
- Niente dati sensibili in `localStorage` se evitabile. Mai token a lunga durata negli URL.

*Test:* richiesta modificante da origine esterna senza token → rifiutata · sessione dopo logout → invalida.

## 3. Autorizzazione per risorsa
- Ogni accesso verifica proprietà o diritto **sul server, per quella risorsa**: lettura, modifica, cancellazione, esportazione, allegati, link condivisi.
- Gli ID nell'URL non sono un controllo di accesso. Il test classico: cambiare l'ID con quello di un'altra risorsa.
- Ruoli verificati a ogni richiesta, non solo al login.

*Test:* per ogni risorsa, due utenti: A non legge, modifica, cancella o esporta ciò che è di B, nemmeno chiamando direttamente l'endpoint.

## 4. Intestazioni, CSP, CORS, cifratura
- **CSP** restrittiva, introdotta prima in modalità solo segnalazione. Non sostituisce l'escaping.
- **CORS:** origini esplicite, mai `*` con credenziali, mai riflettere l'origine ricevuta senza controllo.
- `Strict-Transport-Security`, `X-Content-Type-Options`, `frame-ancestors`, `Referrer-Policy`, `Permissions-Policy`.
- Database e volumi cifrati a riposo; connessioni con TLS; campi molto sensibili cifrati a livello applicativo, con chiavi fuori dal codice e dai dati.
- **Backup cifrati** come il database, con la chiave conservata separatamente dalla copia.
- **Rotazione delle chiavi:** data o procedura scritte in SPEC §11. Chi perde la chiave perde il dato: la chiave ha una copia di recupero controllata.
- **Campi cifrati: verifica** con una query diretta sul database: i campi sensibili compaiono cifrati, mai in chiaro. Nessun gate automatico lo controlla: è un controllo di collaudo.

*Test:* intestazioni attese verificate automaticamente · origine non in lista → bloccata · campi sensibili illeggibili in una query diretta.

## 5. SSRF e richieste in uscita
Funzioni che il server esegue per conto dell'utente a partire da un URL (anteprime, importazioni, immagini remote, webhook configurabili): solo `https`, domini in lista dove possibile, IP privati e loopback bloccati, redirect ricontrollati.

*Test:* `127.0.0.1`, `169.254.169.254`, rete privata, redirect verso un indirizzo interno → rifiutati.

## 6. Dati, file, output
- **Upload:** tipo reale (magic bytes), limite prima del caricamento, file fuori dalla cartella pubblica con nomi generati, mai eseguibili. Scansione se condivisi tra utenti.
- **Segreti:** mai nel codice, nei log, nei messaggi d'errore o nel bundle del browser. Variabili obbligatorie verificate all'avvio.
- **Log:** eventi di sicurezza registrati (login falliti, cambi di permesso, azioni amministrative), senza dati personali in chiaro, non modificabili dall'app.
- **Errori:** messaggi generici all'utente, dettagli solo nei log.

## 7. Dipendenze e supply chain
- Versioni bloccate con lockfile committato. Aggiornamenti automatici con Dependabot o Renovate (`reference/ci/dependabot.yml`): critiche e alte entro 7 giorni, il resto ogni mese (`61` §6).
- Azioni CI di terzi bloccate a una versione (meglio a un commit SHA). Token della pipeline con permessi minimi (`permissions: contents: read`).
- Ogni nuova libreria: un motivo in una riga, controllo di manutenzione e licenza.
- Decisioni architetturali come ADR in `docs/decisions.md` (vedi `48`, System architecture).
- SBOM generato a ogni rilascio in FULL (es. `syft . -o cyclonedx-json`, oppure `npm sbom` / `cyclonedx-py`): sapere cosa c'è dentro serve quando esce una vulnerabilità nuova.

## 8. Attivazione
Il router (`02`) indica quali blocchi attivare. Ogni blocco è **attivo** (con test), **non applicabile** (con motivo) o **rimandato** (con data e rischio accettato per iscritto). Un blocco senza stato è una dimenticanza.

Le minacce da cui derivano questi controlli stanno in `docs/minacce.md` (`60`). Lo scan dinamico (gate 20) prova dall'esterno intestazioni, cookie ed errori di questa checklist.

**Limite:** questa checklist non è un penetration test né un audit. Per pagamenti, dati sensibili o grandi volumi, valuta una revisione esterna indipendente.
