"""Redaktor: jedna notatka długiego pliku z notatek jego kawałków i poprawka tej notatki po recenzji.

Istnieje, bo notatki kawałków opisują tę samą funkcję, stałą czy czynność różnymi słowami,
piszą „poza tym kawałkiem” i mają w „Niepewne” rzeczy wyjaśnione w innym kawałku. Scalanie
takich tekstów kodem wymagałoby kruchych heurystyk - robi to model, jednym wywołaniem
(decyzja użytkownika z kroku 35a). Redaktor nie widzi kodu, tylko notatki kawałków. Po recenzji
długiego pliku redaktor nanosi uwagi recenzenta (z numerami linii) na gotową notatkę - pisanie
całej notatki od nowa z całego kodu to dokładnie to, czego cięcie na kawałki unika (krok 40a).
Warstwa: agenci, wołany przez analityka.
"""

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.model as _model
import decodagents.note_check as _note_check
import decodagents.prompts as _prompts


_AGENT = "editor"


# --- Wspólne ---

def _generate_note(
    entry: _model.FileEntry,
    total_lines: int,
    data: dict,
    ctx: _context.RunContext,
    template: _model.Template,
    target: str,
) -> _model.GenerateResult:
    """Woła model redaktora przez `generate` z kontrolą formy dla roli i zgodności z kodem (`note_check`)."""
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _AGENT, data)

    def check_code(
        text: str,
    ) -> list[str]:
        """Sprawdza funkcje i numery linii notatki względem jednostek pliku ze skanera."""
        problems = _note_check.check_note_against_code(text, template, entry.units, total_lines)
        return problems

    result = _generate.generate(ctx, _AGENT, messages, template, entry.role, target, check_code)
    return result


def _base_data(
    entry: _model.FileEntry,
    total_lines: int,
    template: _model.Template,
) -> dict:
    """Zwraca dane promptu wspólne dla redakcji i poprawki: plik, rola, liczba linii, jednostki, szablon."""
    data = {
        "plik": entry.path,
        "rola": entry.role,
        "wszystkich": total_lines,
        "jednostki": [{"nazwa": unit.name, "od": unit.start, "do": unit.end} for unit in entry.units],
        "kawalki": [],
        "poprawka": None,
        "szablon": _formats.template_for_prompt(template),
    }
    return data


# --- Redakcja ---

def edit_chunks(
    entry: _model.FileEntry,
    total_lines: int,
    chunk_notes: list[dict],
    ctx: _context.RunContext,
    template: _model.Template,
) -> _model.GenerateResult:
    """Składa notatkę pliku (sekcje od „Cel”, bez nagłówka) z notatek kawałków przez `generate` z kontrolą formy dla roli.

    Po co: notatka długiego pliku ma czytać się jak notatka jednego analityka - bez powtórzeń,
    sprzeczności i wątpliwości wynikających z cięcia na kawałki.

    Uwaga: wynik przechodzi też kontrolę zgodności z kodem (`note_check`). `chunk_notes` to słowniki `nr`, `od`, `do`, `tekst` (sekcje notatki kawałka).
    """
    data = _base_data(entry, total_lines, template)
    data["kawalki"] = chunk_notes
    result = _generate_note(entry, total_lines, data, ctx, template, f"{entry.path} [redakcja {len(chunk_notes)} kawałków]")
    return result


# --- Poprawka po recenzji ---

def apply_remarks(
    entry: _model.FileEntry,
    total_lines: int,
    previous_note: str,
    remarks: list[str],
    ctx: _context.RunContext,
    template: _model.Template,
) -> _model.GenerateResult:
    """Nanosi uwagi recenzenta na notatkę długiego pliku (bez kodu) i zwraca całą notatkę od „Cel”, bez nagłówka.

    Po co: poprawka notatki pliku opisanego po kawałkach bez ponownej analizy całego kodu.

    Uwaga: redaktor zmienia tylko to, czego dotyczą uwagi; wynik przechodzi kontrolę formy
    i zgodności z kodem, a potem recenzję sprawdzającą (recenzent widzi cały kod).
    """
    data = _base_data(entry, total_lines, template)
    data["poprawka"] = {"notatka": previous_note.strip(), "uwagi": remarks}
    result = _generate_note(entry, total_lines, data, ctx, template, f"{entry.path} (poprawka po recenzji, redaktor)")
    return result
