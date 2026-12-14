# INTAKE — intake del progetto ai-email-generator

> Bozza generata da vibe.py. Compila ogni sezione con il cliente; i blocchi [tra parentesi quadre] sono segnaposto.

```
ROUTING (confermato da: TEST kit v3.1 (Claude), il 2026-12-14)
Profili:        [API-AUTOMATION / AI-AGENT]
Moduli rischio: [INFRASTRUTTURA / DATI PERSONALI / AGENTE AI]
Livello agente: [L1]
File da caricare nel CLAUDE.md: [01_REGOLE_MODIFICA.md, 30_MODULI_CONDIZIONALI.md (solo sezioni: INFRASTRUTTURA, DATI PERSONALI, AGENTE AI), 36_MOD_API_AUTOMATION.md, 45_CHECKLIST_SICUREZZA_APPLICATIVA.md, 46_LEGALE_WEB_E_PRIVACY.md, 48_SKILLS_BACKEND.md, 60_MODELLO_MINACCE.md, 61_PRODUZIONE_E_INCIDENTI.md, 44_QUALITY_GATES.md]
Profilo:        FULL — motivo: da confermare (criteri 00 §2)
Escluso volutamente: [prova dei workflow del kit: nessuna modifica all'app]
```

---

# INTAKE MODIFICA — scheda dell'intervento [TEMPLATE]

> Equivalente della SPEC per il codice esistente. Diventa `INTAKE.md`. Le sezioni 3 e 4 sono quelle che salvano il progetto.
> Fai confermare al cliente §2 e §3 prima di toccare il codice: «La modifica è questa, tutto il resto resta com'è: confermi?»

## §0 — Identità
- **Progetto / repo:**
- **Tipo:** bug fix · nuova feature su base esistente · refactor mirato · aggiornamento
- **Chi ha scritto il codice:** io · altro sviluppatore · non si sa (cambia quanta prudenza serve)
- **Moduli pertinenti all'area toccata:**
- **Urgenza e vincoli:** produzione ferma? scadenza? finestra di manutenzione?

## §1 — Stato del codice
- **Stack e versioni:**
- **Come si avvia e si testa (comandi esatti):**
- **Baseline:** compila? i test passano? [sì / no / non so → prima verifica]
- **Ambiente disponibile:** locale, prova, oppure si lavora alla cieca (in quel caso il rischio va detto al cliente)
- **Produzione attiva?** Utenti e dati reali ora? Backup recente e verificato?

## §2 — La modifica
- **Cosa deve cambiare, esattamente:** comportamento atteso dopo, verificabile.
- **[Bug] Come si riproduce:** passi, input, errore, frequenza.
- **Dove:** file o moduli coinvolti, oppure «da individuare».
- **Perché:** il motivo del cliente. A volte rivela che la richiesta giusta è un'altra.

## §3 — Cosa NON deve cambiare
- **Comportamenti da preservare:** elenco esplicito delle funzioni vicine.
- **Contratti intoccabili:** API usate da altri, formati di export, integrazioni, URL.
- **Dati esistenti:** devono sopravvivere identici? Servono migrazioni?
- **Compatibilità:** browser, dispositivi, client da continuare a supportare.

## §4 — Mappa dei rischi
- **Chi dipende dalla zona toccata:** chiamanti, moduli, job, altri sistemi.
- **Danno peggiore possibile:** perdita dati, pagamenti doppi, blocco operativo.
- **Rollback:** come si torna indietro (revert, backup, feature flag). Scritto, non ipotizzato.
- **Test esistenti sull'area:** ci sono? Se no, serviranno test di caratterizzazione.

## §5 — Fuori scope
Ciò che il cliente potrebbe aspettarsi ma non è incluso. Es.: «sistemo il calcolo, NON riscrivo il modulo report».

## §6 — Domande aperte
- [ ] Cosa manca per procedere in sicurezza.

---

## APPENDICE — Domande per il cliente
1. Fammi vedere il problema mentre succede (o screenshot, video, errore esatto).
2. Da quando succede? È cambiato qualcosa in quel periodo?
3. Succede sempre o a volte? Solo a te o a tutti?
4. Cosa deve continuare a funzionare esattamente come oggi?
5. Chi altro usa questo sistema o questo dato?
6. Esiste un backup recente? Chi lo gestisce? Se la risposta è «non so», il backup è il primo passo, prima della modifica.
7. Posso avere un ambiente di prova? Se si lavora sul sistema vero: backup verificato, finestra concordata e rollback scritto, sempre.
