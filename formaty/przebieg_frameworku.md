# Przebieg frameworka: <robot>

<!-- Szkielet (etapy i przejścia między nimi) składa kod z pliku wiedzy frameworka i mapy; opisy pisze model.
kiedy czytać: Co dzieje się podczas jednego uruchomienia robota: etapy frameworka, podpięty kod, systemy, ponowienia. -->

Framework: <framework>
Wygenerowano: <data>

## Etapy
<!-- wymagane | linie: etapy | pisze: kod
Etapy z cyklu życia frameworka, w kolejności. Przy każdym punkt rozszerzenia, kod robota, który go implementuje, i systemy z notatek tych plików.
wzór: <nr:liczba>. **<etap>** - punkt: `<punkt>`
wzór podrzędny: - Kod: <kod:lista>
wzór podrzędny: - Systemy: <systemy>
wzór elementu listy: [<plik>:<linia:liczba>](<notatka>)
-->

## Przejścia
<!-- wymagane | linie: przejscia | pisze: kod
Graf przebiegu jako lista krawędzi - dane do narysowania diagramu innym narzędziem (diagramów nie generujemy). Węzły to numery etapów z sekcji Etapy oraz `start` (dokładnie jeden wychodzący) i `koniec` (może być kilka wchodzących). Rozgałęzienie to kilka linii z tego samego węzła, złączenie - kilka linii do tego samego węzła.
wzór: - <z> -> <do> - <rodzaj> - <warunek>
wartości rodzaj: zwykłe, warunek, wyjątek, ponowienie, pętla
-->

## Opis etapów
<!-- wymagane | linie: opis_etapow
Każdy etap z sekcji Etapy, w tej samej kolejności i z tym samym numerem i nazwą, a pod nim (wcięcie trzy spacje) dwa do pięciu zdań: co robot robi w tym etapie, na podstawie notatek podpiętych plików. Etap bez kodu robota opisz jednym zdaniem z pliku wiedzy frameworka. Odsyłacze do notatek w postaci [plik](notatka).
wzór: <nr:liczba>. **<etap>**
-->

## Ponowienia i błędy
<!-- wymagane | linie: ponowienia
Jak framework i robot reagują na błędy w przebiegu: ponowienia, błąd biznesowy a techniczny, co kończy uruchomienie. Z odsyłaczami do notatek. -->
