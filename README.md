# Bitcoin Energy & Price Equilibrium Lab · v0.1

Primo studio riproducibile, non un modello operativo d'investimento. Report scientifico in [report del pilota](docs/pilot-1.md); ricevute numeriche in [results/pilot-1/](results/pilot-1/). Il codice è MIT. I dati dei fornitori non sono coperti dalla licenza del codice.

## Riproduzione

Richiede Python 3.12 (versione verificata), rete per i download e circa 100 MB per ambiente e output.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests
python -m beei --inputs data/raw --output out --download
```

La riproduzione storica usa solo Coin Metrics, Ember ed EIA. Conservare gli snapshot originali `coin`, `ember` ed `eiaapi` sotto `data/raw`: il manifest archiviato contiene URL e SHA-256. Nessuna fonte grezza è inclusa nel repository. `--accept-revision` ammette revisioni delle fonti mobili come nuova vintage; senza `--download` si leggono i file presenti. Le serie recenti di Mempool e Blockchain.com non sono ridistribuite: i valori medi del periodo originale, con cui ricontrollare il calcolo energetico, restano nella sezione `recent` del JSON archiviato. Il cutoff del pilota è fisso (12 dicembre 2026 UTC).

La calibrazione recente è una vintage separata, non necessaria per riprodurre le statistiche del pilota. Scrive `recent_calibration.json` e `recent_calibration.md`:

```bash
python -m beei --inputs data/raw --output out --download --recent-calibration
```

Per confrontare esattamente le statistiche e gli hash storici con le ricevute archiviate:

```bash
python -m beei --inputs data/raw --output out --compare-archive results/pilot-1/statistics.json
```

Output storico: `daily_research.csv`, `weekly_predictions.csv`, `simulation.csv`, `statistics.json`, `results.md` e tre grafici PNG. Le tabelle giornaliere e le previsioni con osservazioni individuali non sono ridistribuite nell'archivio: Coin Metrics Community è CC BY-NC 4.0, da consultare prima di riutilizzare dati o output in altri contesti.

## Struttura
- `ingest`: acquisizione, settimane, date e metadati.
- `economics`, `current`: unità, costi, BEEI ed energia recente per scenari.
- `inference`, `longrun`: walk-forward, bootstrap, Granger, ADF, Engle–Granger, VECM condizionale.
- `simulation`: tre coorti, ingresso/uscita, retarget con conteggio dei blocchi.
- `visualization`, `__main__`: figure e report automatico.
- `tests/`: contabilità, unità, assenza di accesso anticipato alle etichette, simulazione e riproducibilità.

## Ricerca e collaborazione
- [Roadmap](docs/roadmap.md) · [Contribuire](CONTRIBUTING.md) · [Attribuzione dei dati](data/ATTRIBUTION.md).
- L’artefatto pilota è archiviato. Non è un sistema di trading o un modello di valutazione validato.
