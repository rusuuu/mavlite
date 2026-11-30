"""
Modelul ferestrei de switch (handover): cat de bine tine statia de la sol
urmarite N drone pe canalul LoRa de rezerva, cat timp legatura principala
e cazuta.

Arhitectura (confirmata de operator): radio rapid = legatura principala;
LoRa = canal de control / plasa de siguranta. Cand cineva ocupa frecventa,
statia de la sol comanda schimbarea si, cat dureaza handover-ul, interoghea-
za pe rand fiecare drona (polled TDMA, statia e master):
    poll (jos) -> raspuns telemetrie (sus) -> guard -> urmatoarea drona.

Un schimb complet:
    t_schimb = airtime(poll) + airtime(raspuns) + guard
Ciclul de a interoga toate cele N drone o data:
    ciclu = N * t_schimb
Intervalul efectiv de actualizare al fiecarei drone = ciclu. Eroarea de
pozitie la receptor o masuram bagand acest interval ca strategie Periodic
in pipeline-ul din M2, pe traiectoriile reale (hold vs extrapolare).

Produce:
  1. Acoperire: cate drone apuci sa interoghezi intr-o fereastra W (vs SF).
  2. Eroare de pozitie vs SF, pentru N drone (plicul precizie-airtime).
"""
import os
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import canal
import reducere
import receptor as rec
import evaluare

AICI = os.path.dirname(os.path.abspath(__file__))
DIR_DATE = os.path.join(AICI, 'date')
DIR_REZ = os.path.join(AICI, 'rezultate')

# ---- parametri -----------------------------------------------------------

SF_LIST = list(range(7, 13))
N_LIST = [5, 10, 20, 50]
FERESTRE = [1.0, 3.0, 5.0]          # durate de fereastra de switch, secunde

PL_POLL = 4                          # poll jos: adresa + comanda
PAYLOADS = {'keyframe': 20, 'delta': 10}   # raspuns sus: GPS+VFR
GUARD = 0.010                        # turnaround + guard, secunde
BW = 125_000

SCENARII = ['linie', 'patrat', 'zigzag', 'hover']


# ---- model de canal / polling --------------------------------------------

def t_schimb(sf, pl_resp, pl_poll=PL_POLL, guard=GUARD, bw=BW):
    """Durata unui schimb complet poll->raspuns pentru o drona."""
    return canal.airtime(pl_poll, sf, bw) + canal.airtime(pl_resp, sf, bw) + guard

def ciclu(sf, n, pl_resp, **kw):
    """Timpul de a interoga toate cele N drone o data."""
    return n * t_schimb(sf, pl_resp, **kw)

