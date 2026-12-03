Opisz plik `{{ plik }}` (rola: {{ rola }}, zasięg: {{ zasieg }}).
{% if kawalek %}
Plik jest długi, więc dostajesz go po kawałkach. To jest kawałek {{ kawalek.nr }} z {{ kawalek.z }}: linie {{ kawalek.od }}-{{ kawalek.do }} z {{ kawalek.wszystkich }}. Opisz tylko ten kawałek - program scali notatki kawałków w jedną. W „Cel” napisz jedno zdanie o tym, co robi ten kawałek. Numery linii w kodzie są numerami w całym pliku - używaj ich bez zmian. Kod może zaczynać się albo kończyć w środku funkcji: opisz to, co widzisz, a niewidoczny dalszy ciąg pomiń (inny kawałek go opisze).
{% if kawalek.wczesniej %}
Notatki wcześniejszych kawałków tego pliku (fragmenty: cel, czynności, błędy). Korzystaj z nich, żeby rozumieć, co dzieje się przed Twoim kawałkiem (np. gdzie zmienna powstaje, kiedy pętla jest przerywana). Nie opisuj ich treści drugi raz.
{% for poprzedni in kawalek.wczesniej %}
<notatka_kawalka linie="{{ poprzedni.od }}-{{ poprzedni.do }}">
Cel: {{ poprzedni.cel }}

Czynności:
{{ poprzedni.czynnosci }}

Błędy i wyjątki:
{{ poprzedni.bledy }}
</notatka_kawalka>
{% endfor %}
{% endif %}
{% endif %}
<kontekst_projektu>
Robot: {{ robot }} (technologia: {{ technologia }}, framework: {{ framework }})
Podsumowanie projektu: {{ podsumowanie or "brak" }}
Wskazówka plannera dla tego pliku: {{ wskazowka or "brak" }}

Jednostki tego pliku (z numerami linii):
{% for jednostka in jednostki -%}
- `{{ jednostka.nazwa }}` ({{ jednostka.od }}-{{ jednostka.do }})
{% else -%}
- brak
{% endfor %}
Punkty frameworka w tym pliku:
{% for punkt in punkty -%}
- `{{ punkt.punkt }}` - zakres: {{ punkt.zakres }} - `{{ punkt.jednostka }}`:{{ punkt.linia }} - używa: {{ punkt.uzywa | join(", ") or "brak" }}
{% else -%}
- brak
{% endfor %}
Ten plik odwołuje się do:
{% for sasiad in odwolania -%}
- `{{ sasiad.sciezka }}` - jednostki: {{ sasiad.jednostki | join(", ") or "brak" }}
{% else -%}
- brak
{% endfor %}
Ten plik jest używany przez:
{% for sasiad in uzywany_przez -%}
- `{{ sasiad.sciezka }}`{% if sasiad.punkty %} - w punktach frameworka: {{ sasiad.punkty | join(", ") }}{% endif %}
{% else -%}
- brak
{% endfor %}
Pakiety zewnętrzne: {{ pakiety | join(", ") or "brak" }}
Punkty wejścia robota:
{% for punkt in punkty_wejscia -%}
- `{{ punkt.plik }}`:{{ punkt.linia }} - {{ punkt.powod }}
{% else -%}
- brak
{% endfor %}
</kontekst_projektu>

{% for plik_wiedzy in wiedza -%}
<wiedza plik="{{ plik_wiedzy.nazwa }}" rodzaj="{{ plik_wiedzy.rodzaj }}">
{{ plik_wiedzy.tekst }}
</wiedza>

{% endfor -%}
<kod plik="{{ plik }}">
{{ kod }}
</kod>
{% if poprawka %}
To jest poprawka Twojej notatki po recenzji. Recenzent porównał ją z kodem i zgłosił uwagi poniżej. Popraw notatkę według uwag i oddaj całą notatkę od nowa. Części, których uwagi nie dotyczą, zostaw bez zmian. Każdą uwagę sprawdź w kodzie - uwagę niezgodną z kodem pomiń.

<poprzednia_notatka>
{{ poprawka.notatka }}
</poprzednia_notatka>

Uwagi recenzenta:
{% for uwaga in poprawka.uwagi -%}
- {{ uwaga }}
{% endfor %}
{% endif %}
Szablon odpowiedzi (sekcje, wymagalność dla roli {{ rola }}, wzory linii):

{{ szablon }}
