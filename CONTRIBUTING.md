# Contributi

- Documentare domanda, ipotesi e metrica prima di una nuova misura.
- Conservare i risultati di `pilot-1` intatti. Una nuova vintage, implementazione o specifica sperimentale richiede una nuova cartella con fonti, hash, cutoff e ambiente.
- Non committare dataset grezzi, credenziali o output osservazione per osservazione. Il codice è MIT; i dati possono avere condizioni diverse.
- Separare associazione, potere predittivo e causalità. Documentare esiti negativi e limiti di copertura.
- Prima della proposta: `python -m unittest discover -s tests -v` e `python -m compileall -q beei tests`.
- Eseguire anche `python -m pytest -q`.
