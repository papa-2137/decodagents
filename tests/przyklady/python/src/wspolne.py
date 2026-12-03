# funkcje wspólne dla transakcji i raportu
def kwota(tekst):
    return round(float(tekst.replace(",", ".")), 2)
