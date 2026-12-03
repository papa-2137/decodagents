Napisz przebieg jednego uruchomienia robota `{{ robot }}` (robot bez frameworka).

<szkielet>
{{ szkielet }}
</szkielet>

{% for fragment in notatki -%}
<notatka_fragment plik="{{ fragment.plik }}" notatka="{{ fragment.notatka }}" zasieg="{{ fragment.zasieg }}">
{{ fragment.tekst }}
</notatka_fragment>

{% endfor -%}
Szablon odpowiedzi (sekcje, wzory linii):

{{ szablon }}
