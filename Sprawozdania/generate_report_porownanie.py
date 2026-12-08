#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generuje sprawozdanie DOCX z dwóch nowych algorytmów (FH-NU, dwuantenowy 2x2)
oraz porównanie trzech algorytmów ukrywania transmisji (GDSS, FH-NU, 2x2).
Tworzy też wykres zbiorczy porownanie.png.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
A1 = os.path.join(ROOT, "Algorytm_1_GDSS")
A2 = os.path.join(ROOT, "Algorytm_2_FH_NoiseUncertainty")
A3 = os.path.join(ROOT, "Algorytm_3_Dwuantenowy_2x2")
OUT = os.path.join(HERE, "Sprawozdanie_Porownanie_3_Algorytmow.docx")


# ---------- wykres zbiorczy ----------
def make_comparison_plot():
    names = ["GDSS\n(kat.1)", "FH-NU\n(kat.1)", "2x2 fazowy\n(kat.3)"]
    snr_ber = [-16.9, 7.3, 4.8]          # SNR progowy BER=1e-2 (patrz podpis)
    detect = [1e-2, 1e-3, 7e-78]         # metryka sukcesu przeciwnika (niżej=lepiej)

    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    c = ["#2a6", "#36c", "#c63"]
    ax[0].bar(names, snr_ber, color=c)
    ax[0].axhline(0, color="k", lw=0.8)
    ax[0].set_ylabel("SNR progowy dla BER=1e-2 [dB]")
    ax[0].set_title("Niezawodność (niżej = lepiej)")
    for i, v in enumerate(snr_ber):
        ax[0].text(i, v + (0.6 if v >= 0 else -1.5), f"{v:.1f} dB", ha="center")
    ax[0].grid(True, axis="y")

    ax[1].bar(names, detect, color=c)
    ax[1].set_yscale("log")
    ax[1].set_ylabel("prawdopodob. sukcesu przeciwnika")
    ax[1].set_title("Ukrycie (niżej = lepiej)")
    labels = ["Pd=0,01", "Pd<1e-3", "P_przech.≈7e-78"]
    for i, (v, t) in enumerate(zip(detect, labels)):
        ax[1].text(i, v * 3, t, ha="center", fontsize=9)
    ax[1].grid(True, axis="y", which="both")
    plt.tight_layout()
    p = os.path.join(HERE, "porownanie.png")
    plt.savefig(p, dpi=130)
    return p


# ---------- helpers docx ----------
def add_fig(doc, path, caption, width=6.2):
    if os.path.exists(path):
        doc.add_picture(path, width=Inches(width))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cp.add_run(caption); r.italic = True; r.font.size = Pt(9)
    else:
        doc.add_paragraph(f"[BRAK PLIKU: {path}]")

def add_table(doc, header, rows):
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Light Grid Accent 1"
    for i, h in enumerate(header):
        t.rows[0].cells[i].text = h
        for p in t.rows[0].cells[i].paragraphs:
            for rr in p.runs: rr.bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = str(v)


# ---------- budowa dokumentu ----------
cmp_png = make_comparison_plot()
doc = Document()
doc.styles["Normal"].font.name = "Calibri"
doc.styles["Normal"].font.size = Pt(11)

t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("Ukrywanie transmisji w warstwie radiowej\n"
              "Sprawozdanie z implementacji dwóch kolejnych algorytmów\n"
              "oraz porównanie trzech metod"); r.bold = True; r.font.size = Pt(17)
s = doc.add_paragraph(); s.alignment = WD_ALIGN_PARAGRAPH.CENTER
rs = s.add_run("FH z niepewnością szumu (kat. 1) · Dwuantenowy kanał 2×2 (kat. 3)\n"
               "porównanie z GDSS (kat. 1)"); rs.italic = True; rs.font.size = Pt(12)
doc.add_paragraph()

