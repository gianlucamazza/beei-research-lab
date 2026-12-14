# Preregistrazione proposta · 2026-12-14

**Stato: proposta che incorpora le decisioni della review di Lab del 2026-12-14 su holdout, target, baseline, metrica e soglie; composizione e pesi dell'indice restano aperti per Lab. Non costituisce approvazione.** Non riporta risultati del nuovo indice.

## Holdout e modello

L'holdout è definito per origine della previsione: 51 lunedì dal 2027-01-04 al 2027-12-20 inclusi; l'ultimo target si risolve il 2027-12-27. La valutazione avverrà il 2028-01-15 o dopo. I dati successivi al cutoff pilot-1 (`END` 2026-12-12, `beei/ingest.py:10`) e fino al 2027-01-03 sono solo per addestramento. Ogni input deve avere `first_available <=` data dell'origine tramite `as_of()`; revisioni successive non sono disponibili a quell'origine.

Il target primario è `target_hash`, crescita logaritmica dell'hashrate a 7 giorni (`beei/ingest.py:159`); questo è l'unico orizzonte. Prezzo (`target`) e volatilità (`target_vol`) sono solo descrittivi e non sostengono una dichiarazione di successo. Le origini settimanali sono appaiate e il confronto usa la loro intersezione ammissibile; si mantiene la dipendenza temporale nel bootstrap a blocchi.

La baseline è il modello network pilot-1 con tre feature mercato e cinque rete (`beei/inference.py:49`), ridge 1.0, minimo 156 settimane di addestramento, refit ogni 13 settimane (`beei/inference.py:6`) e standardizzazione sul solo training. Il candidato aggiunge le feature dell'indice di costo e mantiene lo stesso calendario di refit. Momentum usa la chiusura del giorno di origine senza ritardo; gli input di rete hanno ritardo di due giorni (`CHAIN_LAG=2`, `beei/ingest.py:13,140`). La volatilità è la radice della media dei quadrati (RMS) dei 28 rendimenti logaritmici giornalieri: lista di 29 date (`beei/ingest.py:136`), feature mercato (`beei/ingest.py:162`). Il lookback di 28 giorni non è un orizzonte del target.

Il refit a finestra crescente può usare anche le etichette dell'holdout già realizzate, come pilot-1: la maschera è `(target <= d) & (origin < d)` (`beei/inference.py:11`). «Congelato» vieta tuning, selezione di feature e cambiamenti dei criteri in base agli esiti holdout, non esclude le etichette realizzate dai refit successivi.

## Metrica e criterio

Si usano `incremental_r2` e l'intervallo bootstrap appaiato al 95% della media `mean_loss_improvement` da `weekly_loss`, invariato: blocco 8, 3000 estrazioni, seed 713 (`beei/inference.py:24-39`). Il successo richiede tutte e tre le condizioni: almeno 40 delle 51 origini ammissibili; limite inferiore dell'intervallo al 95% sopra zero; `incremental_r2` puntuale almeno +1,0 punto percentuale. Altrimenti l'esito è negativo o inconclusivo e viene riportato come tale senza cambiare il criterio a posteriori.

Con circa 51 settimane l'intervallo è approssimativamente 1,9 volte più largo del blocco terminale pilot-1, quindi un esito inconclusivo è probabile: stima della review di Lab (approssimazione con la radice di n, non un calcolo di potenza).

## Fonti, vintage e arresto

Sono ammissibili solo fonti con `point_in_time: true` e ingestione consentita; occorre almeno un componente di costo non endogeno e `market_reference` non può essere l'unico input. L'efficienza resta separata dalla tariffa. Le tre fonti tariffarie EIA appartengono alla stessa famiglia e contano come un solo input. La vintage è `cost-index-1-prereg`, con fonti, hash, cutoff e ambiente documentati.

Fermare la valutazione senza successo se l'holdout è consultato per tuning, se snapshot o date di disponibilità non sono verificabili, se unità o licenze impediscono il confronto, o se l'indice usa solo proxy endogene. Documentare la causa e preregistrare un nuovo test. Revisioni tardive non retrodatano la disponibilità; attendere i target e gli snapshot necessari senza consultare gli esiti per cambiare il criterio.

**APERTO (Lab):** composizione e pesi dell'indice, dettagli del modello non specificati sopra e gestione dei dati mancanti, da fissare prima della valutazione.
