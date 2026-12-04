# Misioni interferometrik

Implementim i shkruar për këtë projekt: dinamika CR3BP, integrimi numerik,
propagimi linear i formacionit, numërimi i baselines dhe kërkim sipas satelitëve.
Modeli dhe vlerësuesi nuk importojnë kodin e implementimit të sfidës.
Shtesa opsionale LP përdor solverin GLOP të OR-Tools si bibliotekë të jashtme.

| Rasti | Orbita | Satelitë | Rrjeti | Variabla |
| --- | --- | --- | --- | --- |
| easy | DRO | 5 | 11 × 11 | 30 |
| medium | DRO | 40 | 21 × 21 | 240 |
| hard | HALO | 40 | 21 × 21 | 240 |

## Nisja në PyCharm ose terminal

Hap këtë folder si projekt dhe zgjidh një interpreter Python 3.11 ose më të ri.
Simulimi dhe optimizuesit SA, Tabu dhe ALNS përdorin bibliotekën standarde.
Varianti LP dhe testet e tij kërkojnë varësinë opsionale OR-Tools.
Për grafiqe instalo opsionalisht Matplotlib:

```bash
python -m pip install -r requirements.txt
python main.py --case easy --population 20 --generations 10
python main.py --config configs/easy.json --plot
python main.py --case all --population 5 --generations 1
```

Simulated Annealing është algoritmi standard. Varianti i mëparshëm mbetet
i zgjedhshëm me `--algorithm orbit`. Për SA, population tregon numrin e
kandidatëve fillestarë dhe të provave për çdo bllok; ka një zinxhir aktiv.
Pseudokodi, argumentet dhe kompleksiteti janë te `docs/annealing_algorithm.md`.

Për provën SA kundrejt variantit hibrid me përmirësim lokal dhe lëvizje të
dy satelitëve, shiko `docs/hybrid_algorithm.md` dhe `scripts/compare_hybrid.py`.

Kaggle dhe GPU nuk kërkohen. Implementimi aktual përdor CPU.
Në Kaggle klono repository-n dhe ekzekuto të njëjtat komanda;
për një kopje ekzistuese përdor git pull përpara ekzekutimit.
Nëse projekti është dataset, duhet përditësuar dataset-i.
Rezultatet shkruhen nën folderin e projektit, i cili duhet të jetë i shkrueshëm
(p.sh. /kaggle/working në Kaggle).

## Struktura

```text
mission/
  dynamics.py       # fusha CR3BP, Jacobiani, integrimi adaptiv RK4
  baselines.py      # rrjeti dhe diferencat e dallueshme
  problems.py       # tri rastet, propagimi, funksioni i objektivit
  optimizer.py      # kërkimi me gjendje orbitale të realizueshme
  annealing.py      # Simulated Annealing dhe arkivi i zgjidhjes më të mirë
  greedy.py         # ndërtimi greedy dhe përmirësimi lokal brenda një liste
  sampling.py       # drejtimet e kërkimit dhe kufizimet në tri matjet
  search_state.py   # përditësimi inkremental i baselines
  plotting.py       # grafiqet e formacionit dhe baselines
configs/            # parametrat për tri rastet
tests/              # teste numerike dhe kombinatorike
scripts/            # verifikimi i rezultateve
docs/               # modeli matematikor dhe kufizimet
results/            # rezultate lokale, të përjashtuara nga Git
main.py             # pika e nisjes në PyCharm
solve.py            # pikë alternative nisjeje
```

## Modeli

Vektori përmban të gjitha dx, pastaj dy, dz, dvx, dvy dhe dvz.
Pozicionet kufizohen në [-1,1], shpejtësitë në [-10,10].
Pozicionet relative propagohen me matricën e tranzicionit të gjendjes të
modelit të linearizuar rreth orbitës së anijes kryesore.

Në t=0, T dhe 2T projektojmë formacionin në XY, XZ dhe YZ.
Për çdo plan llogarisim diferencat e dallueshme të koordinatave në rrjet.
Fill factor është numri i këtyre diferencave pjesëtuar me (2G-1)^2.
Numërohen të dy drejtimet dhe diferenca zero për një rrjet jo bosh.

Objektivi është negativi i shumës më të vogël të tri fill factors në një
matje. Rezultati më negativ është më i mirë. Në dy matjet e fundit lejohet
shtrirje 1.23 herë, jo 1.23 në fuqi të numrit të periudhave.
Përjashtohen pikat me cilëndo koordinatë jashtë kubit të hapur (-1,1).

Parametrat e orbitave dhe përkufizimi i rasteve janë të dhënat hyrëse të
sfidës ESA SpOC 3. Nuk pretendojmë se i kemi zbuluar këto orbita.
Kodi i implementimit është shkruar këtu; kjo nuk nënkupton që algoritmet
matematikore ose tema e sfidës janë shpikje të projektit.
Historiku Git përmban versionin e mëparshëm që përdorte kod të jashtëm.