# ---- 1. Wstęp ----
doc.add_heading("1. Wprowadzenie", level=1)
doc.add_paragraph(
    "Na podstawie dokumentu projektu (notatka „Ukrywanie transmisji w warstwie "
    "radiowej”) metody skrytej łączności dzielą się na trzy kategorie: (1) ukrywanie "
    "samego faktu nadawania (LPD/LPI), (2) steganografia warstwy fizycznej oraz (3) "
    "scenariusze wielodronowe. W poprzednim etapie zaimplementowano i dostrojono "
    "algorytm GDSS (kategoria 1). Niniejsze sprawozdanie dokumentuje dwa kolejne "
    "algorytmy:")
doc.add_paragraph("Algorytm 1.2 — Frequency Hopping z niepewnością szumu (FH-NU), "
                  "kategoria 1;", style="List Bullet")
doc.add_paragraph("Algorytm 3.2 — Dwuantenowy ukryty kanał UAV 2×2, kategoria 3;",
                  style="List Bullet")
doc.add_paragraph(
    "oraz porównuje wszystkie trzy metody. Celem pozostaje łączność jednocześnie "
    "niezawodna (niski BER) i skryta (niewykrywalna / niemożliwa do przechwycenia).")

# ---- 2. FH-NU ----
doc.add_heading("2. Algorytm 1.2 — Frequency Hopping z niepewnością szumu", level=1)
doc.add_paragraph(
    "Nadajnik skacze po M kanałach częstotliwościowych według rozkładu alokacji q, "
    "a odbiorca znający sekwencję skoków dekoduje z pełną mocą na skok. Przeciwnik "
    "(warden) obserwuje całe pasmo detektorem energetycznym, lecz nie zna dokładnej "
    "mocy szumu (niepewność ±L dB). Powstaje „ściana SNR” — poniżej pewnego poziomu "
    "mocy detekcja jest niemożliwa niezależnie od długości obserwacji. Dodatkowo sygnał "
    "zajmuje tylko 1/M pasma, więc warden obserwujący całość widzi moc uśrednioną ~1/M "
    "(zysk ukrycia ≈ 10·log10(M), analogiczny do zysku przetwarzania w GDSS).")

doc.add_heading("2.1. Niezawodność i odporność na zagłuszanie", level=2)
doc.add_paragraph(
    "BER łącza pokrywa się z teorią QPSK; próg BER = 10⁻² osiągany jest przy ok. 7,3 dB. "
    "Przy zagłuszaniu 25% kanałów alokacja omijająca kanały zajęte obniża BER z 0,12 "
    "(alokacja równomierna) do 0,006.")
add_fig(doc, os.path.join(A2, "exp1_ber.png"),
        "Rys. 1. FH-NU: BER vs SNR (lewy) oraz odporność na jamming — wpływ alokacji "
        "częstotliwości (prawy).")

doc.add_heading("2.2. Ukrycie — wykrywalność u wardena", level=2)
doc.add_paragraph(
    "Przy niepewności szumu prawdopodobieństwo wykrycia Pd pozostaje na poziomie Pfa, a "
    "błąd detekcji ξ ≈ 0,5 (warden zgaduje), dopóki moc sygnału nie przekroczy ściany "
    "SNR. Ściana rośnie z liczbą kanałów M oraz z niepewnością L: dla M = 64, L = 3 dB "
    "wynosi 19,8 dB, czyli ok. 12 dB powyżej punktu pracy Boba (7,5 dB).")
add_fig(doc, os.path.join(A2, "exp2_covert.png"),
        "Rys. 2. FH-NU: wykrywalność Pd vs M (lewy) i błąd detekcji wardena ξ vs "
        "niepewność szumu L (prawy). Pionowo zaznaczone ściany SNR.")

doc.add_heading("2.3. Strojenie — optymalizacja naprzemienna i dobór M", level=2)
doc.add_paragraph(
    "Zastosowano optymalizację naprzemienną mocy i alokacji: dobierana jest najmniejsza "
    "moc spełniająca cel BER (maksymalne ukrycie) oraz alokacja o maksymalnej entropii "
    "(channel equivocation). Przeszukanie M pokazuje, że już M = 8 daje operację skrytą, "
    "a M = 64 zapewnia komfortowy margines ~12 dB do ściany SNR.")
