# funkcje wspólne dla przebiegu (wczytanie danych) i transakcji (kwoty)
import csv


def wczytaj_zamowienia(plik):
    with open(plik, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def kwota(tekst):
    return round(float(tekst.replace(",", ".")), 2)
