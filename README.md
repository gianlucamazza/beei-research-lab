# Bitcoin Energy & Price Equilibrium Lab · v0.1

Primo studio riproducibile, non un modello operativo d'investimento. Report scientifico in [report del pilota](docs/pilot-1.md); ricevute numeriche in [results/pilot-1/](results/pilot-1/). Il codice è MIT. I dati dei fornitori non sono coperti dalla licenza del codice.

## Riproduzione

Richiede Python 3.12 (versione verificata), rete per i download e circa 100 MB per ambiente e output.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests
python -m beei --inputs data/raw --output out/historical --download
```

La riproduzione storica usa solo Coin Metrics, Ember ed EIA. Conservare gli snapshot originali `coin`, `ember` ed `eiaapi` sotto `data/raw`: il manifest archiviato contiene URL e SHA-256. Nessuna fonte grezza è inclusa nel repository. `--accept-revision` ammette revisioni delle fonti mobili come nuova vintage. Gli hash sono verificati sia sui download sia sui file locali; Coin Metrics deve sempre corrispondere al commit fissato. Senza `--download` si leggono esclusivamente file locali e non serve rete. Il download conserva i file già presenti: per acquisire una vintage diversa usare una nuova cartella di input. Le serie recenti di Mempool e Blockchain.com non sono ridistribuite: i valori medi del periodo originale, con cui ricontrollare il calcolo energetico, restano nella sezione `recent` del JSON archiviato. Il cutoff del pilota è fisso (12 dicembre 2026 UTC).

La calibrazione recente è una vintage separata, non necessaria per riprodurre le statistiche del pilota. La modalità predefinita è `historical`; `--mode full` (oppure l’alias `--recent-calibration`) aggiunge `recent_calibration.json` e `recent_calibration.md` agli output storici:

```bash
python -m beei --inputs data/raw --output out/full --download --mode full
```

Per confrontare esattamente le statistiche e gli hash storici con le ricevute archiviate:

```bash
python -m beei --inputs data/raw --output out/verified --compare-archive results/pilot-1/statistics.json
```

La destinazione deve essere nuova o vuota e non può trovarsi in `results/pilot-1/`, neppure tramite link simbolici. Gli output vengono pubblicati insieme soltanto a run concluso; dati invalidi, confronto fallito o errori dei grafici non pubblicano risultati parziali.

Lo schema JSON 2 conserva le sezioni scientifiche e aggiunge metadati di esecuzione (ID, timestamp UTC, modalità, commit Git e stato della working tree, Python, dipendenze e parametri). `statistics.json` contiene solo le fonti storiche e `recent: null`; il manifest della calibrazione separata include anche Ember. Gli ID e i timestamp rendono diversi i JSON di run distinti, anche quando le statistiche coincidono. Dettagli in [Vintage e ricevute](docs/vintages.md).

La riproduzione integrale del backtest originale resta **non verificata senza gli snapshot grezzi** con gli hash pubblicati. I test offline verificano il comportamento su dati sintetici e la simulazione archiviata.

Output storico: `daily_research.csv`, `weekly_predictions.csv`, `simulation.csv`, `statistics.json`, `results.md` e tre grafici PNG. Le tabelle giornaliere e le previsioni con osservazioni individuali non sono ridistribuite nell'archivio: Coin Metrics Community è CC BY-NC 4.0, da consultare prima di riutilizzare dati o output in altri contesti.

## Struttura
- `ingest`: acquisizione, settimane, date e metadati.
- `economics`, `current`: unità, costi, BEEI ed energia recente per scenari.
- `inference`, `longrun`: walk-forward, bootstrap, Granger, ADF, Engle–Granger, VECM condizionale.
- `simulation`: tre coorti, ingresso/uscita, retarget con conteggio dei blocchi.
- `provenance`, `runtime`, `receipts`: hash, metadati, pubblicazione degli output e confronto dell’archivio.
- `visualization`, `__main__`: figure, report e interfaccia a riga di comando.
- `tests/`: contabilità, unità, assenza di accesso anticipato alle etichette, simulazione e riproducibilità.

## Ricerca e collaborazione
- [Roadmap](docs/roadmap.md) · [Contribuire](CONTRIBUTING.md) · [Attribuzione dei dati](data/ATTRIBUTION.md).
- L’artefatto pilota è archiviato. Non è un sistema di trading o un modello di valutazione validato.
