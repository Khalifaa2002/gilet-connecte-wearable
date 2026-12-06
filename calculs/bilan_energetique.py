"""Bilan de conception TRAIL-VEST, pas des mesures physiques."""
import csv
from pathlib import Path
Vbat, V3, V18 = 3.7, 3.0, 1.8
eta3 = eta18 = 0.85  # hypothèses, à mesurer
Iq = 0.010
# 24 uA TMP117 + pont comptés au rail 3 V (majoration à rendement égal).
I3 = (250 + 24 + 30 + 3 + 10 + 3500*45/2000)/1000
# AFE ECG + BioZ annoncés : 85 + 158 uW. Budget majoré à 360 uW.
I18 = 0.200
Im = (3*50 + 5*25)/1800 + 0.003 # majoration : PSM ajouté sur tout le cycle
Ibase = (V3*I3/eta3 + V18*I18/eta18)/Vbat + Iq
Cnom, DoD, kT, kage = 150, 0.9, 0.75, 0.85
rows=[]
for name, modem, margin, cold in [('S1',0,1,False),('S2',Im,1,False),('S3',0,1.5,True),('S4',Im,1.5,True)]:
    cap=Cnom*DoD*(kT*kage if cold else 1)
    ibat=(Ibase+modem)*margin
    rows.append((name,I3,I18,modem,margin,ibat,cap,cap/ibat))
required=(Ibase+Im)*1.5*48/(DoD*kT*kage)
assert rows[-1][-1]>=48
with open(Path(__file__).with_name('autonomie.csv'),'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['scenario','I3_mA','I18_mA','Imodem_mA','marge','Ibat_mA','capacite_utilisable_mAh','autonomie_h']);w.writerows(rows)
for row in rows: print(row)
print(f'Capacite nominale minimale : {required:.2f} mAh')