## Testimi dhe rezultatet

```bash
python -m unittest discover -s tests -v
python scripts/verify_solution.py results/annealing/easy/seed-42/easy.json
python Vizualization.py results/annealing/easy/seed-42/easy.json
```

Testet mbulojnë baselines, kufijtë e rrjetit, Jacobianin numerik,
zgjidhjen analitike të një ODE-je, konstantën e Jacobi-t, matricën e
tranzicionit kundrejt trajektoreve të perturbura, si dhe riprodhueshmërinë
dhe përzgjedhjen e optimizuesit.

Rezultatet SA ruhen në results/annealing/<case>/seed-<seed>/<case>.json.
Varianti orbit ruan rrugën results/<case>/seed-<seed>/<case>.json.
Rinisja me të njëjtin rast dhe seed mbishkruan rezultatin.
Parametrat CLI kanë përparësi mbi konfigurimin JSON.
JSON është format lokal, jo skedar i garantuar për dorëzim në portal.

Testet dhe ekzekutimet e shkurtra nuk provojnë optimum global ose përputhje
bit për bit me vlerësues të jashtëm. Formacioni përdor dinamikë relative
të linearizuar, jo integrim të plotë nonlinear për çdo satelit.

## Përmirësimi i cilësisë

Objektivat Medium <= -1.71 dhe Hard <= -1.50 u arritën fillimisht me SA.
Tabela tregon rekordet aktuale:

| Rasti | Fitness i verifikuar |
| --- | ---: |
| Medium | -1.9303985722784058 |
| Hard | -1.6032123735871506 |

Vektorët janë në `solutions/medium.json` dhe `solutions/hard.json`.
Për verifikimin, parametrat dhe përsëritjen e fazës finale shiko
`docs/achieved_targets.md`. Këto janë rezultate të ngrohta nga gjendje të
ruajtura, me punë kërkimi paraprak; nuk janë prova të optimumit global.

Për variantin greedy të zhvilluar për lëndën Dizajn dhe Analizë e Algoritmeve,
shiko `docs/greedy_algorithm.md`: përmban pseudokodin, invariantet, argumentin
e përfundimit dhe kompleksitetin. Mund ta ekzekutosh veçmas:

```bash
python scripts/run_greedy.py --case easy --pool-size 80 --max-evaluations 4000 --seed 42
```

Ky variant nuk zëvendëson automatikisht optimizuesin ekzistues.

Varianti orbital përdor më mirë rrjetin duke shmangur grumbullimin e formacionit
pranë qendrës. Funksioni i objektivit dhe normalizimi nuk janë ndryshuar.
Për Easy, kufiri matematikor është -0.142857142857, prandaj -1.5 nuk është i mundur.
Për krahasimin e matjeve shiko docs/quality_comparison.md.

Për të vazhduar nga një rezultat i ruajtur:

```bash
python main.py --algorithm annealing --case hard --population 20 --generations 1000 --seed 42 --resume results/hard/seed-42/hard.json
```

Ky është kërkim i ri që ruan kandidatin fillestar më të mirë, jo rikthim i
popullatës së mëparshme. Nëse rruga e daljes përputhet me hyrjen, rezultati
mbishkruhet vetëm pas përfundimit dhe rivlerësimit të kërkimit.

## Tabu Search

Hard u përmirësua me Grid-aware Tabu Search nga -1.505651398 në
-1.513979774. Rezultati i ri është në `solutions/hard.json`; rezultati
paraprak SA ruhet në `solutions/starts/hard_1_505651.json`.
Për algoritmin, buxhetin dhe përsëritjen shiko `docs/tabu_algorithm.md`.
Në këtë fazë Tabu, objektivat -1.515 dhe -1.55 nuk u arritën. Për përmirësimin vijues me ALNS shiko më poshtë.

```bash
python scripts/verify_solution.py solutions/hard.json
python scripts/run_tabu.py --start solutions/hard.json --target -1.55 --evaluations 10000 --seed 909
```

Kaluan 93 teste me `python -m unittest discover -s tests -q`.

## ALNS

ALNS e përmirësoi Hard nga -1.5139797739440808 në **-1.5223081499107673**.
Rezultati ALNS ruhet në `solutions/starts/hard_1_522308.json`; gjendja hyrëse ruhet në
`solutions/starts/hard_1_513979.json`. Konfigurimi fitues ndryshon 2–4 satelitë
dhe provon 16 kandidatë për çdo rindërtim. Kaluan 98 teste dhe rivlerësimi
me tolerancë orbitale 1e-12 dha të njëjtin fitness. -1.55 ende nuk është arritur.

