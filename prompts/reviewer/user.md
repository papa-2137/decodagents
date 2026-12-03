Zrecenzuj notatkę pliku `{{ plik }}` (rola: {{ rola }}, zasięg: {{ zasieg }}).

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

<notatka plik="{{ plik }}">
{{ notatka }}
</notatka>

Szablon odpowiedzi (sekcje, wzory linii):

{{ szablon }}
