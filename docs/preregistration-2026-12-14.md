# Preregistrazione proposta · 2026-12-14

**Stato: PROPOSTA per la revisione di Lab: non vincolante finché non approvata.** Scritta prima di qualsiasi valutazione del nuovo indice di costo; non riporta risultati del nuovo indice.

## Holdout e confronto

Proposta: holdout futuro formato dalle osservazioni con `first_available` dal 2027-01-01 al 2027-12-31 inclusi, dati non ancora esistenti alla data di questa proposta. La valutazione non inizierà prima del 2028-01-15. L'holdout viene congelato e non esaminato; nessun dato dell'holdout viene usato per tuning, selezione o modifica della specifica. Le osservazioni e revisioni disponibili dopo il cutoff di ciascuna origine non sono utilizzabili. Disponibilità dei target e snapshot necessari devono essere accertati prima della valutazione.

La baseline proposta usa soltanto le variabili mercato e rete della specifica `pilot-1`: momentum del prezzo a 7 e 28 giorni e volatilità dei rendimenti; crescita e livello dell'hashrate, difficoltà implicita, emissione e commissioni. Le finestre previste sono 7 e 28 giorni, come nella roadmap P1; il pilota usa origini settimanali, ritardo rete di due giorni e target a 7 giorni. La definizione esatta dei target a 28 giorni e l'adattamento delle origini devono essere fissati prima di aprire l'holdout: **DA DECIDERE (Lab)**. Nessuna tariffa o spread BEEI entra nella baseline mercato/rete.

Il nuovo indice conta come miglioramento solo se supera la baseline fuori campione sull'holdout congelato, secondo metrica e criterio approvati prima della valutazione. Le proxy endogene non possono essere l'unico input di costo. Nessuna figura di `pilot-1` cambia; ogni output usa una nuova vintage dichiarata, proposta `cost-index-1-prereg`, con fonti, hash, cutoff e ambiente.

## Arresto e decisioni aperte

Arrestare la valutazione senza dichiarare successo se l'holdout è stato consultato o usato per tuning, se mancano snapshot e date di disponibilità verificabili, se le unità o le licenze impediscono il confronto, oppure se l'indice usa solo proxy endogene. Documentare la causa e richiedere una nuova preregistrazione prima di un nuovo test. Se l'indice non supera il criterio approvato, riportare l'esito negativo senza modificare il criterio a posteriori.

- Metrica primaria, soglia di miglioramento e intervallo di confidenza: **DA DECIDERE (Lab)**.
- Target, orizzonti effettivi, campionamento e gestione delle sovrapposizioni: **DA DECIDERE (Lab)**.
- Modello, addestramento, refit, gestione dati mancanti, copertura minima e confronto appaiato: **DA DECIDERE (Lab)**.
- Costruzione e pesi dell'indice, fonti ammissibili, costi e classificazione delle specifiche di targa: **DA DECIDERE (Lab)**.
- Regole per revisioni tardive, disponibilità completa dei target e eventuale ripianificazione senza consultare l'holdout: **DA DECIDERE (Lab)**.
