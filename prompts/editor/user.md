Złóż jedną notatkę pliku `{{ plik }}` (rola: {{ rola }}, {{ wszystkich }} linii) z notatek {{ kawalki | length }} kawałków.

Jednostki całego pliku (z numerami linii):
{% for jednostka in jednostki -%}
- `{{ jednostka.nazwa }}` ({{ jednostka.od }}-{{ jednostka.do }})
{% else -%}
- brak
{% endfor %}
{% for kawalek in kawalki -%}
<notatka_kawalka nr="{{ kawalek.nr }}" linie="{{ kawalek.od }}-{{ kawalek.do }}">
{{ kawalek.tekst }}
</notatka_kawalka>

{% endfor -%}
Szablon odpowiedzi (sekcje, wymagalność dla roli {{ rola }}, wzory linii):

{{ szablon }}
