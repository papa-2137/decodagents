"""Technologia NICE - pusta klasa z opisem tego, czego potrzebuje kontrakt (implementuje zespół NICE).

Istnieje, żeby zespół NICE wiedział, co dopisać, i żeby ta technologia dała się włączyć w `config.yaml`
bez zmian w reszcie programu. Dopóki klasa jest pusta, program zgłasza, że technologia nie jest zaimplementowana.
Warstwa: technologia, używana przez skaner i agentów.

Czego potrzebuje kontrakt (`technologies/base.py`) w NICE - do opisania przez autora technologii:
- `detect`: po czym poznać projekt NICE (charakterystyczne pliki w katalogu robota).
- `is_source`: które pliki są kodem (procesy, skrypty).
- `find_entrypoints`: od którego pliku (procesu) robot startuje.
- `find_units` (opcjonalnie): procesy i podprocesy z zakresami linii.
- `prepare_code` (opcjonalnie): postać pliku czytelna dla modelu, z numerami linii oryginału.
Projekt przykładowy dla testu kontraktu: `tests/przyklady/nice/`.
"""

import decodagents.technologies.base as _base


class Nice(_base.Technology):
    """Technologia NICE - do implementacji przez zespół NICE według kontraktu z `base.py`.

    Po co: miejsce na wiedzę o projektach NICE; dopóki jest puste, metody wymagane rzucają `NotImplementedError`.
    """