def acoperire(sf, pl_resp, W, **kw):
    """Cate drone apuci sa interoghezi intr-o fereastra de durata W."""
    return int(W // t_schimb(sf, pl_resp, **kw))


# ---- eroare de pozitie prin pipeline-ul M2 -------------------------------

def incarca(scenariu):
    d = pd.read_csv(os.path.join(DIR_DATE, f'{scenariu}.csv'))
    return d[d['lat'].abs() > 0.001].reset_index(drop=True)

def eroare_la_interval(date, interval, mod='extrapolare'):
    """Eroarea de pozitie daca receptorul e actualizat la fiecare 'interval' s."""
    s = reducere.Periodic(interval)
    pachete = reducere.ruleaza(s, date)
    r = rec.Receptor(pachete, mod=mod)
    return evaluare.evalueaza(date, r)


# ---- rulare ---------------------------------------------------------------

def tabel():
    date = {s: incarca(s) for s in SCENARII}
    randuri = []
    for scen in SCENARII:
        for sf in SF_LIST:
            for n in N_LIST:
                for et, pl in PAYLOADS.items():
                    c = ciclu(sf, n, pl)
                    m = eroare_la_interval(date[scen], c, mod='extrapolare')
                    randuri.append({
                        'scenariu': scen,
                        'sf': sf,
                        'n_drone': n,
                        'payload': et,
                        'octeti': pl,
                        't_schimb_ms': round(t_schimb(sf, pl) * 1000, 1),
                        'ciclu_s': round(c, 2),
                        'acop_W3s': acoperire(sf, pl, 3.0),
                        'err_med_m': round(m['err_med'], 2),
                        'err_p95_m': round(m['err_p95'], 2),
                        'aoi_med_s': round(m['aoi_med'], 1),
                    })
    return pd.DataFrame(randuri)


def grafic_acoperire(df):
    """Curba 1: cate drone apuci sa interoghezi intr-o fereastra, vs SF."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for W in FERESTRE:
        y = [acoperire(sf, PAYLOADS['keyframe'], W) for sf in SF_LIST]
        ax.plot(SF_LIST, y, marker='o', label=f'fereastra {W:.0f} s')
    for n in (10, 50):
        ax.axhline(n, ls='--', color='gray', lw=0.8)
        ax.text(SF_LIST[0], n + 1, f'{n} drone', fontsize=8, color='gray')
    ax.set_xlabel('Spreading factor (raza mai mare -->)')
    ax.set_ylabel('Drone interogate in fereastra')
    ax.set_title('Acoperire pe canalul de rezerva (poll 4 B + raspuns 20 B)')
    ax.set_yscale('log')
    ax.legend()
    ax.grid(True, which='both', alpha=0.3)
    cale = os.path.join(DIR_REZ, 'fereastra_acoperire.png')
    fig.tight_layout(); fig.savefig(cale, dpi=120); plt.close(fig)
    return cale


def grafic_eroare(df, scenariu='zigzag', payload='keyframe'):
    """Curba 2: eroarea medie de pozitie vs SF, pentru fiecare N."""
    sub = df[(df['scenariu'] == scenariu) & (df['payload'] == payload)]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for n in N_LIST:
        s = sub[sub['n_drone'] == n].sort_values('sf')
        ax.plot(s['sf'], s['err_med_m'], marker='o', label=f'{n} drone')
    ax.axhspan(0, 5, color='green', alpha=0.08)
    ax.text(SF_LIST[0], 5.2, 'buget 5 m', fontsize=8, color='green')
    ax.set_xlabel('Spreading factor (raza mai mare -->)')
    ax.set_ylabel('Eroare medie de pozitie (m)')
    ax.set_title(f'Eroare vs SF pe canalul de rezerva ({scenariu}, raspuns {payload})')
    ax.set_yscale('log')
    ax.legend()
    ax.grid(True, which='both', alpha=0.3)
    cale = os.path.join(DIR_REZ, 'fereastra_eroare.png')
    fig.tight_layout(); fig.savefig(cale, dpi=120); plt.close(fig)
    return cale


if __name__ == '__main__':
    df = tabel()
    os.makedirs(DIR_REZ, exist_ok=True)
    cale_csv = os.path.join(DIR_REZ, 'fereastra.csv')
    df.to_csv(cale_csv, index=False)

    # rezumat in consola: zigzag, keyframe
    print('Schimb complet si ciclu de polling (raspuns keyframe 20 B):')
    print(f'{"SF":>3} | {"t_schimb":>9} | ' + ' '.join(f'ciclu N={n:<3}' for n in N_LIST))
    for sf in SF_LIST:
        rand = f'{sf:>3} | {t_schimb(sf, 20)*1000:7.1f}ms | '
        rand += ' '.join(f'{ciclu(sf, n, 20):8.1f}s' for n in N_LIST)
        print(rand)

    print()
    print('Acoperire (drone interogate intr-o fereastra, raspuns 20 B):')
    print(f'{"SF":>3} | ' + ' '.join(f'W={int(W)}s' for W in FERESTRE))
    for sf in SF_LIST:
        print(f'{sf:>3} | ' + ' '.join(f'{acoperire(sf,20,W):4d} ' for W in FERESTRE))

    print()
    print('Eroare medie de pozitie (zigzag, keyframe, extrapolare):')
    sub = df[(df['scenariu'] == 'zigzag') & (df['payload'] == 'keyframe')]
    print(f'{"SF":>3} | ' + ' '.join(f'N={n:<4}' for n in N_LIST))
    for sf in SF_LIST:
        s = sub[sub['sf'] == sf].sort_values('n_drone')
        print(f'{sf:>3} | ' + ' '.join(f'{v:5.1f}m' for v in s['err_med_m']))

    c1 = grafic_acoperire(df)
    c2 = grafic_eroare(df)
    print()
    print(f'Scris: {cale_csv}')
    print(f'Scris: {c1}')
    print(f'Scris: {c2}')
