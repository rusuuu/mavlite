import os
import pandas as pd
import canal

RADACINA = os.path.dirname(os.path.abspath(__file__))
df = pd.read_csv(os.path.join(RADACINA, 'rezultate', 'reducere.csv'))

PAYLOAD = {'hold': 8, 'extrapolare': 12}

for nume_config in canal.CONFIGURATII:
    print(f"\n{'='*78}")
    print(f"CONFIGURATIE: {nume_config}")
    print('='*78)

    for scenariu in ['linie', 'patrat', 'zigzag']:
        print(f"\n--- {scenariu} ---")
        print(f"{'SF':>4} {'buget B/min':>12} {'cea mai buna configuratie':<34} "
              f"{'err_med':>9} {'err_p95':>9}")
        sub = df[df['scenariu'] == scenariu]

        for sf in range(7, 13):
            fezabile = []
            for _, r in sub.iterrows():
                p = PAYLOAD[r['mod_receptor']]
                posibil = canal.buget(p, sf, nume_config) / p
                if r['pachete_pe_min'] <= posibil:
                    fezabile.append(r)

            buget_afisat = canal.buget(12, sf, nume_config)
            if not fezabile:
                print(f"{sf:>4} {buget_afisat:>12.1f} {'(nimic nu incape)':<34}")
                continue

            best = min(fezabile, key=lambda r: r['err_med'])
            nume = (f"{best['strategie']} {best['parametru']:.0f}"
                    f"{best['unitate']} ({best['mod_receptor'][:5]})")
            print(f"{sf:>4} {buget_afisat:>12.1f} {nume:<34} "
                  f"{best['err_med']:>9.2f} {best['err_p95']:>9.2f}")
