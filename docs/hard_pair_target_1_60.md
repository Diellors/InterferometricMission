# Hard kalon pragun -1.60

Hard arriti **-1.6032123735871506**, nga -1.5996430696014277.
Medium mbetet -1.9303985722784058. Vlera më negative është më e mirë.
Vlerësimi i plotë dhe integrimi i matricave me tolerancë **1e-12** dhanë
të njëjtin fitness; të **40 satelitët** ruhen në secilën matje.

## Pse funksionoi kërkimi me çifte

Fillimisht LP me qeliza të mbrojtura rriti mbulimin e matjeve dytësore,
duke ruajtur të njëjtin minimum -1.5996430696014277. Gjendja me këtë
mbulim shtesë është arkivuar veçmas: e njëjta vlerë fitness nuk do të
thotë e njëjta formacion apo e njëjta hapësirë për lëvizje të ardhshme.

`mission/lp_pair_search.py` krijon një bashkësi të fundme gjendjesh të
realizueshme për secilin satelit. Për matjen më të dobët rendit qelizat
sipas mbulimit me 39 satelitët e tjerë, zgjedh 12 qelizat e para dhe 12
qeliza të rastësishme nga 138 pasueset. Për secilën provon dëshmitarin
LP më të afërt, dëshmitarin e katalogut dhe 4 objektiva linearë të
rastësishëm. Profilet e përsëritura hiqen; gjendja origjinale ruhet si
opsioni zero. Seed i përdorur është **8800**.

Për secilin çift satelitësh, algoritmi provon kombinimet e kandidatëve
njëkohësisht. Bitset-et ruajnë saktë baselines e satelitëve fiks,
baselines kandidat/fiks dhe baselines mes dy kandidatëve. NumPy 2
llogarit numrin e bitëve të ndezur për shumë kombinime njëkohësisht.
Funksioni objektiv dhe rrjeti i misionit nuk ndryshohen.

Lëvizja fituese ndryshon satelitët **12 dhe 15**, me indeksim nga zero,
duke zgjedhur opsionet **1 dhe 5**. Numrat përfundimtarë të mbulimit
janë **[2725, 2695, 2735]**, me pjesëtues 1681. Kandidati i pranuar
kontrollohet kundrejt numërimit inkremental dhe modelit të plotë.

Ekzekutimi i kodit të ruajtur riprodhoi vlerën pas **405 çifteve** dhe
**5121933 kombinimeve**, pastaj ndaloi sepse objektivi u arrit. Prototipi
paraprak kontrolloi të 780 çiftet, rreth 9.88 milionë kombinime, me të
njëjtin rezultat. Kërkimi është i saktë për kombinimet e shqyrtuara të
grupeve të fundme; nuk është provë për optimumin global të misionit.

Për N satelitë, deri në P kandidatë për satelit dhe B bitë për plan,
pjesa kryesore e krahasimit kushton rreth O(N² P² M ceil(B/64))
operacione fjalësh, ku M është numri i planeve në të gjitha matjet.
Vektorizimi përpunon një çift në një kohë. Ka edhe koston e gjenerimit
LP dhe përgatitjes së maskave; nuk trajtohet si kosto konstante.

## Riprodhimi

Nuk nevojitet GPU. Instalo varësitë opsionale me
`python -m pip install -r requirements-pair.txt`. Dosja e daljes duhet
të jetë e re.

```powershell
python scripts/run_lp_pair_search.py --start solutions/starts/hard_1_599643_headroom.json --output results/hard160-pair-reproduce --target -1.60 --seed 8800
python scripts/verify_solution.py solutions/hard.json
python -m unittest discover -s tests -q
```

Gjendja e mëparshme e publikuar ruhet në
`solutions/starts/hard_1_599643.json`; gjendja me mbulim shtesë ruhet në
`solutions/starts/hard_1_599643_headroom.json`. Komanda më sipër
riprodhon fazën fituese nga kjo gjendje e saktë, jo të gjithë kërkimin
eksplorues paraprak. Parametrat dhe gjurma ruhen në `solutions/hard.json`.

Testet krahasojnë çdo kombinim të disa formacioneve të vogla me modelin
e plotë, përfshirë satelitë që mbivendosen; krahasojnë kërkimin me një
enumerim shterues, kontrollojnë hyrjet dhe riprodhueshmërinë e LP-së,
dhe përfshijnë çiftin fitues si test regresioni.
