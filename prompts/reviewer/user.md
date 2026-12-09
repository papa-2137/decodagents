Zrecenzuj notatkę pliku `{{ plik }}` (rola: {{ rola }}).

<kontekst_projektu>
Robot: {{ robot }} (technologia: {{ technologia }}, framework: {{ framework }})
Podsumowanie projektu: {{ podsumowanie or "brak" }}

Jednostki tego pliku (z numerami linii):
{% for jednostka in jednostki -%}
- `{{ jednostka.nazwa }}` ({{ jednostka.od }}-{{ jednostka.do }})
{% else -%}
- brak
{% endfor %}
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
<kod plik="{{ plik }}">
{{ kod }}
</kod>

<notatka plik="{{ plik }}">
{{ notatka }}
</notatka>

Szablon odpowiedzi (sekcje, wzory linii):

{{ szablon }}
