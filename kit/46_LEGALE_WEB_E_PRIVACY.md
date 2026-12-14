# LEGALE, PRIVACY, ACCESSIBILITÀ — modulo trasversale [v3.0]

> Si attiva con il router (siti, e-commerce, SaaS, dati personali) o con `--legal`. Si legge per intero prima di ogni task che tocca
> pagine pubbliche, moduli, cookie, account, pagamenti, immagini o contenuti.
> **Non è consulenza legale.** I testi finali li redige o rivede un professionista. Qui ci sono le regole di prodotto che il codice deve rispettare.
> I riferimenti normativi sono indicativi: verificali con il professionista del progetto.

## §1 — Documenti obbligatori

| Documento | Quando | Note |
|---|---|---|
| Privacy policy (informativa, artt. 13-14 GDPR) | sempre se ci sono dati personali | finalità, base giuridica, durate, destinatari, diritti, contatti |
| Cookie policy | sempre se si usano cookie o strumenti simili | elenco reale dei cookie e degli SDK, con finalità e durata |
| Termini e condizioni | sempre se c'è un account o un servizio | regole d'uso, responsabilità, proprietà dei contenuti |
| Condizioni di vendita | se si vende | prezzi, pagamento, consegna, garanzie |
| Diritto di recesso | se si vende a consumatori online | 14 giorni (D.Lgs. 21/2014); modulo di recesso; dal 19/06/2026 pulsante di recesso per i contratti online (direttiva UE 2023/2673, verifica la trasposizione italiana) |
| Dati identificativi | sempre per siti commerciali | ragione sociale, P.IVA, sede, contatti (D.Lgs. 70/2003, art. 7) |

I documenti stanno raggiungibili da ogni pagina, nel footer, e prima di ogni acquisto o registrazione. Le versioni e le date di aggiornamento sono visibili.

## §2 — Cookie e tracciamento

