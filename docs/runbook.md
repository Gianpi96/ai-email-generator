# Runbook — ai-email-generator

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
