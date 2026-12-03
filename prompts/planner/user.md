<mapa_projektu>
Robot: {{ robot }}
Technologia: {{ technologia }}
Framework: {{ framework }}

Punkty wejścia:
{% for punkt in punkty_wejscia -%}
- `{{ punkt.plik }}`:{{ punkt.linia }} - {{ punkt.powod }}
{% else -%}
- brak
{% endfor %}
Punkty frameworka (metoda robota wpięta we framework, zakres z bazy wiedzy, pliki robota używane przez tę metodę):
{% for punkt in punkty_frameworka -%}
- `{{ punkt.punkt }}` - zakres: {{ punkt.zakres }} - `{{ punkt.plik }}` `{{ punkt.jednostka }}` - używa: {{ punkt.uzywa | join(", ") or "brak" }}
{% else -%}
- brak
{% endfor %}
Pliki do notatek (do każdego napisz wskazówkę):
{% for plik in pliki -%}
- `{{ plik.sciezka }}` - rola: {{ plik.rola }} - zasięg: {{ plik.zasieg }} - jednostki: {{ plik.jednostki | join(", ") or "brak" }} - odwołuje się do: {{ plik.odwolania | join(", ") or "brak" }} - pakiety: {{ plik.pakiety | join(", ") or "brak" }} - dopasowana wiedza: {{ plik.wiedza | join(", ") or "brak" }}
{% endfor %}
Pozostałe pliki projektu (bez notatek):
{% for plik in pozostale -%}
- `{{ plik.sciezka }}` - rola: {{ plik.rola }}
{% else -%}
- brak
{% endfor %}
</mapa_projektu>

<baza_wiedzy>
{{ wiedza }}
</baza_wiedzy>

Szablon odpowiedzi (sekcje, wymagalność, wzory linii):

{{ szablon }}
