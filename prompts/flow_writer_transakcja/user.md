Napisz sekcje opisowe przebiegu transakcji robota `{{ robot }}` (framework: {{ framework }}).

<szkielet>
{{ szkielet }}
</szkielet>

{% for fragment in notatki -%}
<notatka_fragment plik="{{ fragment.plik }}" notatka="{{ fragment.notatka }}" zasieg="{{ fragment.zasieg }}">
{{ fragment.tekst }}
</notatka_fragment>

{% else -%}
Brak notatek plików w zasięgu transakcji.

{% endfor -%}
<wiedza plik="{{ wiedza.nazwa }}" rodzaj="framework">
{{ wiedza.tekst }}
</wiedza>

<bledy>
{% for blad in bledy -%}
{{ blad }}
{% else -%}
brak
{% endfor -%}
</bledy>

Szablon odpowiedzi (sekcje, wzory linii):

{{ szablon }}
