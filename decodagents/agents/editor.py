"""Redaktor: jedna notatka długiego pliku z notatek jego kawałków.

Istnieje, bo notatki kawałków opisują tę samą funkcję, stałą czy czynność różnymi słowami,
piszą „poza tym kawałkiem” i mają w „Niepewne” rzeczy wyjaśnione w innym kawałku. Scalanie
takich tekstów kodem wymagałoby kruchych heurystyk - robi to model, jednym wywołaniem
(decyzja użytkownika z kroku 35a). Redaktor nie widzi kodu, tylko notatki kawałków.
Warstwa: agenci, wołany przez analityka.
"""

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.model as _model
import decodagents.note_check as _note_check
import decodagents.prompts as _prompts


_AGENT = "editor"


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
    data = {
        "plik": entry.path,
        "rola": entry.role,
        "wszystkich": total_lines,
        "jednostki": [{"nazwa": unit.name, "od": unit.start, "do": unit.end} for unit in entry.units],
        "kawalki": chunk_notes,
        "szablon": _formats.template_for_prompt(template),
    }
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _AGENT, data)

    def check_code(
        text: str,
    ) -> list[str]:
        """Sprawdza funkcje i numery linii notatki względem jednostek pliku ze skanera."""
        problems = _note_check.check_note_against_code(text, template, entry.units, total_lines)
        return problems

    result = _generate.generate(ctx, _AGENT, messages, template, entry.role, f"{entry.path} [redakcja {len(chunk_notes)} kawałków]", check_code)
    return result
