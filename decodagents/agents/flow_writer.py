"""Opisy przebiegu robota: `przebieg_frameworku.md` i `przebieg_transakcji.md` (robot z frameworkiem) albo `przebieg.md` (robot bez frameworka).

Istnieje, bo notatki opisują pliki osobno, a przyszły model musi też wiedzieć, w jakiej kolejności i którymi drogami robot
wykonuje swoje zadanie. Przebieg zbiera wycinki notatek plików w jeden opis, który pisze model (agent `flow_writer`).
Warstwa: rdzeń (agent); wołany po wszystkich notatkach plików przez węzeł `flows` grafu.
"""

import datetime
import os

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.model as _model


# --- FlowWriter ---

class FlowWriter:
    """Pisze opisy przebiegu robota z wycinków notatek plików i z pliku wiedzy frameworka.

    Po co: przyszły model dostaje obok notatek plików opis całego uruchomienia (a dla frameworka także transakcji),
    z odsyłaczami do notatek i miejsc w kodzie.

    Uwaga: to feature z `run()`. Robot z frameworkiem z planu dostaje dwa przebiegi (frameworka i transakcji), robot
    bez frameworka jeden. Wycinki notatek idą do promptu według linii `źródła z notatek:` szablonu przebiegu
    (`Template.read_sources`), w kolejności czytania ze skanera; pliki bez notatki nie dają wycinków. Błąd jednego
    przebiegu (wyjątek) nie blokuje drugiego: wpis w logu i w `problems_lst`, a pliku przebiegu nie ma. Usterki formy,
    które zostały po poprawkach, zapisują się razem z przebiegiem (log i `problems_lst`). Bez żadnej notatki z tekstem
    `run()` kończy się wpisem w logu.
    """

    # Nazwa agenta (prompty w `prompts/flow_writer/`, model w configu)
    AGENT_NAME = "flow_writer"

    # Przebiegi robota z frameworkiem i bez: nazwa szablonu i pliku wyniku, rodzaj w prompcie i tytuł nagłówka (kod pisze nagłówek)
    FRAMEWORK_FLOWS_LST = [
        ("przebieg_frameworku", "frameworku", "# Przebieg frameworka: <robot>"),
        ("przebieg_transakcji", "transakcji", "# Przebieg transakcji: <robot>"),
    ]
    NO_FRAMEWORK_FLOWS_LST = [("przebieg", "bez_frameworka", "# Przebieg: <robot>")]
    GENERATED_LINE_TEMPLATE = "Wygenerowano: <data>"

    # Szablon notatki (z niego wycinane są sekcje), katalog wyników przebiegów i zapis sekcji bez treści
    NOTE_TEMPLATE_FILE = "notatka.md"
    FLOWS_DIR = "notatki"
    EMPTY_SECTION_TEXT = "Brak."

    def __init__(
        self,
        context: _context.RunContext,
        project_map: _model.ProjectMap,
        plan: _model.Plan,
        notes_lst: list[_model.NoteResult],
    ) -> None:
        self.context = context
        self.project_map = project_map
        self.plan = plan

        # Notatki z tekstem (plik pominięty albo z błędem nie dostarcza wycinków)
        self.notes_lst = [note_result for note_result in notes_lst if note_result.note_text]

        # Usterki po poprawkach i błędy przebiegów, z prefiksem agenta (węzeł dopisuje je do `problems_lst` stanu)
        self.problems_lst = []

        # Szablon notatki, z którego wycinane są wycinki
        self.note_template = None

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> None:
        """Zapisuje przebiegi robota w `notatki/`: dwa dla robota z frameworkiem, jeden dla robota bez frameworka.

        Wypełnia: `problems_lst`. Zapis: pliki przebiegów przez `OutputDir`.
        """
        # Bez notatek z tekstem nie ma z czego pisać przebiegów
        if not self.notes_lst:
            self.context.run_log.write(self.AGENT_NAME, "brak notatek - przebiegi nie są pisane")
            return

        self._load_note_template()
        self._write_flows()

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _load_note_template(
        self,
    ) -> None:
        """Wczytuje szablon notatki (`formaty/notatka.md`); zły szablon kończy się `FormatError`.

        Wypełnia: `note_template`. Czyta: `context`.
        """
        # Szablon z katalogu formatów z configu
        self.note_template = _formats.Template(os.path.join(self.context.config.formats_dir, self.NOTE_TEMPLATE_FILE))
        self.note_template.load()

    def _write_flows(
        self,
    ) -> None:
        """Pisze i zapisuje kolejne przebiegi; wyjątek jednego przebiegu trafia do logu i `problems_lst`, a następny przebieg idzie dalej.

        Wypełnia: `problems_lst`. Czyta: `context`.
        """
        # Każdy przebieg osobno: błąd jednego (model, szablon, wiedza, zapis) nie zatrzymuje drugiego
        for flow_name, flow_kind, title_text in self._choose_flows():
            try:
                generated_text = self._generate_flow(flow_name, flow_kind)
                flow_path = self._save_flow(flow_name, title_text, generated_text)
                self.context.run_log.write(self.AGENT_NAME, f"{flow_name}: zapisany: {flow_path}")
            except Exception as raised_error:
                self.context.run_log.write_error(self.AGENT_NAME, raised_error)
                self.problems_lst.append(f"[{self.AGENT_NAME}] {flow_name}: {type(raised_error).__name__}: {raised_error}")

    def _choose_flows(
        self,
    ) -> list[tuple[str, str, str]]:
        """Zwraca przebiegi do napisania: robot z frameworkiem z planu dostaje dwa, robot bez frameworka jeden.

        Czyta: `plan`.
        """
        # Framework z planu rozstrzyga; puste `framework_name` oznacza robota bez frameworka
        if self.plan.framework_name:
            flows_lst = self.FRAMEWORK_FLOWS_LST
        else:
            flows_lst = self.NO_FRAMEWORK_FLOWS_LST

        return flows_lst

    def _generate_flow(
        self,
        flow_name: str,
        flow_kind: str,
    ) -> str:
        """Składa dane promptu dla przebiegu `flow_name` (rodzaj `flow_kind`), woła model i zwraca tekst sekcji przebiegu.

        Usterki formy, które zostały po poprawkach, dopisuje do `problems_lst`. Rola pliku nie ma tu znaczenia, a kontroli
        dodatkowych nie ma, więc `Generation` sprawdza tylko nagłówki sekcji szablonu przebiegu.
        Czyta: `context`, `project_map`, `plan`.
        """
        # Szablon przebiegu i wycinki notatek ze źródeł wskazanych w jego linii `źródła z notatek:`
        flow_template = _formats.Template(os.path.join(self.context.config.formats_dir, f"{flow_name}.md"))
        flow_template.load()
        fragments_lst = self._collect_fragments(flow_template.read_sources())

        # Dane promptu; nazwy kluczy to zmienne szablonu `prompts/flow_writer/user.md`
        entrypoints_lst = [{"plik": entrypoint.relative_path, "powod": entrypoint.reason} for entrypoint in self.project_map.entrypoints_lst]
        prompt_data_dic = {
            "rodzaj": flow_kind, "robot": self.project_map.project_name, "technologia": self.project_map.technology_name,
            "framework": self.plan.framework_name or "brak", "podsumowanie": self.plan.summary_text,
            "punkty_wejscia": entrypoints_lst, "wiedza": self._read_knowledge(),
            "notatki": fragments_lst, "szablon": flow_template.for_prompt(),
        }

        # Wywołanie modelu; usterki, które zostały, idą do `problems_lst`
        generated_text, form_problems_lst = self.context.generation.generate(self.AGENT_NAME, prompt_data_dic, flow_template, "", [], flow_name)
        self.problems_lst.extend(f"[{self.AGENT_NAME}] {flow_name}: {problem_text}" for problem_text in form_problems_lst)

        return generated_text

    def _collect_fragments(
        self,
        source_names_lst: list[str],
    ) -> list[dict]:
        """Wycina z notatek sekcje `source_names_lst` i zwraca wycinki dla promptu, w kolejności czytania ze skanera.

        Sekcja pusta albo `Brak.` jest pomijana, a notatka bez żadnego wycinka nie wchodzi do promptu. Nazwa spoza szablonu
        notatki kończy się `FormatError` (szablon przebiegu i notatki się rozjechały).
        Czyta: `notes_lst`, `project_map`, `note_template`.
        """
        # Kolejność czytania liczy skaner; kolejność `notes_lst` zależy od grafu, więc z niej nie korzystamy
        notes_dic = {note_result.relative_path: note_result for note_result in self.notes_lst}
        fragments_lst = []
        for note_path in self.project_map.reading_order_lst:
            if note_path not in notes_dic:
                continue

            # Wycinki wskazanych sekcji tej notatki
            sections_lst = []
            for source_name in source_names_lst:
                section_text = self.note_template.cut_section(notes_dic[note_path].note_text, source_name)
                if section_text not in ("", self.EMPTY_SECTION_TEXT):
                    sections_lst.append({"nazwa": source_name, "tresc": section_text})
            if sections_lst:
                fragments_lst.append({"plik": note_path, "odsylacz": f"pliki/{note_path}.md", "sekcje": sections_lst})

        return fragments_lst

    def _read_knowledge(
        self,
    ) -> list[dict]:
        """Zwraca blok wiedzy frameworka z planu (jeden plik) albo pustą listę, gdy robot nie ma frameworka albo plik jest pusty.

        Błąd pliku wiedzy (`KnowledgeError`) przechodzi do wołającego. Czyta: `plan`, `context`.
        """
        # Robot bez frameworka nie ma pliku wiedzy; pusty plik nie trafia do promptu
        knowledge_path = self.plan.framework_knowledge_path
        knowledge_text = self.context.knowledge.read_file(knowledge_path) if knowledge_path else ""
        knowledge_blocks_lst = [{"sciezka": knowledge_path, "tresc": knowledge_text}] if knowledge_text else []

        return knowledge_blocks_lst

    def _save_flow(
        self,
        flow_name: str,
        title_text: str,
        generated_text: str,
    ) -> str:
        """Zapisuje przebieg w `notatki/<flow_name>.md` z nagłówkiem pisanym przez kod (tytuł z nazwą robota i data) i zwraca ścieżkę pliku.

        Czyta: `project_map`, `context`.
        """
        # Nagłówek: tytuł z nazwą robota i dzień wygenerowania; pod nim sekcje od modelu
        title_line = title_text.replace("<robot>", self.project_map.project_name)
        generated_line = self.GENERATED_LINE_TEMPLATE.replace("<data>", datetime.date.today().isoformat())
        flow_text = f"{title_line}\n\n{generated_line}\n\n{generated_text.strip()}\n"

        # Zapis w katalogu wyników
        flow_path = self.context.output.write_text(f"{self.FLOWS_DIR}/{flow_name}.md", flow_text)

        return flow_path
