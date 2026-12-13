# Bitcoin, energia e prezzo
## Prima verifica empirica · 13 dicembre 2026

**Verdetto:** il protocollo autoregola il tempo atteso dei blocchi; i dati di questo pilota non mostrano un ancoraggio energetico stabile del prezzo né un vantaggio predittivo robusto. Non escludono un effetto di shock minerari su commissioni, liquidità o volatilità in particolari regimi. Modello, misure e causalità sono tre piani distinti.

## 1. Quanto pesa sulle reti elettriche?

La [Cambridge Digital Mining Industry Report](https://www.jbs.cam.ac.uk/faculty-research/centres/alternative-finance/publications/cambridge-digital-mining-industry-report/) stima **138,2 TWh annualizzati a giugno 2024**, pari a circa 15,8 GW medi. Divisi per i **31.120,779 TWh** di domanda elettrica lorda mondiale 2024 nella vintage Ember qui acquisita, danno **0,444%**; la pubblicazione Cambridge riporta **0,54%** con il proprio denominatore. Non è il consumo misurato sull'intero 2024: il numeratore è un ritmo annualizzato. Le revisioni del denominatore contano: la [review Ember 2025](https://ember-energy.org/app/uploads/2025/04/Report-Global-Electricity-Review-2025.pdf#page=82) riportava 30.856 TWh, che darebbe 0,448%.

L'[hashrate stimato da Mempool](https://mempool.space/mining/hashrate/1y) è **986,6 EH/s** in media nei 30 giorni terminati il 12 dicembre 2026 UTC. Nel confronto a parità di date, fino all'8 dicembre: 982,4 EH/s Mempool e 987,3 EH/s [Blockchain.com](https://www.blockchain.com/explorer/charts/hash-rate). Sono due stime della stessa rete, non due misure indipendenti di consumo. L'hashrate non è osservabile direttamente dalla catena: è inferito dal lavoro e dalla frequenza dei blocchi.

| Assunzioni di flotta e impianto | GW | TWh annualizzati | Equivalente su domanda lorda 2025 |
|---|---:|---:|---:|
| 20 J/TH, PUE 1,05 | 20,72 | 181,5 | 0,57% |
| 28,2 J/TH, PUE 1,10 | 30,61 | 268,1 | 0,84% |
| 35 J/TH, PUE 1,20 | 41,44 | 363,0 | 1,13% |

Questa è una **sensibilità**, non una stima centrale verificata della flotta del 2026 e non un intervallo di confidenza. Il dato 28,2 J/TH proviene da giugno 2024; i due estremi sono scelte di scenario e possono non comprendere la realtà. Il denominatore 2025 è 31.984,537 TWh, riferimento di scala dell'[export Ember](https://ember-energy.org/data/yearly-electricity-data/), non domanda finale 2026. La domanda lorda non sottrae le perdite; il numeratore include anche l'energia off-grid. Nessuna percentuale sopra va letta come quota del solo carico collegato.

**Geografia, prezzo e flessibilità.** Cambridge: 49 aziende, ~48% dell'hashrate; USA 75,4% dell'hashrate riferito, non quota mondiale; 8,1% del carico riferito off-grid. Mix del campione: 42,6% rinnovabili, 9,8% nucleare, 38,2% gas, 8,9% carbone. Il calo di J/TH stimato nel 2024 non prova un calo dei TWh se H aumenta. Mediana 45 USD/MWh diretti, 55,5 all-in, non media ponderata per i MWh. [EIA](https://www.eia.gov/electricity/monthly/), [Eurostat nrg_pc_205](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_205/default/table?lang=en) e [IEA](https://www.iea.org/reports/electricity-2026/prices) danno tariffe industriali utili come proxy, non i prezzi contrattuali marginali dei miner. I 888 GWh di riduzione dichiarati nel 2023 dal campione e il [programma ERCOT](https://www.ercot.com/news/release/2022-12-06-ercot-creates-voluntary) documentano flessibilità; non misurano benefici netti né quanta energia sarebbe stata davvero altrimenti persa. Servono località, orari, generazione marginale, pagamenti, congestione e un controfattuale senza il carico.

## 2. Formalizzazione: tre equilibri diversi

Nella stessa finestra temporale: P in USD/BTC; H in TH/s; η in J/TH (più basso è più efficiente); potenza W = H × η × PUE; E in MWh; G in MWh per la stessa finestra e perimetro; R = E/G. C è tariffa effettiva ponderata per MWh, K sono costi non elettrici della finestra, N è emissione BTC e F sono commissioni BTC. Le commissioni sono un trasferimento, non nuova offerta: ΔS = N secondo la definizione di emissione adottata; la serie di offerta del fornitore può includere altre convenzioni. Il rapporto (E × C + K)/(N + F) ha unità USD/BTC; BEEI = P/P_eq, ricavi/costi considerati. Se N+F è zero il rapporto non è definito.

1. **Dispatch:** il singolo impianto continua solo se ricavi marginali più incentivi battono elettricità, costi evitabili e valore alternativo dello spegnimento. Sunk cost e ammortamento non determinano il cutoff immediato. Una media aggregata non è il costo dell'ultimo ASIC attivo.
2. **Ingresso:** vendite, costo capitale, manutenzione, ammortamento, raccordi e attese determinano dove è conveniente aggiungere capacità. Il costo marginale può salire anche con energia media più economica se si saturano siti o trasformatori.
3. **Prezzo di mercato:** domanda di moneta, offerta liquida, leva, liquidità e shock macro determinano il clearing. Il prezzo può variare prima dei costi di produzione. Non c'è vincolo di protocollo che impedisca P < P_eq.

Per difficoltà D, lavoro atteso per blocco è approssimativamente 2³²D hash; ricavo USD per hash ≈ P × (sussidio + fee per blocco)/(2³²D); blocchi/secondo ≈ H in hash/s diviso quel lavoro. Se H cade, inizialmente rallentano i blocchi e il ricavo atteso per hash non sale automaticamente. Al retarget, circa ogni 2.016 blocchi, cambia D; il periodo non è fissato al calendario. [Bitcoin Core](https://github.com/bitcoin/bitcoin/blob/master/src/pow.cpp) limita la durata usata per l'aggiustamento a ¼–4× il target. Halving: meno sussidio, non necessariamente lo stesso calo nei ricavi perché P e fee possono rispondere.

**BEEI implementato:** base con 28,2 J/TH, PUE 1,10, 45 USD/MWh diretti e K modellato come 15 USD/MWh; variante con tariffa industriale USA laggata; soglie di costo per coorte nella simulazione. La base storica parte dal maggio 2025, dopo la pubblicazione dell'ancora di efficienza, ma rimane uno scenario e non un bilancio reale. La proxy statistica distinta è log(P) − log(H) + log(N+F) − log(tariffa USA), con N+F e H mediati. Elimina una costante comune di efficienza e non stima K storico. Non confondere proxy e BEEI di flotta. Inserire R nell'indice non aggiunge una misura indipendente della redditività: R è riportato separatamente.

## 3. Letteratura: dove cercare una confutazione

[Hayes (2019)](https://doi.org/10.1080/13504851.2018.1488040) propone una valutazione a costo marginale. [Kristoufek (2020)](https://doi.org/10.1016/j.eneco.2019.104588) trova relazione di lungo periodo ma soprattutto aggiustamento dei costi verso il prezzo. [Fantazzini e Kolodin (2020)](https://www.mdpi.com/1911-8074/13/11/263) non trovano tale relazione nel primo sottoperiodo; nel secondo emerge precedenza prezzo→hash/costo, non il contrario. [Marthinsen e Gordon (2022)](https://doi.org/10.1016/j.qref.2022.04.003) spiegano perché la difficoltà e l'ingresso invalidano il presunto pavimento. [Ma, Gans e Tourky](https://www.nber.org/papers/w24242) separano la competizione per il premio dal ruolo della difficoltà sul tempo dei blocchi.

[Sapra et al. (2026)](https://doi.org/10.1016/j.eneco.2026.109216) riportano legami non lineari bidirezionali utilizzando CBECI. [CBECI](https://ccaf.io/cbnsi/cbeci/methodology) usa il prezzo nei ricavi che determinano gli ASIC economicamente ammissibili. Questo può incorporare P nell'energia stimata anche a H costante. Inoltre la [metodologia è stata aggiornata retroattivamente](https://ccaf.io/cbnsi/cbeci/change_log). Appropriata per confronti di consumo; non regredisso prezzo su CBECI interpretandolo come energia indipendente. Anche H × η × PUE evita il prezzo come input diretto ma non l'endogeneità economica di H.

[Scharnowski e Shi (2026)](https://doi.org/10.1016/j.jfs.2026.101569) usano il blackout dello Xinjiang (~24% di calo stimato dell'hashrate) e confronti con asset PoS: elaborazione più lenta, fee e volatilità più alte, minore liquidità e più dispersione fra exchange. È evidenza su qualità di mercato dopo uno shock, non sul livello del prezzo a lungo termine. Divieti cinesi e halving non sono strumenti puliti: i primi possono colpire direttamente domanda e liquidità, i secondi sono anticipati. [Gill, Stinner e Tyrell (2026)](https://doi.org/10.1016/j.isci.2026.117584) trovano in ERCOT prezzi locali notturni più alti nelle aree trattate (+19,9%) ma non un robusto effetto diurno: il carico può ridursi nei picchi e al tempo stesso aumentare i prezzi in altre ore.

## 4. Dati, diagnosi e backtest

Coin Metrics Community: prima riga completa 18 luglio 2010, ultima 23 maggio 2026, 5.789 giorni con prezzo, hash stimato, emissione, commissioni, offerta e blocchi. Snapshot fissato con SHA; richiesta di aggiornamento dell'API gratuita non riuscita (403). Non colmo il vuoto di mercato giugno–dicembre con un altro fornitore; l'hashrate recente è una serie separata. D proviene da inversione della formula hash/blocchi Coin Metrics, non è un'osservazione indipendente del target. Ember annuale 2010–2025; EIA USA industriale mensile da gennaio 2010 a settembre 2026, in centesimi/kWh convertiti in USD/MWh. Le fonti, licenze attribuite, hash e vintage sono nel manifest. Il vero costo ponderato globale, hardware e quote geografiche per occupazione dell'energia storica, K, coperture, flex/off-grid e date effettive di prima pubblicazione non sono completi. Nessun riempimento con osservazioni inventate.

**Granger descrittivo:** quattro lag sulle differenze settimanali log P e log H; Wald con errori HAC (4 lag), Holm su sei confronti. Periodi predefiniti per il pilota: fino al 2017, 2018–22, 2023+. Prezzo→hash: p corretti 0,023 / 0,077 / 0,552. Hash→prezzo: p corretti 0,887 in tutti e tre. Evidenza di precedenza solo nel primo regime; H è spostato di due giorni rispetto alla chiusura di P e il design non è un esperimento. Non si dimostra che l'effetto inverso sia zero. Engle–Granger su log P e proxy costo per regime: p nominali 0,305 / 0,592 / 0,303. ADF compatibile con I(1) al criterio adottato, senza provare l'ordine d'integrazione. Il criterio Bonferroni per stimare il VECM non passa; non forzo i coefficienti di aggiustamento. Con un costo indipendente, un eventuale VECM deve mostrare che è P a correggere lo scostamento, non soltanto il costo.

**Walk-forward:** origini di lunedì, target a 7 giorni non sovrapposti, input rete con ritardo 2 giorni, tariffa mensile con ritardo 4 mesi, addestramento ≥156 settimane e refit ogni 13, regressione ridge con standardizzazione solo sul training e nessuna osservazione con target futuro nell'addestramento. Confronti: media storica, momentum/volatilità di mercato, + rete (hash, difficoltà implicita, emissione, fee), + tariffa USA, + spread BEEI proxy. Nessun tuning sul blocco finale. I ritardi non trasformano fonti revisionate in dati point-in-time: è uno pseudo-fuori-campione su vintage corrente. IC bootstrap circolare (blocchi 8 settimane, 3.000 campioni, seed 713) sull'errore quadratico appaiato; le bande non coprono l'incertezza da vintage o dall'intero processo di selezione.

| Target, 2023–2026 | Settimane | ΔR²: tariffa vs rete | ΔR²: tariffa+spread vs rete |
|---|---:|---:|---:|
| Rendimento log 7 giorni | 176 | +0,50% | +1,83% |
| Crescita hash a 7 giorni | 176 | −0,04% | +0,44% |
| Log volatilità realizzata a 7 giorni | 176 | −1,31% | −2,57% |

Tutti gli IC 95% di ΔMSE in tabella includono zero. Per il rendimento, prima del 2023 il ΔR² è −1,11% con tariffa e −4,36% con tariffa+spread. Sul blocco finale l'aggiunta della sola tariffa è −0,18% contro la baseline solo mercato. Il piccolo vantaggio rispetto alla baseline rete non è robusto e non misura energia globale. Lo spread riusa prezzo e variabili di protocollo: può aggiungere una combinazione statistica, non una fonte indipendente. Inversioni di mercato e capitolazione individuale **non testate**: la direzione settimanale non è un'inversione e l'hash non distingue spegnimento, migrazione e capacità. Nessun segnale operativo.

## 5. Simulazioni: modelli, non fatti osservati

Tre coorti di ASIC, costi eterogenei, dispatch per costi evitabili, entrata e ritiro graduali, fee fisse, prezzo imposto. Giorno 28: shock, 196 giorni per ciascuno dei dieci scenari. Il simulatore separa un giorno al confine di 2.016 blocchi attesi e applica il clamp; non replica casualità dei blocchi, timestamp, arrotondamento del target né calendario reale dei due halving accelerati. Non modella P endogeno: il ritorno dei blocchi verso 144/giorno è un risultato del modello, non una proprietà del prezzo.

- Prezzo −45%: hashrate da 1 a 0,75, blocchi attesi da 144 a 108 nell'immediato. Dopo l'aggiustamento il modello torna a ~144, con D e H a ~0,75 e prezzo ancora basso.
- Tariffa ×2: H e D ~0,83 della base al giorno 195; elettricità ~278,5 GWh/giorno contro 375,7 di base. Nessun recupero di P imposto.
- Efficienza −30% J/TH: 263,0 GWh/giorno subito, 268,6 al giorno 195; entra capacità, compensando parte del risparmio. Non prova un effetto rebound reale.
- Stesso rialzo di prezzo: 392,9 GWh/giorno con limite di raccordo contro 508,3 senza quel limite al giorno 195. Domanda elettrica mondiale +20% riduce il rapporto da ~0,446% a ~0,371%, senza modificare mining se tariffa e accesso non cambiano.
- Prezzo in rialzo, energia economica, perdita fisica di hash e due halving illustrativi sono nel CSV. Regimi e oscillazioni sono sensibilità della parametrizzazione, non biforcazioni empiriche.

## 6. Registro ipotesi e prossimo test

| Ipotesi | Esito del pilota | Prossima falsificazione |
|---|---|---|
| H1, ancoraggio del prezzo | Non supportato nei tre regimi; proxy non esaustiva | Vintage di costi indipendenti, break espliciti, segno dell'aggiustamento di P |
| H2, retroazione | Meccanismo sui blocchi confermato dal protocollo; sul prezzo inconcludente | Misurare recupero blocchi, fee e liquidità al confine di retarget dopo shock |
| H3, penetrazione e resilienza | Inconcludente | Separare R globale da quote locali, con controlli macro e on-chain |
| H4, previsione incrementale | Nessun guadagno robusto in questo backtest | Congelare tariffa, efficienza e H in tempo reale; 7/28 giorni e holdout futuro |
| H5, prezzo→energia | Compatibile, non stabilito strutturalmente | Shock di domanda monetaria con controlli; separare prezzo, H ed efficienza |
| H6, saturazione | Plausibile nel modello, non stimata | Coda di connessioni, macchine installate, saturazione di siti, entrata/uscita |
| H7, sinergia | Flessibilità locale documentata, beneficio netto non stabilito | Studio regione-ora con consumo marginale, precedenti e controfattuale |

Priorità: (1) archiviare vintage reali e procurare serie di costi minerari regionali con limiti di copertura; (2) fissare disegno di evento su outage isolati con placebo, pretrend, PoS e macro, distinguendo volatilità e rendimenti con segno; (3) valutare H4 su un futuro holdout predefinito e confrontare con baseline rete e mercato; (4) solo con parametri identificabili, stimare elasticità e un modello di domanda monetaria separato. Non c'è una stima credibile di un prezzo minimo garantito.
