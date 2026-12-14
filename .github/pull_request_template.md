<!-- Copia in .github/pull_request_template.md. Il controllo `pr-report` (reference/ci/pr-report.yml) blocca la PR
     finché questi campi non sono compilati con contenuti reali (00 §10). Verifica la FORMA, non la verità: la verità
     la controlla chi revisiona, leggendo il diff e l'output dei gate. -->

## Report di fine task

- Task/Intervento: [da compilare: numero e titolo da TASKS.md]
- Comandi eseguiti ed esiti (con exit code): [da compilare: comando → exit code → esito, uno per riga]
- File toccati: [da compilare]
- Controlli SALTATI e perché: [da compilare, oppure «nessuno»]
- Cosa resta da collaudo umano: [da compilare, oppure «nessuno»]
- File kit letti: [da compilare: i file di kit/ letti per questo task; «non applicabile» SOLO se il progetto non ha la cartella kit/]

## Minacce
Minacce di `docs/minacce.md` chiuse o toccate da questa PR (es. «chiude M1, M3»), oppure «nessuna».

## Per chi revisiona
- [ ] Ho letto tutto il diff, non solo il riepilogo.
- [ ] I gate in CI sono verdi e il report dei gate (artifact `gates-report`) corrisponde a quanto scritto sopra.
- [ ] Nessun test rimosso o disattivato per far passare un gate (`44` §6).
- [ ] Nessun segreto, dato personale o file `.env` nel diff.
