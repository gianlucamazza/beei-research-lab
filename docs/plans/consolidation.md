# Consolidamento BEEI Research Lab

Piano approvato: rendere il laboratorio verificabile offline senza cambiare la specifica scientifica.

- [ ] Separare `full` (default) e `historical`; lo storico usa solo Coin Metrics, Ember ed EIA.
- [ ] Verificare SHA-256 anche sui file locali; revisioni esplicite per fonti mobili, Coin Metrics sempre fissato.
- [ ] Validare schema, duplicati, unità, valori e copertura con errori azionabili.
- [ ] Aggiungere schema e metadati di esecuzione; pubblicare gli output soltanto dopo il completamento, proteggendo il pilota e destinazioni non vuote.
- [ ] Test sintetici offline per entrambe le modalità, disponibilità temporale, errori e compatibilità della simulazione.
- [ ] Aggiornare documentazione e verificare Python 3.12, compilazione, CI e immutabilità del pilota.

Vincoli: formule, cutoff, feature, iperparametri e artefatti `results/pilot-1/` invariati; nessuna nuova dipendenza o fonte. La riproduzione integrale del backtest originale resta non verificata senza gli snapshot grezzi.

Decisioni implementative: schema JSON 2; `recent: null` in modalità storica; `run` e `download` ricevono modalità e politica delle revisioni come keyword. Output temporaneo nella stessa directory del risultato finale, rinominato a completamento. Le fixture sono generate deterministicamente, mai osservazioni dei fornitori.

Verifica: `python -m unittest discover -s tests -v`; `python -m compileall -q beei tests`; confronto di 1.960 righe CSV e 30 riepiloghi JSON della simulazione archiviata.
