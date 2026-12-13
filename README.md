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

Per ripetere una vintage esatta, conservare le risposte originali ai percorsi `coin`, `ember`, `eiaapi`, `mempool`, `blockchain` sotto `data/raw`. Il manifest in `results/pilot-1/statistics.json` contiene URL e SHA-256. Coin Metrics è bloccato a un commit. Gli altri endpoint sono mobili: Nessuna fonte grezza è inclusa nel repository. La consegna privata del pilota contiene gli snapshot EIA ed Ember; per le due serie recenti non si ridistribuisce la risposta integrale. I tre valori medi del periodo originale, con cui ricontrollare esattamente il calcolo energetico, sono nel JSON. Se gli endpoint mobili non restituiscono più gli stessi byte, `--accept-revision` produce una **nuova vintage** e non riproduce le cifre pubblicate. Senza `--download` il programma legge file già presenti e registra sempre le corrispondenze con la vintage. Il cutoff del pilota è fisso (12 dicembre 2026 UTC); estenderlo è un nuovo run di ricerca.

Output: `daily_research.csv`, `weekly_predictions.csv`, `simulation.csv`, `statistics.json`, `results.md` e tre grafici PNG. Le tabelle giornaliere e le previsioni con osservazioni individuali non sono ridistribuite nell'archivio: Coin Metrics Community è CC BY-NC 4.0, da consultare prima di riutilizzare dati o output in altri contesti.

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
