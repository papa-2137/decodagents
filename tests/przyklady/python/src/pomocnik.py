# logika jednej transakcji
import csv

from src.wspolne import kwota


def wczytaj_zamowienia(plik):
    with open(plik, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def policz(zamowienie):
    return {"nr": zamowienie["nr"], "kwota": kwota(zamowienie.get("kwota", "0"))}
