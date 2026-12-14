# Consolidamento BEEI Research Lab

Piano approvato: rendere il laboratorio verificabile offline senza cambiare la specifica scientifica.

- [x] Separare `full` e `historical` (default); lo storico usa solo Coin Metrics, Ember ed EIA.
- [x] Verificare SHA-256 anche sui file locali; revisioni esplicite per fonti mobili, Coin Metrics sempre fissato.
- [x] Validare schema, duplicati, unità, valori e copertura con errori azionabili.
- [x] Aggiungere schema e metadati di esecuzione; pubblicare gli output soltanto dopo il completamento, proteggendo il pilota e destinazioni non vuote.
- [x] Test sintetici offline per entrambe le modalità, disponibilità temporale, errori e compatibilità della simulazione.
- [x] Aggiornare documentazione e verificare Python 3.12, compilazione, CI e immutabilità del pilota.

Vincoli: formule, cutoff, feature, iperparametri e artefatti `results/pilot-1/` invariati; nessuna nuova dipendenza runtime o fonte. La riproduzione integrale del backtest originale resta non verificata senza gli snapshot grezzi.

Decisioni implementative: schema JSON 2; `recent: null` in modalità storica; `run` e `download` ricevono modalità e politica delle revisioni come keyword. Output temporaneo nella stessa directory del risultato finale, rinominato a completamento. Le fixture sono generate deterministicamente, mai osservazioni dei fornitori.

Verifica: `python -m unittest discover -s tests -v`; `python -m compileall -q beei tests`; confronto di 1.960 righe CSV e 30 riepiloghi JSON della simulazione archiviata.

Ruling (integrazione PR #3 richiesta dall’utente): lo storico diventa predefinito; `--mode full` e l’alias `--recent-calibration` generano anche i file separati di calibrazione. `statistics.json` mantiene solo le tre fonti storiche e `recent: null` nello schema 2. Il manifest di calibrazione include Ember. Conservare il confronto esatto dell’archivio e la CI della PR; pytest rimane soltanto una dipendenza di sviluppo. Le nuove fixture usano hash sintetici attesi espliciti, senza saltare la validazione. Non confrontare byte completi dei JSON di run distinti, perché identificativo e timestamp cambiano: confrontare sezioni scientifiche e manifest.

Esito: 42 test unittest e 42 test pytest (32 subtest) passati in Python 3.12; compileall e diff-check riusciti; archivio del pilota invariato. Revisione indipendente finale: nessun difetto bloccante. La verifica del backtest originale resta limitata dall’assenza degli snapshot grezzi. Esecuzione nativa nel worktree gestito, con revisione finale separata.
