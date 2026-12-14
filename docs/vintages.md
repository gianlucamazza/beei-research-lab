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
La modalità `--mode full` (alias `--recent-calibration`) scrive JSON e report separati insieme allo storico, in un’unica pubblicazione. Lo storico è il default e non legge né scarica le serie recenti. Il manifest recente contiene anche Ember, con hash degli stessi byte da cui è stato calcolato il denominatore.

L’API Python `run_recent(root, output, *, accept_revision=False)` consente una calibrazione autonoma con soli Ember, Mempool e Blockchain.com. Anche questa API richiede una destinazione nuova o vuota; non aggiunge file a un precedente run storico.
Questa calibrazione non riproduce né modifica le ricevute storiche.

## Verifica

`--compare-archive results/pilot-1/statistics.json` confronta esattamente le sezioni statistiche e gli SHA-256 delle tre fonti storiche.
Le differenze producono i percorsi JSON interessati e un codice di uscita diverso da zero.
Le ricevute archiviate rimangono inalterate; qualsiasi loro modifica richiede una nuova vintage dichiarata.

## Politica degli hash e schema 2

Ogni fonte riporta URL, `expected_sha256`, `sha256`, `reference_vintage` e `revision_accepted`. Download e lettura locale rifiutano hash diversi salvo `--accept-revision`, che non consente mai revisioni del Coin Metrics fissato. Un hash accettato non garantisce lo schema: date duplicate, unità diverse, numeri non finiti o copertura insufficiente vengono comunque rifiutati.

`statistics.json` contiene `recent: null` e le sole fonti storiche anche in modalità completa: le osservazioni recenti restano nel file separato. `protocol: beei-pilot-1` identifica la specifica scientifica; `vintage.id` distingue storico e calibrazione; `run.run_id` identifica la singola esecuzione. Il campo `run` registra modalità, inizio UTC, Python, versioni delle sei dipendenze, commit, stato Git e parametri effettivi. Fuori da Git, commit e stato sono null con una nota esplicita. Il cutoff resta fisso: l’accettazione di una revisione non lo estende.

Il confronto dell’archivio esclude metadati di esecuzione e calibrazione, confrontando esattamente le sezioni scientifiche e gli hash storici. L’archivio deve trovarsi fuori dalla destinazione di output; viene letto prima dell’analisi. Se il confronto fallisce, nessun output viene pubblicato.

Le ricevute pubbliche non contengono i dati grezzi: senza i tre snapshot originali il backtest originale non è verificabile integralmente. La verifica offline protegge formule, simulazione e comportamento della pipeline con dati inventati; non sostituisce la riproduzione sui dati originali.
