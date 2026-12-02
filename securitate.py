"""
M4: costul de securitate pe plicul precizie-airtime.

Canalul de rezerva (LoRa) e si canalul de control: pe el circula comanda de
schimbare de frecventa si telemetria de pe durata handover-ului. Daca nu e
autentificat, un atacator poate:
  - injecta telemetrie falsa (pozitii false de drona);
  - falsifica comanda de switch, desincronizand flota;
  - relua (replay) pachete vechi.

Apararea: un MAC (cod de autentificare) trunchiat pe fiecare pachet, plus un
contor anti-replay. MAC-ul mai lung = securitate mai tare, dar mai multi
octeti. Fiecare octet in plus creste airtime-ul, lungeste ciclul de polling,
si mareste eroarea de pozitie. Acest modul masoara acel cost, in metri.

Se construieste peste fereastra.py (acelasi model de polling si pipeline M2).
"""
import os
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import canal
import fereastra as fr

# ---- parametri de securitate ---------------------------------------------

MAC_LEN = [0, 4, 8, 16]      # octeti de MAC: 0 = fara securitate
CONTOR = 2                   # contor anti-replay, octeti (prezent cand mac>0)


def overhead(mac):
    """Octeti adaugati fiecarui pachet de stratul de securitate."""
    return mac + (CONTOR if mac > 0 else 0)


def t_schimb_sec(sf, pl_resp, mac):
    """
    Schimb complet cu securitate pe AMBELE directii: si poll-ul (jos), si
    raspunsul (sus) sunt autentificate, deci fiecare creste cu overhead(mac).
    """
    ovh = overhead(mac)
    return (canal.airtime(fr.PL_POLL + ovh, sf)
            + canal.airtime(pl_resp + ovh, sf)
            + fr.GUARD)


def ciclu_sec(sf, n, pl_resp, mac):
    return n * t_schimb_sec(sf, pl_resp, mac)


# ---- rulare ---------------------------------------------------------------

def tabel():
    date = {s: fr.incarca(s) for s in fr.SCENARII}
    randuri = []
    for scen in fr.SCENARII:
        for sf in fr.SF_LIST:
            for n in fr.N_LIST:
                for et, pl in fr.PAYLOADS.items():
                    for mac in MAC_LEN:
                        c = ciclu_sec(sf, n, pl, mac)
                        m = fr.eroare_la_interval(date[scen], c, mod='extrapolare')
                        randuri.append({
                            'scenariu': scen,
                            'sf': sf,
                            'n_drone': n,
                            'payload': et,
                            'octeti_util': pl,
                            'mac': mac,
                            'octeti_total': pl + overhead(mac),
                            'ciclu_s': round(c, 2),
                            'err_med_m': round(m['err_med'], 2),
                            'err_p95_m': round(m['err_p95'], 2),
                        })
    return pd.DataFrame(randuri)


def grafic_cost(df, scenariu='zigzag', payload='delta', n=50):
    """Eroare vs SF, cate o curba pentru fiecare lungime de MAC."""
    sub = df[(df.scenariu == scenariu) & (df.payload == payload) & (df.n_drone == n)]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for mac in MAC_LEN:
        s = sub[sub.mac == mac].sort_values('sf')
        et = 'fara securitate' if mac == 0 else f'MAC {mac} B'
        ax.plot(s['sf'], s['err_med_m'], marker='o', label=et)
    ax.axhspan(0, 5, color='green', alpha=0.08)
    ax.text(fr.SF_LIST[0], 5.2, 'buget 5 m', fontsize=8, color='green')
    ax.set_xlabel('Spreading factor (raza mai mare -->)')
    ax.set_ylabel('Eroare medie de pozitie (m)')
    ax.set_title(f'Costul securitatii ({scenariu}, {payload}, {n} drone)')
    ax.set_yscale('log')
    ax.legend()
    ax.grid(True, which='both', alpha=0.3)
    cale = os.path.join(fr.DIR_REZ, 'securitate_cost.png')
    fig.tight_layout(); fig.savefig(cale, dpi=120); plt.close(fig)
    return cale


def grafic_proportional(df, scenariu='zigzag', sf=7, n=50):
    """Bare: inflatia airtime-ului pe keyframe vs delta, pe lungimi de MAC."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    latime = 0.35
    x = range(len(MAC_LEN))
    for i, pl_tip in enumerate(['keyframe', 'delta']):
        pl = fr.PAYLOADS[pl_tip]
        y = [t_schimb_sec(sf, pl, mac) / t_schimb_sec(sf, pl, 0) for mac in MAC_LEN]
        ax.bar([xi + i * latime for xi in x], y, latime, label=pl_tip)
    ax.set_xticks([xi + latime / 2 for xi in x])
    ax.set_xticklabels([f'{m} B' if m else 'fara' for m in MAC_LEN])
    ax.axhline(1.0, color='gray', lw=0.8)
    ax.set_xlabel('Lungime MAC')
    ax.set_ylabel('Airtime relativ (x fata de fara securitate)')
    ax.set_title(f'Inflatia proportionala a airtime-ului (SF{sf})')
    ax.legend()
    ax.grid(True, axis='y', alpha=0.3)
    cale = os.path.join(fr.DIR_REZ, 'securitate_proportional.png')
    fig.tight_layout(); fig.savefig(cale, dpi=120); plt.close(fig)
    return cale


if __name__ == '__main__':
    df = tabel()
    os.makedirs(fr.DIR_REZ, exist_ok=True)
    cale_csv = os.path.join(fr.DIR_REZ, 'securitate.csv')
    df.to_csv(cale_csv, index=False)

    print('Cost de securitate pe zigzag, extrapolare, raspuns delta (10 B):')
    print(f'{"SF":>3} | ' + ' '.join(f'MAC{m}B'.rjust(8) for m in MAC_LEN) + '   (N=50)')
    sub = df[(df.scenariu == 'zigzag') & (df.payload == 'delta') & (df.n_drone == 50)]
    for sf in fr.SF_LIST:
        s = sub[sub.sf == sf].sort_values('mac')
        print(f'{sf:>3} | ' + ' '.join(f'{v:6.1f}m ' for v in s['err_med_m']))

    print()
    print('Inflatia airtime-ului la MAC 8 B (SF7):')
    for pl_tip in ['keyframe', 'delta']:
        pl = fr.PAYLOADS[pl_tip]
        r = t_schimb_sec(7, pl, 8) / t_schimb_sec(7, pl, 0)
        print(f'  {pl_tip:9} ({pl} B util): x{r:.2f}  '
              f'({pl} -> {pl + overhead(8)} octeti)')

    c1 = grafic_cost(df)
    c2 = grafic_proportional(df)
    print()
    print(f'Scris: {cale_csv}')
    print(f'Scris: {c1}')
    print(f'Scris: {c2}')
