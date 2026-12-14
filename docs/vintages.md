# Vintage e ricevute

Il pilota storico e la calibrazione recente sono vintage distinte.

## Pilota storico

La vintage `pilot-1-historical` usa tre snapshot:

- Coin Metrics per prezzo e protocollo;
- Ember per la domanda elettrica mondiale;
- EIA per la tariffa industriale USA.

Le ricevute pubblicate sono in `results/pilot-1/`.
Comprendono statistiche, simulazione e grafici; i dati grezzi non sono archiviati nel repository.
Gli hash nel manifest identificano gli snapshot originali.

## Calibrazione recente

La vintage `recent-calibration` usa Mempool e Blockchain.com per l'hashrate recente e la domanda mondiale Ember come denominatore.
Gli endpoint recenti sono mobili e le risposte possono cambiare.
L'opzione `--recent-calibration` scrive JSON e report separati.
Questa calibrazione non riproduce né modifica le ricevute storiche.

## Verifica

`--compare-archive results/pilot-1/statistics.json` confronta esattamente le sezioni statistiche e gli SHA-256 delle tre fonti storiche.
Le differenze producono i percorsi JSON interessati e un codice di uscita diverso da zero.
Le ricevute archiviate rimangono inalterate; qualsiasi loro modifica richiede una nuova vintage dichiarata.
