{% if rodzaj == "frameworku" -%}
Opisz przebieg frameworka dla robota `{{ robot }}`: z jakich etapów składa się uruchomienie robota we frameworku `{{ framework }}` i który kod robota jest podpięty w każdym etapie. Etapy bierz z pliku wiedzy o frameworku, a kod robota przypisuj im na podstawie notatek.
{%- elif rodzaj == "transakcji" -%}
Opisz przebieg jednej transakcji w robocie `{{ robot }}` napisanym we frameworku `{{ framework }}`: czym jest transakcja, jakie kroki przechodzi, gdzie idzie różnymi drogami, jak kończy się błędem i w jakich stanach może się zakończyć. Pojęcie transakcji i jej cykl bierz z pliku wiedzy o frameworku, a kroki z notatek.
{%- else -%}
Opisz przebieg uruchomienia robota `{{ robot }}` (bez frameworka) od startu do końca: skąd startuje, jakie kroki wykonuje, gdzie idzie różnymi drogami i jak się kończy.
{%- endif %}

<kontekst_projektu>
Robot: {{ robot }} (technologia: {{ technologia }}, framework: {{ framework }})
Podsumowanie projektu: {{ podsumowanie or "brak" }}

Punkty wejścia robota:
{% for punkt in punkty_wejscia -%}
- `{{ punkt.plik }}` - {{ punkt.powod }}
{% else -%}
- brak
{% endfor %}
</kontekst_projektu>

{% for plik_wiedzy in wiedza -%}
<wiedza plik="{{ plik_wiedzy.sciezka }}">
{{ plik_wiedzy.tresc }}
</wiedza>

{% endfor -%}
<notatki>
{% for notatka in notatki -%}
<notatka plik="{{ notatka.plik }}" odsylacz="{{ notatka.odsylacz }}">
{% for sekcja in notatka.sekcje -%}
### {{ sekcja.nazwa }}
{{ sekcja.tresc }}

{% endfor -%}
</notatka>
{% endfor -%}
</notatki>

Szablon odpowiedzi (sekcje i ich instrukcje):

{{ szablon }}
