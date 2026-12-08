# Ukrywanie transmisji w warstwie radiowej

Projekt zespołowy poświęcony **skrytej łączności radiowej** (ang. *covert
communication* / LPD/LPI) dla bezzałogowych statków powietrznych (UAV, platforma
PX4). Celem jest transmisja danych, która jest jednocześnie:

- **niezawodna** — odbiorca odtwarza dane z niskim BER,
- **skryta** — przeciwnik nie jest w stanie wykryć faktu nadawania ani
  przechwycić ukrytej informacji.

Projekt implementuje i porównuje **trzy algorytmy**, po jednym z każdej z trzech
kategorii opisanych w dokumencie `Projekt Zespołowy.pdf`:

| Algorytm | Kategoria | Mechanizm ukrycia |
|---|---|---|
| **GDSS** (Gaussian-Distributed Spread-Spectrum) | 1 — ukrycie faktu transmisji | maskowanie rozproszonego DSSS szumem gaussowskim |
| **FH-NU** (Frequency Hopping z niepewnością szumu) | 1 — ukrycie faktu transmisji | skoki częstotliwości + „ściana SNR" z niepewności szumu |
| **Dwuantenowy kanał 2×2** | 3 — scenariusz wielodronowy | ukryty kanał w różnicy faz między dwiema antenami |

---

## Struktura projektu

```
.
├─ Projekt Zespołowy.pdf              # nota projektowa z opisem algorytmów
├─ requirements.txt                   # biblioteki do instalacji przez pip
├─ Algorytm_1_GDSS/                   # Algorytm 1 (kat. 1) + symulacja lotu PX4
│   ├─ gdss_core.py                   # rdzeń: QPSK, rozpraszanie, maska GDSS
│   ├─ detectors.py                   # detektor momentowy przeciwnika
│   ├─ exp1_ber.py / exp2_gaussianity.py / exp3_detection.py
│   ├─ tune_gdss.py / run_tune.sh     # strojenie parametrów (N, SIGMA)
│   ├─ px4_gdss_link.py / rx_node.py / plot_px4.py   # łącze do PX4 (MAVLink/UDP)
│   └─ generate_report.py             # generator sprawozdania GDSS
├─ Algorytm_2_FH_NoiseUncertainty/    # Algorytm 2 (kat. 1)
│   ├─ fh_core.py                     # rdzeń: skoki, detektor wardena, optymalizacja
│   ├─ exp1_ber.py                    # BER + odporność na jamming
│   ├─ exp2_covert.py                 # wykrywalność u wardena (ściana SNR)
│   └─ exp3_optimize.py               # optymalizacja naprzemienna + dobór M
├─ Algorytm_3_Dwuantenowy_2x2/        # Algorytm 3 (kat. 3)
│   ├─ twoant_core.py                 # rdzeń: ukryty kanał fazowy, Eve, anti-jam
│   ├─ exp1_covert_ber.py             # BER ukrytego kanału
│   ├─ exp2_interception.py           # odporność na przechwycenie
│   └─ exp3_antijam.py                # strojenie odporności na jamming (Lc)
└─ Sprawozdania/
    ├─ Sprawozdanie_GDSS.docx
    ├─ Sprawozdanie_Porownanie_3_Algorytmow.docx
    └─ generate_report_porownanie.py  # generator sprawozdania porównawczego
```

---

## Wymagane oprogramowanie

- **Python 3.9+** (projekt testowany na Pythonie 3.13).
- **pip** — menedżer pakietów Pythona.
- Biblioteki Pythona z `requirements.txt` (`numpy`, `scipy`, `matplotlib`,
  `pandas`, `python-docx`, `pymavlink`).
- *(opcjonalnie, tylko dla części lotniczej GDSS)* symulator **PX4 SITL**
  (np. z jMAVSim lub Gazebo) udostępniający MAVLink na `udp:14540`. Część
  czysto symulacyjna (eksperymenty i strojenie) **nie wymaga** PX4.

Projekt był rozwijany i uruchamiany pod **WSL (Ubuntu)**, ale działa też
natywnie na Windows i Linux.

---

## Instalacja

Zalecane środowisko wirtualne:

```bash
# Linux / WSL / macOS
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

```powershell
# Windows PowerShell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Jeśli brakuje modułu `venv` w Ubuntu:
`sudo apt update && sudo apt install -y python3-venv python3-pip`

---

## Uruchamianie

Każdy algorytm jest samodzielny — skrypty uruchamia się **z wnętrza jego
katalogu** (importują sąsiednie moduły). Każdy eksperyment zapisuje wykresy
`.png` (oraz, gdzie dotyczy, pliki `.csv`).

### Algorytm 1 — GDSS
```bash
cd Algorytm_1_GDSS
python exp1_ber.py           # BER vs SNR, koszt GDSS vs DSSS
python exp2_gaussianity.py   # gaussowość sygnału (KS, kurtoza)
python exp3_detection.py     # wykrywalność Pd detektorem momentowym
python tune_gdss.py --help   # strojenie parametrów N, SIGMA
# bash run_tune.sh           # wygodny wrapper strojenia pod WSL
```

### Algorytm 2 — FH z niepewnością szumu
```bash
cd Algorytm_2_FH_NoiseUncertainty
python exp1_ber.py           # BER + odporność na jamming
python exp2_covert.py        # wykrywalność u wardena / ściana SNR
python exp3_optimize.py      # optymalizacja naprzemienna + dobór M
```

### Algorytm 3 — Dwuantenowy kanał 2×2
```bash
cd Algorytm_3_Dwuantenowy_2x2
python exp1_covert_ber.py    # BER ukrytego kanału
python exp2_interception.py  # odporność na przechwycenie (Eve)
python exp3_antijam.py       # strojenie odporności na jamming (Lc)
```

### Generowanie sprawozdań (.docx)
```bash
cd Sprawozdania
python generate_report_porownanie.py   # sprawozdanie porównawcze 3 algorytmów
```

### (opcjonalnie) Symulacja lotu PX4 — tylko GDSS
Wymaga uruchomionego PX4 SITL. W dwóch terminalach:
```bash
cd Algorytm_1_GDSS
python rx_node.py            # odbiornik-przeciwnik (nasłuch UDP 5005)
python px4_gdss_link.py      # lot drona + wysyłanie ramek GDSS/DSSS
python plot_px4.py           # wykres BER/wykrywalność vs odległość
```

---

## Uwagi

- Wyniki (`.png`, `.csv`, `.docx`) są wersjonowane w repozytorium jako materiał
  do sprawozdań. Można je w każdej chwili wygenerować ponownie, uruchamiając
  odpowiednie skrypty.
- Plik `.gitignore` pomija cache Pythona, środowiska wirtualne i pliki
  systemowe.
