#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generuje sprawozdanie w formacie .docx z wynikow eksperymentow GDSS vs DSSS."""

import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Sprawozdanie_GDSS.docx")


def img(path):
    return os.path.join(HERE, path)


def add_fig(doc, path, caption, width=6.2):
    if os.path.exists(img(path)):
        doc.add_picture(img(path), width=Inches(width))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        c = doc.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = c.add_run(caption)
        run.italic = True
        run.font.size = Pt(9)
    else:
        doc.add_paragraph(f"[BRAK PLIKU: {path}]")


def add_table(doc, header, rows, bold_col0=False):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Light Grid Accent 1"
    hdr = t.rows[0].cells
    for i, h in enumerate(header):
        hdr[i].text = h
        for p in hdr[i].paragraphs:
            for r in p.runs:
                r.bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
            if bold_col0 and i == 0:
                for p in cells[i].paragraphs:
                    for r in p.runs:
                        r.bold = True
    return t


doc = Document()

# ----- styl bazowy -----
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)

# ----- strona tytulowa -----
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("Skryta transmisja danych telemetrycznych UAV\n"
                  "metodą GDSS (Gaussian-Disguised Spread Spectrum)")
r.bold = True
r.font.size = Pt(18)

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
rs = sub.add_run("Analiza niezawodności (BER), gaussowości i wykrywalności\n"
                 "oraz strojenie parametrów algorytmu")
rs.font.size = Pt(12)
rs.italic = True

doc.add_paragraph()

# ================= 1. Wstep i cel =================
doc.add_heading("1. Cel i zakres pracy", level=1)
doc.add_paragraph(
    "Celem pracy było opracowanie i dostrojenie metody skrytej transmisji danych "
    "z bezzałogowego statku powietrznego (UAV, platforma PX4) do stacji naziemnej. "
    "Łączność ma spełniać jednocześnie dwa, wzajemnie konkurujące, wymagania:")
doc.add_paragraph(
    "niezawodność – odbiorca odtwarza dane z możliwie najniższą stopą błędu bitowego "
    "(BER);", style="List Bullet")
doc.add_paragraph(
    "skrytość (LPI, low probability of intercept) – obserwator postronny nie jest w "
    "stanie stwierdzić, że transmisja w ogóle się odbywa, ponieważ sygnał jest "
    "nieodróżnialny od szumu termicznego.", style="List Bullet")
doc.add_paragraph(
    "Jako punkt odniesienia przyjęto klasyczne rozpraszanie widma DSSS. Metoda GDSS "
    "rozszerza DSSS o maskowanie gaussowskie, które upodabnia rozkład sygnału do szumu "
    "normalnego, zachowując możliwość poprawnego odbioru po stronie uprawnionego "
    "odbiornika dysponującego sekwencją rozpraszającą (PN).")

# ================= 2. Metoda =================
doc.add_heading("2. Opis metody", level=1)
doc.add_paragraph(
    "Łańcuch nadawczy obejmuje: modulację QPSK danych, rozproszenie każdego symbolu "
    "sekwencją pseudolosową PN o długości N (współczynnik rozpraszania), maskowanie "
    "gaussowskie oraz normalizację mocy. Maskowanie polega na dodaniu do każdego chipa "
    "składowej o rozkładzie półnormalnym, skierowanej zgodnie ze znakiem chipa, o "
    "odchyleniu standardowym SIGMA. Odbiornik odtwarza symbole przez despreading "
    "(korelację z tą samą sekwencją PN) i demodulację QPSK.")
doc.add_paragraph(
    "Kluczowe parametry strojenia to N (współczynnik rozpraszania) oraz SIGMA (siła "
    "maski gaussowskiej). Zwiększanie SIGMA upodabnia sygnał do szumu (poprawia "
    "skrytość), ale podnosi koszt energetyczny transmisji (pogarsza BER). Zwiększanie N "
    "obniża BER (zysk przetwarzania) i dodatkowo wspiera skrytość.")

