# Hard: -1.5996430696014277

Hard u përmirësua nga -1.5841760856632958 në **-1.5996430696014277**.
Medium mbetet -1.922070196311719. Në këtë problem, vlera më negative
është më e mirë. Pragu -1.60 nuk u arrit; përdoruesi kërkoi ndalimin
e kërkimit në këtë vlerë. Nuk pretendohet optimum global.

## Metoda dhe verifikimi

Kërkimi kombinoi LP me qeliza të mbrojtura dhe faza pa mbrojtje, me
renditje të rastësishme të satelitëve. Modaliteti i ri `none` lejon
ndryshimin e qelizave në të dy matjet e tjera, ndërsa pranimi leximin
vazhdon të ruajë minimumin e mbulimit. `--shuffle-satellites` përdor
seed për një renditje të riprodhueshme.

`--skip-infeasible` ndalon objektivat e tjera për të njëjtin domen
kur LP raporton INFEASIBLE: ndryshimi i objektivit nuk ndryshon
realizueshmërinë e kufizimeve. Dështimet e rikuperimit numerik nuk
trajtohen si provë e parealizueshmërisë.

Tabelat e futjes llogarisin saktë mbulimin e një kandidati në secilën
matje. Vetëm lëvizja e pranuar rindërton gjendjen inkrementale; numrat
kontrollohen kundrejt tabelave dhe rezultati final kundrejt modelit të
plotë. Testet kontrollojnë edhe që rindërtimi kryhet vetëm për lëvizjet
e pranuara dhe që një seed jep të njëjtin rezultat.

Fazat paraprake arritën -1.5901249256395005 dhe më pas
-1.5984533016061868. Faza përfundimtare LP me mbrojtjen e matjes tjetër
më të dobët arriti -1.5996430696014277, me seed 12200 dhe 200000 thirrje
LP si kufi. Hapat që rritin vetëm mbulimin dytësor nuk raportohen si
përmirësim i fitness.

Vektori përfundimtar u rivlerësua me modelin e plotë dhe me integrim të
matricave të tranzicionit me tolerancë **1e-12**. Fitness mbeti identik;
**40 satelitë** ruhen në secilën nga të tri matjet. Kaluan **135 teste
lokale**, përfshirë testet e metodës së re.

Eksperimentet shtesë me ALNS, lëvizje anësore dhe rreth 9.88 milionë
kombinime çiftesh nuk kaluan këtë vlerë. Eksperimenti me tri ndërrime
u ndërpre me kërkesën e përdoruesit; nuk pretendohet kërkim i përfunduar.

## Riprodhimi i fazës përfundimtare

Instalo varësitë opsionale me `python -m pip install -r requirements-lp.txt`.
Dosja e daljes duhet të jetë e re. Vektori fillestar i arkivuar është
gjendja e saktë para fazës përfundimtare; kjo komandë nuk përsërit të
gjithë eksperimentet paraprake.

```powershell
python scripts/run_protected_lp.py --start solutions/starts/hard_1_598453.json --output results/hard1599643-reproduce --target -1.60 --moves 60 --lp-limit 200000 --protection weakest --directions 8 --seed 12200
python scripts/verify_solution.py solutions/hard.json
python -m unittest discover -s tests -q
```

Vektori i mëparshëm ruhet në `solutions/starts/hard_1_584176.json`.
Gjurmët e fazës përfundimtare ruhen në `solutions/hard.json`.
