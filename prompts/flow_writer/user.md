Napisz sekcje opisowe przebiegu frameworka robota `{{ robot }}` (framework: {{ framework }}).

<szkielet>
{{ szkielet }}
</szkielet>

{% for fragment in notatki -%}
<notatka_fragment plik="{{ fragment.plik }}" notatka="{{ fragment.notatka }}" zasieg="{{ fragment.zasieg }}">
{{ fragment.tekst }}
</notatka_fragment>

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

Etapy do opisania (każdy z tym samym numerem i nazwą, w tej kolejności):
{% for etap in etapy -%}
{{ etap.nr }}. **{{ etap.etap }}**
{% endfor %}
Szablon odpowiedzi (sekcje, wzory linii):

{{ szablon }}