# ================= 3. Usuniety blad =================
doc.add_heading("3. Diagnostyka i usunięta usterka implementacji", level=1)
doc.add_paragraph(
    "W trakcie analizy wykryto krytyczny błąd w module modulatora QPSK. Bity były "
    "przechowywane jako liczby 8-bitowe bez znaku (uint8), a wyrażenie 1 − 2·b dla "
    "bitu równego 1 powodowało przepełnienie arytmetyki (wynik 255 zamiast −1). "
    "W konsekwencji każdy bit o wartości 1 był modulowany z odwróconym znakiem, a stopa "
    "błędu utrzymywała się na poziomie ~0,5–0,75 niezależnie od stosunku sygnału do "
    "szumu. Po rzutowaniu bitów na typ zmiennoprzecinkowy przed operacjami "
    "arytmetycznymi łańcuch transmisyjny działa poprawnie (BER maleje wraz ze wzrostem "
    "SNR). Poprawka jest warunkiem koniecznym dla wszystkich dalszych wyników.")

# ================= 4. Strojenie =================
doc.add_heading("4. Strojenie parametrów", level=1)
doc.add_paragraph(
    "Przeprowadzono systematyczne przeszukiwanie siatki parametrów (N, SIGMA). Dla "
    "każdej konfiguracji wyznaczono metodą Monte Carlo: koszt w dB względem DSSS (dla "
    "docelowego BER = 10⁻²), nadwyżkową kurtozę i statystykę Kołmogorowa–Smirnowa "
    "(miary gaussowości) oraz prawdopodobieństwo wykrycia Pd przez detektor momentowy "
    "(przy założonym prawdopodobieństwie fałszywego alarmu Pfa = 0,01, w najgorszym "
    "przypadku po rzędzie momentu dobieranym przez przeciwnika).")

add_fig(doc, "tune_gdss.png",
        "Rys. 1. Przegląd przestrzeni parametrów: koszt [dB], wykrywalność Pd oraz "
        "|kurtoza| w funkcji SIGMA dla N = 64/128/256 oraz wykres kompromisu koszt–Pd.")
doc.add_paragraph()
add_fig(doc, "tune_hi_sigma.png",
        "Rys. 2. Dobór optymalnego SIGMA dla N = 256. Przy SIGMA ≈ 42–48 "
        "prawdopodobieństwo wykrycia spada do poziomu Pfa, a kurtoza do zera, przy "
        "zerowym BER w punkcie pracy.")

doc.add_paragraph(
    "Stwierdzono, że koszt energetyczny maskowania nasyca się na poziomie ok. 1,9–2,1 "
    "dB i nie rośnie nieograniczenie wraz z SIGMA, co pozwala dobrać SIGMA dostatecznie "
    "duże dla pełnej skrytości bez istotnej utraty niezawodności. Dotychczas stosowana "
    "wartość SIGMA = 5 była zbyt mała (Pd ≈ 0,9 – sygnał łatwo wykrywalny).")

doc.add_paragraph("Wybrane punkty charakterystyczne (N = 256):")
add_table(doc,
          ["SIGMA", "BER (punkt pracy)", "Koszt [dB]", "Pd", "Kurtoza"],
          [["4", "0", "+1,50", "0,98", "−0,48"],
           ["10", "0", "+1,87", "0,31", "−0,19"],
           ["22", "0", "+1,80", "0,03", "−0,10"],
           ["42", "0", "+1,96", "0,02", "−0,05"],
           ["48", "0", "+1,88", "0,01", "−0,002"]])

doc.add_paragraph()
p = doc.add_paragraph()
p.add_run("Dobrane parametry optymalne: ").bold = True
p.add_run("N = 256, SIGMA = 48 (najniższy BER przy pełnej skrytości).")

# ================= 5. Wyniki: BER =================
doc.add_heading("5. Wyniki – niezawodność (BER)", level=1)
doc.add_paragraph(
    "Zmierzono zależność BER od stosunku sygnału do szumu na chip. Krzywa GDSS podąża "
    "za krzywą DSSS i za charakterystyką teoretyczną. Koszt skrytości wyznaczony na "
    "poziomie BER = 10⁻² wynosi:")
add_table(doc, ["Metoda", "SNR dla BER = 10⁻²"],
          [["DSSS", "−10,75 dB"], ["GDSS", "−8,63 dB"],
           ["Koszt GDSS", "+2,12 dB"]], bold_col0=True)
doc.add_paragraph()
add_fig(doc, "exp1_ber.png",
        "Rys. 3. Stopa błędu bitowego BER w funkcji SNR na chip (N = 64). "
        "GDSS kosztuje jedynie 2,12 dB względem klasycznego DSSS.")

