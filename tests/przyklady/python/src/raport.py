# raport na koniec przebiegu
import csv

from .wspolne import kwota


def zapisz_raport(wyniki, plik):
    with open(plik, "w", encoding="utf-8", newline="") as f:
        zapis = csv.writer(f, delimiter=";")
        zapis.writerow(["nr", "kwota"])
        for w in wyniki:
            zapis.writerow([w["nr"], kwota(str(w["kwota"]))])