add_fig(doc, os.path.join(A2, "exp3_optimize.png"),
        "Rys. 3. FH-NU: zbieżność optymalizacji (lewy), ukrycie vs M (środek), margines "
        "do ściany SNR (prawy).")
doc.add_paragraph("Dobrane parametry: M = 64, L = 3 dB, alokacja równomierna "
                  "(entropia 6 bitów), punkt pracy 7,5 dB → Pd ≈ 0, ξ = 0,5.")

# ---- 3. 2x2 ----
doc.add_heading("3. Algorytm 3.2 — Dwuantenowy ukryty kanał 2×2", level=1)
doc.add_paragraph(
    "Dwie anteny nadawcze emitują ten sam sygnał główny z różnymi fazami; ukryta "
    "informacja (dynamiczny kod rozpraszający) zakodowana jest w różnicy faz Δφ między "
    "antenami. Uprawniony odbiornik (2 anteny, znany kanał 2×2) rozdziela strumienie i "
    "mierzy Δφ. Podsłuchiwacz z jedną anteną odbiera superpozycję h₁x₁ + h₂x₂ z "
    "nieznanymi współczynnikami kanału — różnica faz jest dla niego nierozwiązywalna.")

doc.add_heading("3.1. Niezawodność ukrytego kanału", level=2)
doc.add_paragraph(
    "BER ukrytego kanału maleje z SNR; większy alfabet fazowy M_C zwiększa przepływność "
    "kosztem wyższego progu SNR (M_C=2 → 1,4 dB; M_C=4 → 4,8 dB; M_C=8 → 10,0 dB dla "
    "BER=10⁻²). Uśrednianie koherentne N_avg obniża BER kosztem przepływności.")
add_fig(doc, os.path.join(A3, "exp1_covert_ber.png"),
        "Rys. 4. 2×2: BER ukrytego kanału vs SNR — wpływ alfabetu M_C (lewy) i "
        "uśredniania N_avg (prawy).")

doc.add_heading("3.2. Ukrycie — odporność na przechwycenie", level=2)
doc.add_paragraph(
    "Uprawniony odbiornik osiąga BER ≈ 0 od ok. 10 dB, podczas gdy podsłuchiwacz z jedną "
    "anteną ma BER ≈ 0,50 (zgadywanie) niezależnie od SNR. Prawdopodobieństwo poprawnego "
    "przechwycenia 256-bitowego kodu przez przeciwnika wynosi ~7·10⁻⁷⁸ — przechwycenie "
    "jest praktycznie niemożliwe.")
add_fig(doc, os.path.join(A3, "exp2_interception.png"),
        "Rys. 5. 2×2: BER uprawnionego odbiornika vs podsłuchiwacza (lewy) oraz "
        "prawdopodobieństwo przechwycenia całego kodu (prawy).")

doc.add_heading("3.3. Strojenie — odporność na jamming (dobór Lc)", level=2)
doc.add_paragraph(
    "Kod przenoszony ukrytym kanałem rozprasza sygnał główny, dając zysk przetwarzania "
    "10·log10(Lc) przeciw zagłuszaniu LFM. Krzywe BER vs JSR przesuwają się o ~3 dB na "
    "każde podwojenie Lc (łącznie 10–30 dB zysku). Przy bardzo silnym zagłuszaniu "
    "(JSR = 20 dB) do osiągnięcia BER = 10⁻² wymagane jest Lc ≈ 512 (zysk ~27 dB).")
add_fig(doc, os.path.join(A3, "exp3_antijam.png"),
        "Rys. 6. 2×2: BER kanału głównego vs JSR dla różnych Lc (lewy) oraz strojenie "
        "Lc pod cel BER przy JSR = 20 dB (prawy).")
doc.add_paragraph(
    "Uwaga: odporność na jamming była początkowo średnia (przy JSR = 20 dB i Lc = 64 "
    "BER ≈ 0,21). Zgodnie z przyjętą metodyką strojenia zwiększono długość kodu Lc — "
    "parametr ten liniowo (w dB) przekłada się na zysk anti-jam i pozwala osiągnąć cel.")