# ================= 6. Wyniki: gaussowosc =================
doc.add_heading("6. Wyniki – gaussowość sygnału", level=1)
doc.add_paragraph(
    "Oceniono, na ile rozkład sygnału upodabnia się do szumu normalnego. Nadwyżkowa "
    "kurtoza szumu gaussowskiego wynosi 0. DSSS daje rozkład dwupunktowy (kurtoza −2), "
    "natomiast GDSS jest praktycznie nieodróżnialny od szumu.")
add_table(doc, ["Sygnał", "Statystyka KS", "Nadwyżkowa kurtoza"],
          [["Szum (odniesienie)", "0,0015", "+0,005"],
           ["DSSS", "0,3415", "−2,000"],
           ["GDSS (N = 256, σ = 48)", "0,0059", "−0,042"]], bold_col0=True)
doc.add_paragraph()
add_fig(doc, "exp2_gaussianity.png",
        "Rys. 4. Histogramy (góra) i wykresy kwantyl–kwantyl QQ (dół) dla szumu, DSSS "
        "i GDSS. Rozkład GDSS pokrywa się z rozkładem normalnym – sygnał jest "
        "statystycznie nieodróżnialny od szumu.")

# ================= 7. Wyniki: wykrywalnosc =================
doc.add_heading("7. Wyniki – wykrywalność (skrytość)", level=1)
doc.add_paragraph(
    "Zasymulowano przeciwnika wyposażonego w detektor momentowy, skalibrowany na szumie "
    "przy Pfa = 0,01. Prawdopodobieństwo wykrycia DSSS rośnie do ~1,0 wraz z siłą "
    "sygnału (transmisja zawsze wykrywalna), natomiast GDSS pozostaje na poziomie "
    "Pd ≈ 0,01 = Pfa na całym zakresie SNR – przeciwnik wykrywa go tak rzadko, jak myli "
    "się na czystym szumie.")
add_table(doc, ["N", "DSSS – max Pd", "GDSS – max Pd"],
          [["64", "1,00", "0,02"],
           ["128", "1,00", "0,03"],
           ["256", "0,98", "0,01"]], bold_col0=True)
doc.add_paragraph()
add_fig(doc, "exp3_detection.png",
        "Rys. 5. Prawdopodobieństwo wykrycia Pd w funkcji SNR dla N = 64/128/256. "
        "Linia przerywana oznacza poziom Pfa. GDSS pozostaje niewykrywalny.")

# ================= 8. Podsumowanie =================
doc.add_heading("8. Podsumowanie i wnioski", level=1)
doc.add_paragraph(
    "Po usunięciu usterki implementacji oraz dostrojeniu parametrów metoda GDSS "
    "osiąga wszystkie założone cele jednocześnie:")
doc.add_paragraph("zerowa stopa błędu BER w punkcie pracy (jak DSSS);",
                  style="List Bullet")
doc.add_paragraph("koszt skrytości ograniczony do ok. 2 dB;", style="List Bullet")
doc.add_paragraph("rozkład nieodróżnialny od szumu (kurtoza ≈ 0, KS ≈ wartość szumu);",
                  style="List Bullet")
doc.add_paragraph("prawdopodobieństwo wykrycia na poziomie fałszywego alarmu "
                  "(Pd ≈ 0,01), czyli skuteczna niewykrywalność.", style="List Bullet")

doc.add_paragraph("Zbiorcze porównanie DSSS i dostrojonego GDSS:")
add_table(doc,
          ["Metryka", "DSSS", "GDSS (N=256, σ=48)", "Szum"],
          [["BER w punkcie pracy", "0", "0", "—"],
           ["Koszt względem DSSS", "—", "+2,12 dB", "—"],
           ["Kurtoza", "−2,00", "−0,04", "≈0,00"],
           ["Statystyka KS", "0,34", "0,006", "0,0015"],
           ["Wykrywalność Pd", "≈1,0", "0,01", "— (Pfa=0,01)"]],
          bold_col0=True)

doc.add_paragraph()
doc.add_paragraph(
    "Wniosek końcowy: dostrojona metoda GDSS zapewnia niezawodną, a zarazem skrytą "
    "transmisję telemetrii UAV – sygnał jest poprawnie odbierany, a jednocześnie "
    "statystycznie nieodróżnialny od szumu i niewykrywalny przez detektor momentowy, "
    "kosztem jedynie około 2 dB budżetu energetycznego łącza.")

doc.save(OUT)
print("Zapisano:", OUT)
