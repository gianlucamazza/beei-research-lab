# Contributi

- Documentare domanda, ipotesi e metrica prima di una nuova misura.
- Conservare i risultati di `pilot-1` intatti. Una nuova vintage, implementazione o specifica sperimentale richiede una nuova cartella con fonti, hash, cutoff e ambiente.
- Non committare dataset grezzi, credenziali o output osservazione per osservazione. Il codice è MIT; i dati possono avere condizioni diverse.
- Separare associazione, potere predittivo e causalità. Documentare esiti negativi e limiti di copertura.

## Ambiente e verifiche

Usare Python 3.12 e un ambiente virtuale. Installare anche le dipendenze di sviluppo prima di eseguire pytest:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m pytest -q
python -m compileall -q beei tests
```

La suite genera fixture sintetiche con seed fisso; non richiede snapshot del fornitore né rete durante le analisi. I test delle vintage impostano come riferimento gli hash delle fixture, senza disattivare la verifica. Il confronto con l'archivio protegge le sezioni scientifiche e l'intera simulazione; non dimostra la riproduzione del backtest originale in assenza dei tre snapshot storici.

Prima di proporre modifiche, verificare `git diff -- results/pilot-1`: deve essere vuoto. Le nuove esecuzioni scrivono in directory nuove o vuote. Identificativo e timestamp cambiano tra run: confrontare sezioni scientifiche, hash e configurazione, non l'intero JSON byte per byte.
