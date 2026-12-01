# Medium: pragu -1.93

Medium u përmirësua nga **-1.922070196311719** në
**-1.9303985722784058**, duke kaluar pragun -1.93. Vlera më negative
është më e mirë. Hard mbetet -1.5996430696014277.

## Metoda dhe verifikimi

Rezultati u arrit me algoritmin ekzistues LP me qeliza të mbrojtura dhe
pranim leximin (`mission/protected_lp_search.py`). Modaliteti `weakest`
mbron qelizën e satelitit në matjen tjetër më të dobët, ndërsa lejon
ndryshimin e matjes tjetër. Renditja e satelitëve përzihet me seed
14000; për çdo qelizë provohet zgjidhja më e afërt dhe 16 objektiva
linearë të rastësishëm. Domenet e deklaruara INFEASIBLE nuk provohen
përsëri me objektiva të tjerë.

Funksioni objektiv mbetet i njëjtë. Tabelat e futjes llogarisin saktë
mbulimin e kandidatit; gjendjet e pranuara kontrollohen kundrejt tyre,
dhe vektori final rivlerësohet me modelin e plotë. Hapat që përmirësojnë
vetëm mbulimin dytësor nuk paraqiten si përmirësime të fitness.

Rivlerësimi me tolerancë integrimi **1e-12** dha saktësisht të njëjtin
fitness. Të **40 satelitët** ruhen në secilën nga tri matjet. Ky është
rezultat i gjetur numerikisht, pa pretendim për optimumin global.

## Riprodhimi

Instalo varësitë opsionale me `python -m pip install -r requirements-lp.txt`.
Gjendja fillestare e saktë ruhet në
`solutions/starts/medium_1_922070.json`; dosja e daljes duhet të jetë e re.

```powershell
python scripts/run_protected_lp.py --start solutions/starts/medium_1_922070.json --output results/medium193-reproduce --target -1.93 --moves 60 --lp-limit 250000 --protection weakest --directions 16 --seed 14000 --shuffle-satellites --skip-infeasible
python scripts/verify_solution.py solutions/medium.json
python -m unittest discover -s tests -q
```

Vektori final dhe gjurmët e lëvizjeve ruhen në `solutions/medium.json`.
Përmbledhja e verifikuar përditësohet në `solutions/summary.json`.
