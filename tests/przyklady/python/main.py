# mini robot na roboforge - projekt przykładowy dla testu kontraktu technologii Python

from roboforge.launcher import Launcher
from roboforge.processing._worker import _Worker
from roboforge.processing.exceptions import BusinessRuleException

from src import pomocnik, wspolne
from src.raport import zapisz_raport


class MiniWorker(_Worker):

    def initialization(self):
        self.wyniki = []

    def get_data(self):
        return wspolne.wczytaj_zamowienia("dane/zamowienia.csv")

    def automation_process(self, transaction_item):
        if not transaction_item.get("nr"):
            raise BusinessRuleException("Brak numeru zamówienia")
        self.wyniki.append(pomocnik.policz(transaction_item))

    def on_error(self, transaction_item, error_instance):
        self.log.warning(f"Błąd: {error_instance}")

    def end_process(self, transaction_data):
        zapisz_raport(self.wyniki, "dane/raport.csv")


if __name__ == "__main__":
    launcher = Launcher()
    launcher.set_worker(MiniWorker())
    launcher.run()
