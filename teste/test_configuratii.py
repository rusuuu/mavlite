import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import canal

PAYLOAD = 12

print(f"Buget (octeti/min) pentru payload de {PAYLOAD} octeti:\n")
print(f"{'SF':>4}", end='')
for nume in canal.CONFIGURATII:
    print(f"{nume:>14}", end='')
print()

for sf in range(7, 13):
    print(f"{sf:>4}", end='')
    for nume in canal.CONFIGURATII:
        print(f"{canal.buget(PAYLOAD, sf, nume):>14.1f}", end='')
    print()

print("\nCastigul fata de sub-banda M cu un canal:\n")
print(f"{'SF':>4}", end='')
for nume in canal.CONFIGURATII:
    print(f"{nume:>14}", end='')
print()
for sf in range(7, 13):
    baza = canal.buget(PAYLOAD, sf, 'M, 1 canal')
    print(f"{sf:>4}", end='')
    for nume in canal.CONFIGURATII:
        print(f"{canal.buget(PAYLOAD, sf, nume)/baza:>13.1f}x", end='')
    print()
