import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import canal

print("Airtime pentru payload de 12 octeti, BW 125 kHz, CR 4/5:")
print(f"{'SF':>4} {'airtime (ms)':>14} {'pauza (s)':>12} "
      f"{'pach/ora':>10} {'interval (s)':>13}")
for sf in range(7, 13):
    t = canal.airtime(12, sf)
    p = canal.pauza_duty_cycle(t)
    n = canal.pachete_pe_ora(12, sf)
    print(f"{sf:>4} {t*1000:>14.1f} {p:>12.1f} {n:>10.1f} {3600/n:>13.1f}")

print("\nBuget de date utile (octeti/min), pentru diferite payload-uri:")
print(f"{'SF':>4}", end='')
for p in [8, 12, 20, 51]:
    print(f"{p:>10}B", end='')
print()
for sf in range(7, 13):
    print(f"{sf:>4}", end='')
    for p in [8, 12, 20, 51]:
        print(f"{canal.octeti_pe_minut(p, sf):>11.1f}", end='')
    print()
