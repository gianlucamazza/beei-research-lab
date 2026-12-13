"""Noninteractive plots; historical observations and hypotheses never share a label."""
from collections import defaultdict
from datetime import date
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'figure.dpi':130,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.grid':True,'grid.alpha':.22,'font.size':10,
                     'axes.titleweight':'bold','figure.facecolor':'white'})
BLUE='#255a88'
GREEN='#18765d'
ORANGE='#b7641e'

def historical(daily,folder):
    rows=[r for r in daily if r['PriceUSD'] and r['HashRate']]
    time=[date.fromisoformat(r['date_utc']) for r in rows]
    fig,ax=plt.subplots(2,1,sharex=True,figsize=(8,4.6))
    ax[0].semilogy(time,[r['PriceUSD'] for r in rows],color=BLUE,lw=1)
    ax[0].set_ylabel('USD/BTC · log')
    ax[0].set_title('Prezzo e hashrate stimato: serie giornaliere separate')
    ax[1].semilogy(time,[r['HashRate']/1e6 for r in rows],color=GREEN,lw=1)
    ax[1].set_ylabel('EH/s · log')
    ax[1].set_xlabel('Data UTC | Coin Metrics Community')
    fig.tight_layout();fig.savefig(folder/'01-storico.png');plt.close(fig)

    sub=[r for r in rows if r.get('beei_scenario')]
    fig,ax=plt.subplots(figsize=(8,3.8))
    d=[date.fromisoformat(r['date_utc']) for r in sub]
    ax.plot(d,[r['beei_scenario'] for r in sub],label='45 USD/MWh + 15 non elettrici',color=BLUE,lw=1)
    ax.plot(d,[r.get('beei_us_tariff_sensitivity',float('nan')) for r in sub],
            label='Tariffa industriale USA con ritardo + 15',color=ORANGE,lw=1)
    ax.axhline(1,color='#363636',ls='--',lw=1,label='Pareggio contabile')
    ax.set_ylabel('Ricavi / costi del modello')
    ax.set_title('BEEI: cambia se cambia l’ipotesi sui costi')
    ax.legend(loc='best',fontsize=8,ncol=1);fig.autofmt_xdate()
    fig.tight_layout();fig.savefig(folder/'02-beei.png');plt.close(fig)

def scenarios(rows,folder):
    group=defaultdict(list)
    for r in rows:group[r['scenario']].append(r)
    fig,ax=plt.subplots(2,1,sharex=True,figsize=(8,4.6))
    r=group['price_crash']
    x=[v['day'] for v in r]
    ax[0].plot(x,[v['hashrate_ratio'] for v in r],label='Hashrate / base',color=BLUE)
    ax[0].plot(x,[v['difficulty_ratio'] for v in r],label='Difficoltà / base',color=GREEN)
    ax[0].plot(x,[v['price_usd']/100000 for v in r],label='Prezzo fissato / base',color=ORANGE)
    ax[0].set_ylim(.49,1.04); ax[0].legend(ncol=3,fontsize=8)
    ax[0].set_title('Scenario sintetico: calo del prezzo del 45% al giorno 28')
    ax[1].plot(x,[v['blocks'] for v in r],color=BLUE);ax[1].axhline(144,color='#555555',ls='--')
    ax[1].set_ylabel('Blocchi attesi/giorno');ax[1].set_xlabel('Giorni simulati')
    fig.tight_layout();fig.savefig(folder/'03-simulazione.png');plt.close(fig)
