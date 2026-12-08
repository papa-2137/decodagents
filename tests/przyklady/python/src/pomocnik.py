# logika jednej transakcji
from src.wspolne import kwota


def policz(zamowienie):
    return {"nr": zamowienie["nr"], "kwota": kwota(zamowienie.get("kwota", "0"))}