- **Banner con «Accetta tutto» e «Rifiuta tutto» con pari evidenza:** stesso peso visivo, stesso livello, nella prima schermata. Niente «rifiuta» nascosto in un menu.
- **Nessun cookie non tecnico prima del consenso.** Il blocco è tecnico: gli script non partono finché il consenso non c'è.
- **Consenso granulare** per categoria (statistiche, marketing, altro). Revocarlo deve essere facile quanto darlo.
- **Lo scroll o la chiusura del banner non valgono come consenso.**
- **Cookie wall vietato** per contenuti non essenziali: non si blocca una pagina perché l'utente rifiuta il tracciamento (linee guida cookie del Garante, 2021).
- Il consenso è registrato (data, versione dell'informativa, scelta) come prova.

## §3 — Consensi e minori

- **Nessuna casella pre-spuntata**, mai. Il consenso è attivo solo con un'azione esplicita.
- **Consensi separati per finalità:** il servizio richiesto non può essere condizionato al consenso al marketing.
- **Newsletter:** doppio consenso (conferma via email) consigliato.
- **Under 14:** in Italia il consenso ai servizi della società dell'informazione lo dà chi esercita la responsabilità genitoriale (art. 8 GDPR e art. 2-quinquies del Codice privacy). Se il servizio è aperto a minori: verifica dell'età proporzionata, nessun profilo né tracciamento per under 14 senza quel consenso, informativa in linguaggio semplice.
- Se il target include minori, la SPEC lo dichiara e il professionista lo valuta prima di costruire.

## §4 — Zero dati inutili

- Ogni campo di ogni form ha uno scopo scritto in SPEC §2. Senza scopo, il campo non esiste.
- Niente dati «per il futuro». Niente data di nascita se serve solo l'età minima.
- Log e IP: conservazione breve e dichiarata; niente IP nei log di analytics se non serve.
- Upload: niente metadati EXIF con posizione, salvo esigenza dichiarata.

## §5 — SDK e script di terze parti

Prima di costruire, fai l'inventario di ogni script, pixel, SDK e font remoto: analytics, pubblicità, chat, video embed, mappe, CDN, font, pagamenti.
Per ciascuno, in SPEC §18 o in un file `docs/terze-parti.md`:

- finalità, dati inviati, paese di destinazione;
- contratto di trattamento (DPA) firmato, dove previsto;
- se non è tecnico: caricato solo dopo il consenso;
- elencato nella cookie policy.

Preferisci il self-hosting dei font e delle librerie. Caricare font da CDN di terzi senza consenso è stato ritenuto illecito in Germania: vale la cautela.

## §6 — Dark pattern, costi nascosti, prezzi

- **Niente pre-selezione** di opzioni a pagamento, assicurazioni o abbonamenti.
- **Niente urgenza falsa:** timer, «solo 2 rimasti», «offerta che scade» solo se veri e verificabili.
- **Prezzo finale visibile prima del pagamento:** IVA, spedizione, commissioni, costi di servizio. Nessun costo che compare solo all'ultimo passo.
- **Abbonamento:** prova gratuita con avviso chiaro prima dell'addebito; cancellazione semplice quanto l'iscrizione, dalla stessa area.
- **Niente conferme invertite** («No, non voglio risparmiare» come pulsante per rifiutare) e nessun pulsante ambiguo.
- **Niente ostacoli artificiali** alla cancellazione dell'account o alla richiesta di dati (vedi §9).

## §7 — Promesse, recensioni, pubblicità

- **Recensioni solo reali e verificabili.** Niente recensioni inventate, scritte da chi non ha comprato, o incentivate senza dichiararlo (direttiva UE 2019/2161).
- **Ogni claim ha una prova:** dati, certificazioni, fonti citate. «Il più venduto», «il migliore», «100% sicuro» solo con fonte.
- **Statistiche:** nessun numero inventato o arrotondato a piacere. Un numero senza fonte non va in pagina.
- **Pubblicità e affiliazione:** dichiarate in modo chiaro, vicino al contenuto.
- L'AI non scrive recensioni, testimonianze o numeri per riempire la pagina: usa segnaposto dichiarati come tali, da sostituire con dati veri.

## §8 — Accessibilità

Obiettivo: WCAG 2.2 livello AA. Per e-commerce e servizi rientranti nell'ambito della direttiva UE 2019/882 (recepita con il D.Lgs. 82/2022), applicabile dal 28/06/2025, lo standard è obbligatorio: verifica con il professionista.

- **Alt text:** ogni immagine informativa ha un testo alternativo che descrive la funzione o il contenuto. Le immagini puramente decorative hanno `alt=""`. Le immagini di prodotto descrivono il prodotto, non l'impressione.
- **Contrasto:** testo normale almeno 4,5:1; testo grande e componenti dell'interfaccia almeno 3:1.
- **Navigazione da tastiera:** tutto raggiungibile e utilizzabile con Tab, Invio e Esc; nessuna trappola di focus; focus sempre visibile; ordine logico.
- **Form:** etichette collegate ai campi; errori annunciati e descritti in testo, non solo in colore.
- **Video:** sottotitoli; audio con trascrizione se è contenuto informativo.
- **Motion:** rispetta `prefers-reduced-motion`; niente lampeggi.
- **Dichiarazione di accessibilità** pubblicata se il progetto ricade negli obblighi; per la pubblica amministrazione è obbligatoria.

## §9 — Diritti dell'interessato e cancellazione dei dati

- **Procedura scritta per accesso, rettifica, cancellazione, portabilità, opposizione.** Risposta entro un mese (art. 12 GDPR).
- **Esportazione:** i dati di una persona si esportano in formato leggibile (JSON o CSV).
- **Cancellazione:** rimuove i dati dal database, dai file, dalle copie di ricerca e dagli SDK collegati; i backup si cancellano alla scadenza della loro rotazione, dichiarata in SPEC §6 e nella privacy policy.
- **Conservazione:** ogni categoria di dato ha una durata; dopo la scadenza, cancellazione o anonimizzazione automatica (job verificato).
- **Conservazione per obbligo di legge** (es. fatture): dichiarata e limitata a ciò che la legge richiede.
- **Account:** la cancellazione dell'account è disponibile dall'interfaccia, senza doverla chiedere per email.

## §10 — Licenze di font, immagini, loghi

- **Registro delle licenze** in `docs/licenze.md`: asset, fonte, licenza, uso commerciale sì/no, obbligo di attribuzione, data di acquisto o download.
- **Font:** licenza che consente il web e l'uso commerciale; per il self-hosting verifica che la licenza lo permetta.
- **Immagini:** solo da fonti con licenza esplicita (acquisto, CC0, CC-BY con attribuzione). Niente immagini trovate con una ricerca generica.
- **Immagini generate con AI:** verifica i termini dello strumento sull'uso commerciale.
- **Persone riconoscibili:** foto solo con liberatoria scritta.
- **Loghi e marchi di terzi:** solo con permesso scritto o per riferimento consentito dalla legge.
- L'AI non scarica né incorpora immagini o font da siti di terzi senza verificare la licenza.

## §11 — Dati aziendali e P.IVA

- I dati identificativi (ragione sociale, P.IVA, sede, contatti, eventuale REA) stanno nel footer e nella pagina contatti, e coincidono con la SPEC.
- Un sito professionale o commerciale senza questi dati non è pronto alla consegna.
- Fatturazione e documenti fiscali restano fuori dal codice, come da `34` §10 e `33` §6.

## §12 — Link e visibilità

- Privacy, cookie, termini, recesso e contatti sono linkati in footer su **ogni** pagina, e in ogni punto di raccolta dati (form, registrazione, checkout).
- Link alle policy nelle descrizioni dei prodotti, nelle schede degli store o negli annunci, quando la piattaforma o la normativa lo richiedono. La SPEC elenca dove.
- I link devono funzionare: un link rotto alla privacy policy è un difetto di conformità.

## §13 — Test di conformità

Automatizzabili, da inserire nei test:

- Alla prima visita, senza interazione, nessuna richiesta a terze parti tranne quelle dichiarate tecniche (ispezione della rete nel test E2E).
- Banner: «Rifiuta» presente, stesso peso visivo di «Accetta»; nessun cookie non tecnico impostato dopo il rifiuto.
- Nessuna casella preselezionata nei form (test sul markup).
- Registrazione e checkout: campi obbligatori solo quelli dichiarati in SPEC.
- Link a privacy, cookie, termini e recesso presenti e non rotti su tutte le pagine.
- Immagini senza `alt` → test fallito (`alt=""` ammesso se decorativa).
- Contrasto e focus: scan automatico (axe) senza errori gravi; navigazione completa da tastiera provata a mano.
- Cancellazione account: i dati di prova spariscono dal database e dagli export.
- Richiesta di esportazione: produce un file leggibile con i dati della persona.
- Età: sotto la soglia dichiarata, il consenso dei genitori è richiesto prima della registrazione.

## §14 — Collaudo umano e fuori dal kit

Sempre umano: revisione dei testi legali da parte di un professionista; verifica del prezzo finale e del recesso con un acquisto di prova; controllo delle recensioni e dei claim; giudizio sulle licenze degli asset; registro dei trattamenti e procedura di data breach (fuori dal codice).