# ---- 4. Porównanie ----
doc.add_heading("4. Porównanie trzech algorytmów", level=1)
doc.add_paragraph(
    "Trzy metody realizują skrytość różnymi mechanizmami i w różnych sensach. GDSS i "
    "FH-NU ukrywają sam fakt transmisji (kategoria 1), natomiast dwuantenowy kanał 2×2 "
    "ukrywa dodatkowy kanał wewnątrz widocznej transmisji (kategoria 3). Wszystkie trzy "
    "osiągają wysoką skrytość przy akceptowalnym koszcie niezawodności.")

add_table(doc,
          ["Cecha", "GDSS (kat.1)", "FH-NU (kat.1)", "2×2 fazowy (kat.3)"],
          [["Mechanizm ukrycia", "maska gaussowska DSSS",
            "skoki FH + niepewność szumu", "ukryty kanał w różnicy faz"],
           ["Co jest ukryte", "fakt transmisji", "fakt transmisji",
            "dodatkowy kanał / kod"],
           ["Metryka skrytości", "Pd detektora momentów",
            "Pd / błąd wardena ξ", "prawdopod. przechwycenia"],
           ["Osiągnięta skrytość", "Pd = 0,01 (= Pfa)",
            "Pd ≈ 0, ξ = 0,5", "P_przech. ≈ 7·10⁻⁷⁸"],
           ["SNR dla BER=10⁻²", "−16,9 dB (na chip)*",
            "7,3 dB (na symbol)", "4,8 dB (kanał ukryty)"],
           ["Koszt vs odniesienie", "+2,12 dB vs DSSS",
            "~0 (poniżej ściany SNR)", "zależny od M_C/N_avg"],
           ["Odporność na jamming", "zysk przetwarzania N",
            "skoki + alokacja", "zysk 10–30 dB (kod Lc)"],
           ["Parametr strojenia", "N = 256, σ = 48",
            "M = 64, L = 3 dB", "M_C, N_avg, Lc = 512"],
           ["Złożoność", "średnia", "wysoka (optymalizacja)",
            "średnia/wysoka (2×2 anteny)"]])
doc.add_paragraph()
doc.add_paragraph(
    "* GDSS podaje SNR na chip — dzięki zyskowi przetwarzania (N = 256) odpowiada to "
    "znacznie wyższemu SNR efektywnemu; wartości SNR w tabeli odnoszą się do różnych "
    "punktów odniesienia i nie należy ich porównywać wprost.", style="Intense Quote")

add_fig(doc, cmp_png,
        "Rys. 7. Porównanie zbiorcze: niezawodność (SNR progowy dla BER=10⁻², z "
        "zastrzeżeniem różnych odniesień) oraz skrytość (prawdopodobieństwo sukcesu "
        "przeciwnika — skala logarytmiczna, niżej = lepiej).")

doc.add_heading("5. Wnioski", level=1)
doc.add_paragraph(
    "Wszystkie trzy algorytmy skutecznie realizują skrytą łączność, lecz w różnych "
    "scenariuszach operacyjnych:")
doc.add_paragraph("GDSS — najlepszy, gdy sygnał ma być nieodróżnialny od szumu "
                  "termicznego na poziomie rozkładu; bardzo niski BER kosztem ~2 dB.",
                  style="List Bullet")
doc.add_paragraph("FH-NU — najlepszy, gdy liczy się jednoczesne ukrycie i odporność na "
                  "zagłuszanie; niepewność szumu daje twardą ścianę wykrywalności.",
                  style="List Bullet")
doc.add_paragraph("2×2 fazowy — najlepszy do scenariuszy wielodronowych i ukrytego "
                  "przesyłu kluczy/kodów; przechwycenie przez pojedynczą antenę jest "
                  "praktycznie niemożliwe, a kod daje dodatkowy zysk anti-jam.",
                  style="List Bullet")
doc.add_paragraph(
    "Dwa nowe algorytmy osiągnęły dobre wyniki bez istotnych słabości; jedynie "
    "odporność na jamming w kanale 2×2 wymagała dostrojenia (zwiększenia długości kodu "
    "Lc), co zostało wykonane zgodnie z metodyką użytą przy strojeniu GDSS.")

doc.save(OUT)
print("Zapisano:", OUT)