Shiko `docs/alns_algorithm.md` dhe `docs/alns_experiments.csv` për të katër
provat, buxhetet dhe kufijtë e krahasimit. Faza fituese riprodhohet me:

```bash
python scripts/run_alns.py --start solutions/starts/hard_1_513979.json --evaluations 100000 --pool-size 16 --min-destroy 2 --max-destroy 4 --initial-temperature 0.001 --seed 1503 --output results/alns/reproduce-1503
python scripts/verify_solution.py solutions/hard.json
```

## Medium i përmirësuar

Medium arriti **-1.8875669244497324**, nga -1.7792980368828077.
ALNS dha -1.8851873884592505; një vazhdim SA dha rezultatin final.
Rezultati ruhet në `solutions/medium.json`, ndërsa të dyja gjendjet hyrëse
ruhen në `solutions/starts/`. Kaluan 103 teste dhe kontrolli me tolerancë
1e-12 dha të njëjtën vlerë. Kërkimi u ndal me kërkesën e përdoruesit.
Objektivi -2.0 nuk u arrit.

Shiko `docs/medium_refinement.md` për komandat e riprodhimit dhe
`docs/medium_target2_experiments.csv` për provat dhe ndërprerjet.

## Hard i përmirësuar me LP

Kërkimi i qelizave sipas fitimit të mbulimit, me realizueshmëri të kontrolluar
nga programimi linear, e përmirësoi Hard nga -1.5223081499107673 në
**-1.5365853658536586**. Modeli dhe funksioni i vlerësimit janë të njëjtë.
Të 40 satelitët ruhen në të tri matjet dhe kontrolli me tolerancë 1e-12
dha të njëjtin rezultat. Kaluan 108 teste në kopjen e izoluar të publikimit.

Rezultati aktual është në `solutions/hard.json`; gjendja fillestare ruhet
në `solutions/starts/hard_1_522308.json`. Shiko `docs/lp_grid_search.md`
për algoritmin, kufijtë dhe komandën e saktë të riprodhimit.

```bash
python -m pip install -r requirements-lp.txt
python scripts/run_lp_grid_search.py --start solutions/starts/hard_1_522308.json --output results/lp_grid_search/my-run
```

## Përmirësimet e 29 nëntorit 2026

Medium arriti **-1.9018441403926234** dhe Hard **-1.5508625817965496**.
Të dyja vlerat përputhen edhe me tolerancë integrimi 1e-12; të 40 satelitët
ruhen në secilën matje për të dy rastet. Objektivat Medium -1.90 dhe Hard
-1.55 janë kaluar.

Hard u përmirësua me vazhdime LP dhe me alternativa të reja të gjeneruara
nga objektiva lineare të rastësishme. Medium kaloi përmes një lëvizjeje me
fitness të barabartë, kërkimit LP dhe një faze përfundimtare ALNS me seed 7100.
Shiko `docs/refinement_2026_11_29.md` për prejardhjen dhe komandat e riprodhimit.

## Hard mbi pragun 1.57

Hard arriti **-1.5710886377156454**, nga -1.5508625817965496.
Vlerësimi i plotë dhe kontrolli me tolerancë integrimi 1e-12 përputhen;
të 40 satelitët ruhen në secilën matje. Medium mbetet -1.9018441403926234.

Kërkimi kombinoi ALNS, LP me lëvizje anësore dhe katalogë të ripërdorshëm,
pastaj një fazë përfundimtare ALNS me seed 8300. Shiko
`docs/hard_target_1_57.md` për hapat dhe komandën e riprodhimit.


Raundi i fundit arriti Hard **-1.5841760856632958** dhe Medium **-1.922070196311719**,
me 40 satelitë në secilën matje dhe verifikim RK4 me tolerancë 1e-12.
Metoda dhe komandat e riprodhimit janë te [rafinimi LP](docs/protected_lp_refinement.md).


Raundi pasues arriti Hard **-1.5996430696014277**. Pragu -1.60 nuk u arrit;
kërkimi u ndal me kërkesën e përdoruesit. Medium mbetet **-1.922070196311719**.
Shiko [rafinimin e Hard](docs/hard_refinement_1_599643.md) për verifikimin dhe riprodhimin.


Medium arriti **-1.9303985722784058**, duke kaluar pragun -1.93.
Hard mbetet **-1.5996430696014277**. Shiko [rafinimin e Medium](docs/medium_target_1_93.md)
për metodën, verifikimin dhe komandën e riprodhimit.


Hard tani arriti **-1.6032123735871506**, duke kaluar pragun -1.60 me
ndryshimin e dy satelitëve njëkohësisht. Medium mbetet **-1.9303985722784058**.
Shiko [kërkimin me çifte](docs/hard_pair_target_1_60.md) për metodën dhe riprodhimin.
