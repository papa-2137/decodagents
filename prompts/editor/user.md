{% if poprawka -%}
Popraw notatkę pliku `{{ plik }}` (rola: {{ rola }}, {{ wszystkich }} linii) według uwag recenzenta. Recenzent porównał notatkę z całym kodem pliku.
{%- else -%}
Złóż jedną notatkę pliku `{{ plik }}` (rola: {{ rola }}, {{ wszystkich }} linii) z notatek {{ kawalki | length }} kawałków.
{%- endif %}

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
{% if poprawka -%}
<notatka plik="{{ plik }}">
{{ poprawka.notatka }}
</notatka>

Uwagi recenzenta:
{% for uwaga in poprawka.uwagi -%}
- {{ uwaga }}
{% endfor %}
{% endif -%}
Szablon odpowiedzi (sekcje, wymagalność dla roli {{ rola }}, wzory linii):

{{ szablon }}
