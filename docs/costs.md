# Fonti di costo point-in-time

Il registro `data/cost_sources.yaml` contiene solo metadati: nessun valore di osservazione è committato. I dati grezzi restano fuori da Git: `data/raw/` e `out/` sono ignorati. Le note riportano quanto letto nelle pagine, senza trasformarlo in una serie di osservazioni.

Ogni fonte ha famiglia `family` non vuota, classe, componente, unità, disponibilità e politica di revisione. `point_in_time` indica la disponibilità di storia verificabile; `capture` descrive la conservazione di snapshot e hash. `component_verified` segnala la verifica del componente e `ingestion_allowed` autorizza l'ingestione. Riot rimane provvisoria e disabilitata fino alla lettura della definizione nel 10-K. Le tre fonti EIA condividono la famiglia `eia_861m_retail` e contano come un input.

Le quattro classi sono `observed_cost` (3), `miner_reported_quota` (2), `vendor_spec` (1) ed `endogenous_proxy` (1). Solo quest'ultima è endogena. Bitmain è un parametro di targa del produttore, non una misura di flotta; CleanSpark è la fonte di flotta dichiarata dal miner. L'unità di efficienza stampata sulla pagina Bitmain non è chiara. Il quinto componente `market_reference` è un riferimento endogeno di ricavo, non un costo.

Unità ammesse: `tariff` USD/MWh, USD/kWh, USc/kWh; `avoidable_cost` USD/MWh, USD/TH/s/day; `depreciation` USD/TH/s/day, USD/TH; `asic_efficiency` J/TH; `market_reference` USD/TH/s/day. Efficienza e tariffa restano separate.

Le osservazioni CSV/JSON includono fonte, componente, regione, unità, inizio e fine periodo, `first_available`, revisione, valore e vintage, oltre agli opzionali `snapshot_sha256` (64 caratteri esadecimali minuscoli o vuoto) e `capture_note`. Le date sono ISO e la disponibilità non precede la fine del periodo. `load_observations` e `as_of` verificano sempre fonte, componente, unità e autorizzazione nel registro distribuito (oppure nel registro esplicito per `as_of`). Le revisioni hanno date di disponibilità non decrescenti, anche uguali; per stessa fonte, componente, regione e inizio periodo non si ammette una fine periodo diversa. `as_of` seleziona la massima revisione disponibile al cutoff incluso. `assert_vintage` controlla la vintage dichiarata.

EIA API v2 e Braiins non dichiarano storia delle vintage e hanno `point_in_time: false`; anche la pagina Bitmain non conserva una cronologia verificata. Per queste fonti le osservazioni senza hash dello snapshot sono rifiutate. Un hash non dimostra da solo la data: conservare snapshot datati e verificare la disponibilità. Il registro è solo metadata e non contiene valori dei produttori.

## Registro

| ID | Famiglia | Classe | Componente | Unità | Point-in-time | Ingestione |
|---|---|---|---|---|---|---|
| eia_epm_industrial_state | eia_861m_retail | observed_cost | tariff | USc/kWh | sì | sì |
| eia_861m_sales_revenue | eia_861m_retail | observed_cost | tariff | USc/kWh | sì | sì |
| eia_api_v2_retail_sales | eia_861m_retail | observed_cost | tariff | USc/kWh | no | sì, con snapshot |
| riot_10k_power | riot_10k_power | miner_reported_quota | avoidable_cost | USD/MWh | sì | no |
| cleanspark_10k_efficiency | cleanspark_10k_efficiency | miner_reported_quota | asic_efficiency | J/TH | sì | sì |
| bitmain_s21xp_spec | bitmain_s21xp_spec | vendor_spec | asic_efficiency | J/TH | no | sì, con snapshot |
| braiins_hashprice | braiins_hashprice | endogenous_proxy | market_reference | USD/TH/s/day | no | sì, con snapshot |

## Candidati aperti e non registrati

- [Ember Electricity Data Explorer](https://ember-energy.org/data/electricity-data-explorer/), [annuale](https://ember-energy.org/data/yearly-electricity-data/) e [mensile](https://ember-energy.org/data/monthly-electricity-data/): CC BY 4.0; generazione, capacità, emissioni e domanda, aggiornamento due volte al mese, 88 geografie mensili. Non è stata letta una serie di prezzi o costi; utile come denominatore, già usato nel pilota.
- [Cambridge CBECI metodologia](https://ccaf.io/cbnsi/cbeci/methodology): l'assunzione 1 fissa 0,05 USD/kWh globali sulla base di conversazioni con miner; è un'ipotesi di modello, non un'osservazione point-in-time. CC BY-NC-SA 4.0 limita il riuso commerciale e non offre termini di ridistribuzione compatibili; solo riferimento di confronto.

Restano da ricercare, senza averli aperti né registrati: altri depositi di miner, 10-Q trimestrali, hashprice di altri editori, specifiche di altri produttori ASIC e tariffe fuori dagli USA. L'accesso automatico SEC durante la ricerca è stato in parte bloccato o troncato: i valori per MWh Riot non sono stati estratti. Restano aperte copertura geografica e contrattuale, snapshot storici, licenze di riuso e fonti indipendenti di ammortamento e costi evitabili. La [proposta di preregistrazione](preregistration-2026-12-14.md) precede qualsiasi valutazione del nuovo indice.
