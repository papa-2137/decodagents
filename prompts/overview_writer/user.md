Napisz przegląd robota `{{ robot }}`.

<indeks>
{{ indeks }}
</indeks>

{% for plik in przebiegi -%}
<przebieg plik="{{ plik.nazwa }}">
{{ plik.tekst }}
</przebieg>

{% endfor -%}
{% for plik in agregaty -%}
<agregat plik="{{ plik.nazwa }}">
{{ plik.tekst }}
</agregat>

{% endfor -%}
<notatki>
{% for sciezka in notatki -%}
{{ sciezka }}
{% endfor -%}
</notatki>

Szablon odpowiedzi (sekcje):

{{ szablon }}
