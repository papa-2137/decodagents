<mapa_projektu>
Robot: {{ robot }}
Technologia: {{ technologia }}

Punkty wejścia:
{% for punkt in punkty_wejscia -%}
- `{{ punkt.plik }}` - {{ punkt.powod }}
{% else -%}
- brak
{% endfor %}
Pliki do notatek (każdy z nich dostanie podsekcję w sekcji Pliki):
{% for plik in pliki -%}
- `{{ plik.sciezka }}` - rola: {{ plik.rola }} - linii: {{ plik.linie }} - jednostki: {{ plik.jednostki | join(", ") or "brak" }}
{% endfor %}
Pozostałe pliki projektu (bez notatek):
{% for plik in pozostale -%}
- `{{ plik.sciezka }}` - rola: {{ plik.rola }}
{% else -%}
- brak
{% endfor %}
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
