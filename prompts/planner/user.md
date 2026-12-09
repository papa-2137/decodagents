<mapa_projektu>
Robot: {{ robot }}
Technologia: {{ technologia }}

Punkty wejścia:
{% for punkt in punkty_wejscia -%}
- `{{ punkt.relative_path }}` - {{ punkt.reason }}
{% else -%}
- brak
{% endfor %}
Pliki projektu (pliki z rolą kod, konfiguracja i uruchamianie dostaną notatki; sekrety są tylko na liście, bez treści):
{% for plik in pliki -%}
- `{{ plik.relative_path }}` - rola: {{ plik.role }}{% if plik.line_count %} - linii: {{ plik.line_count }}{% endif %}{% if plik.units_lst %} - jednostki: {% for jednostka in plik.units_lst %}{{ jednostka.unit_name }}{{ ", " if not loop.last }}{% endfor %}{% endif %}
{% endfor -%}
</mapa_projektu>

<zaleznosci>
{% for zaleznosc in zaleznosci -%}
Plik `{{ zaleznosc.sciezka }}`:
{{ zaleznosc.tresc }}

{% else -%}
brak plików zależności
{% endfor %}
</zaleznosci>

<pliki_wiedzy>
{% for plik_wiedzy in pliki_wiedzy -%}
- {{ plik_wiedzy }}
{% else -%}
- brak
{% endfor %}
</pliki_wiedzy>

Szablon odpowiedzi (sekcje, wymagalność, wzory linii):

{{ szablon }}
