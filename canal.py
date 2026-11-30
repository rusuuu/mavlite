"""
Modelul canalului LoRa: airtime, duty cycle, capacitate.
Formula din Semtech AN1200.13, validata cu loratools.nl (potrivire < 0,1%).

Parametri configurabili: spreading factor, bandwidth, coding rate,
numar de sub-benzi folosite, procentul de duty cycle.
"""
import math

# valori implicite pentru EU868, sub-banda de 1%
BW_HZ = 125_000
CR = 1                   # 4/5
PREAMBUL = 8
CRC = True
HEADER_EXPLICIT = True
DUTY_CYCLE = 0.01
N_CANALE = 1


def airtime(payload_octeti, sf, bw=BW_HZ, cr=CR,
            preambul=PREAMBUL, crc=CRC, header=HEADER_EXPLICIT):
    """Durata unui pachet pe aer, in secunde."""
    t_simbol = (2 ** sf) / bw

    # low data rate optimization: obligatorie cand t_simbol > 16 ms
    de = 1 if t_simbol > 0.016 else 0
    ih = 0 if header else 1
    crc_b = 1 if crc else 0

    numarator = 8 * payload_octeti - 4 * sf + 28 + 16 * crc_b - 20 * ih
    numitor = 4 * (sf - 2 * de)
    n_payload = 8 + max(math.ceil(numarator / numitor) * (cr + 4), 0)

    t_preambul = (preambul + 4.25) * t_simbol
    t_payload = n_payload * t_simbol
    return t_preambul + t_payload


def pauza_duty_cycle(t_airtime, duty=DUTY_CYCLE, n_canale=N_CANALE):
    """
    Cat trebuie sa taca nodul dupa un pachet, in secunde.
    Cu mai multe sub-benzi, fiecare are propriul buget, deci nodul
    poate alterna intre ele si pauza efectiva scade proportional.
    """
    return t_airtime * (1 / duty - 1) / n_canale


def pachete_pe_ora(payload_octeti, sf, duty=DUTY_CYCLE,
                   n_canale=N_CANALE, **kw):
    """Numarul maxim de pachete pe ora pentru un singur nod."""
    t = airtime(payload_octeti, sf, **kw)
    return 3600 * duty * n_canale / t


def pachete_pe_minut(payload_octeti, sf, duty=DUTY_CYCLE,
                     n_canale=N_CANALE, **kw):
    return pachete_pe_ora(payload_octeti, sf, duty, n_canale, **kw) / 60


def octeti_pe_minut(payload_octeti, sf, duty=DUTY_CYCLE,
                    n_canale=N_CANALE, **kw):
    """Bugetul efectiv de date utile, in octeti pe minut."""
    return pachete_pe_minut(payload_octeti, sf, duty, n_canale, **kw) * payload_octeti


# ---- configuratii predefinite pentru comparatie -------------------------

CONFIGURATII = {
    # sub-banda M (868.0-868.6), cele 3 canale implicite: 1% in TOTAL
    'M, 1 canal':       dict(bw=125_000, duty=0.01, n_canale=1),
    # canale in sub-benzi distincte M + L + Q, fiecare cu 1% propriu
    'M+L+Q':            dict(bw=125_000, duty=0.01, n_canale=3),
    # sub-banda M cu DR6 (SF7/250 kHz)
    'M, BW 250':        dict(bw=250_000, duty=0.01, n_canale=1),
    # sub-banda P (869.4-869.65): 10% duty cycle, 500 mW ERP
    'P (10%)':          dict(bw=125_000, duty=0.10, n_canale=1),
    # P + celelalte sub-benzi
    'P + M+L+Q':        dict(bw=125_000, duty=0.13, n_canale=1),
}


def buget(payload_octeti, sf, config='baza'):
    """Octeti pe minut pentru o configuratie predefinita."""
    c = CONFIGURATII[config]
    return octeti_pe_minut(payload_octeti, sf,
                           duty=c['duty'], n_canale=c['n_canale'], bw=c['bw'])
