# Rafinimi me qeliza të mbrojtura

Ky raund përdori pragjet Hard ≤ -1.58 dhe Medium ≤ -1.92. Në këtë
funksion objektiv, vlera më negative është më e mirë.

| Rasti | Para raundit | Pas raundit |
|---|---:|---:|
| Hard | -1.5710886377156454 | -1.5841760856632958 |
| Medium | -1.9018441403926234 | -1.922070196311719 |

Të dy vektorët përfundimtarë ruajnë 40 satelitë në të tri matjet. Rezultatet
u rillogaritën me modelin e plotë dhe me matricat e tranzicionit të integruara
me tolerancë 1e-12; fitness mbeti identik. Ky është përmirësim i gjetur
numerikisht, pa garanci për optimumin global.

## Algoritmi

`mission/protected_lp_search.py` lëviz një satelit në një qelizë të re, duke
përdorur programim linear për të gjetur një gjendje fizike të realizueshme.
Kufizime shtesë ruajnë qelizat e satelitit në matjet e tjera. Modaliteti
`all` mbron të dy matjet e tjera; `weakest` mbron më të dobëtën prej tyre.
Katalogu përmban vetëm qeliza me një dëshmitar LP të realizueshëm.

Për secilin kandidat llogariten nga e para mbulimet reale. Pranimi kërkon
rritje leksikografike të tre numrave të mbulimit, të renditur në rritje
(leximin). Fitness është minus minimumi i këtyre numrave pjesëtuar me
1681 për Medium dhe Hard. Disa hapa përmirësojnë vetëm matjet dytësore;
këta hapa nuk raportohen si përmirësim i fitness. Në modalitetin `weakest`,
shuma e mbulimeve mund të ulet, megjithëse minimumi nuk përkeqësohet.

Për Medium, përveç pikës më të afërt LP, u provuan 16 objektiva linearë
të rastësishëm për qelizë, me seed 9100. Nga gjendja fillestare e arkivuar,
ekzekutimi i përsëritur prodhoi të njëjtën vlerë -1.922070196311719 pas
7 lëvizjeve të pranuara dhe 65935 thirrjeve LP.

Për Hard, mbrojtja e qelizave krijoi hapësirë në matjet dytësore. Pastaj
algoritmi ekzistues i kërkimit LP përmirësoi minimumin nga
-1.578227245687091 në -1.5841760856632958. Gjendja e saktë para këtij
hapi është arkivuar; komandat më poshtë riprodhojnë fazat përfundimtare,
jo të gjithë eksperimentet eksploruese paraprake.

## Riprodhimi

Instalo varësitë opsionale me `python -m pip install -r requirements-lp.txt`.
Dosjet e daljes duhet të jenë të reja.

```powershell
python scripts/run_lp_grid_search.py --start solutions/starts/hard_1_578227_protected.json --improvements 10 --lp-limit 75000 --output results/hard158-reproduce
python scripts/run_protected_lp.py --start solutions/starts/medium_1_913741_protected.json --output results/medium192-reproduce --target -1.92 --moves 80 --lp-limit 500000 --protection weakest --directions 16 --seed 9100
python scripts/verify_solution.py solutions/hard.json
python scripts/verify_solution.py solutions/medium.json
python -m unittest discover -s tests -q
```

Vektorët e mëparshëm janë ruajtur në `solutions/starts/hard_1_571088.json`
dhe `solutions/starts/medium_1_901844.json`. Metadatat dhe hapat e fazës
përfundimtare ruhen brenda skedarëve përkatës në `solutions`.
