# Human–Agent Collaboration

## HAC 0.6.0 · HPA

[Analiza precedensów historycznych](chatgpt/guide.pl.md) pomaga ocenić istotne decyzje. Zapytaj „Kiedy powinniśmy umożliwić tworzenie wtyczek? Sprawdź kontrprzykład”. Wybierz Light, Standard albo Deep lub pozostaw dobór agentowi. Pomijaj rutynowe zmiany.

**Sposób pracy człowieka z agentami AI.** Czternaście procedur pomaga dobrać zakres pracy, sprawdzać wyniki i pamiętać, dlaczego zapadła decyzja.

[English](README.md) · [Instalacja w ChatGPT](#jak-zacząć-w-chatgpt) · [Instrukcja po polsku](chatgpt/core.pl.txt) · [Pełny przewodnik](chatgpt/guide.pl.md) · [Licencja MIT](LICENSE)

## Co to zmienia w porównaniu ze zwykłą rozmową?

W zwykłym czacie możesz uzyskać bardzo dobrą odpowiedź, dopisując do każdego zadania ograniczenia, zakres sprawdzenia i oczekiwany sposób pracy. Tutaj ustalasz te zasady raz. Przy kolejnych zadaniach możesz pisać własnymi słowami. Agent ma sam dobrać potrzebną procedurę. Decyzja o kompromisie nadal należy do Ciebie.

| Spróbuj napisać | Co pozostaje do ustalenia | Po czym poznasz, że to pomaga |
| --- | --- | --- |
| „Zmieniłem tylko podpis wykresu. Co sprawdzić?” | Które wcześniejsze wyniki są nadal ważne? | Agent sprawdza widoczność podpisu, sąsiednie etykiety i eksport. Zachowuje wyniki kontroli obliczeń. Gdy zmienił się wspólny sposób wyświetlania jednostek, uwzględnia też inne wykresy. |
| „Czy możemy przejść na tańszy abonament?” | Z czego wolno zrezygnować? | Zachowuje ustaloną liczbę stanowisk i wymóg eksportu. Porównuje koszty roczne na tych samych warunkach. Przed rekomendacją pokazuje utracone funkcje. |
| „Zaznaczyłem dobrą odpowiedź. Umiem już to zrobić sam?” | Jak odróżnić rozpoznanie od samodzielności? | Daje jedno nowe zadanie bez podpowiedzi. Czeka na próbę i dopiero potem wskazuje lukę. |
| „Oceń proces, zanim cokolwiek zmienimy.” | Gdzie kończy się upoważnienie? | Rozdziela potwierdzone problemy i brakujące dane, wskazuje kolejny krok i pozostawia proces bez zmian. |

**Porównaj na własnym zadaniu.** Użyj dwóch nowych rozmów z tym samym modelem, narzędziami i materiałem. Tylko jednej udostępnij przewodnik. Jeżeli używasz globalnych instrukcji, upewnij się, że nie działają w obu próbach. Porównaj liczbę potrzebnych doprecyzowań, ponowionych czynności i przeoczonych kontroli. Przy prostym zadaniu krótsza odpowiedź może wypaść lepiej. Powyższe przykłady pokazują oczekiwane zachowanie. Nie są wynikami pomiaru.

**Dodaj własną preferencję.** W prywatnym projekcie możesz dopisać „Kiedy w tym kursie wyjaśniasz dwa powiązane pojęcia, zakończ jednym diagramem pokazującym ich związek”. Jednorazową prośbę o więcej szczegółów możesz ograniczyć do danej lekcji.

## Co nowego w wersji 0.5.0?

**Nakład pracy zależy od ryzyka.** Cztery raporty zależą od sposobu eksportu identyfikatorów. Warto zacząć od sprawdzenia próbki „0017”. Jeśli wynik narusza wymaganie, agent w granicach zgody poprawia wspólną przyczynę i sprawdza skutki w raportach. Korzysta z nadal aktualnych wyników. Gdy próby nie przynoszą informacji, zmienia podejście. Zachowuje wymagane kontrole.

**Ty decydujesz o delegowaniu.** Agent domyślnie pracuje samodzielnie. Przed dodatkową konsultacją uzasadnia, ilu agentów proponuje i co każdy miałby sprawdzić. Czeka na zgodę. Wyraźne polecenie skorzystania z agentów wystarcza w podanym zakresie. Możesz osobno określić trzy rzeczy w [bieżącej rozmowie](chatgpt/guide.pl.md).

| Wybór | Przykładowe polecenia |
| --- | --- |
| Delegowanie | „Pracuj samodzielnie, bez agentów”, „Pytaj przed użyciem agentów” lub „Masz swobodę konsultacji” |
| Nakład pracy | „Pracuj oszczędnie” lub „Priorytetem jest jakość” |
| Długość odpowiedzi | „Sprawdź dokładnie i odpowiedz w dwóch zdaniach”. |

**Zapytaj o dowody.** Polecenia „Pokaż koszt tej odpowiedzi” i „Mikroraport zasobów HAC” działają także przy wyłączonym podglądzie. Sprawdź, co zweryfikowano, jakie wyniki wykorzystano ponownie, ilu agentów pracowało oraz co udało się zmierzyć. Dostępne ustawienia i liczniki zależą od aplikacji oraz uprawnień. Oszczędności wymagają osobnego pomiaru.

## Karty projektu i podgląd od wersji 0.4

**Powrót do projektu.** Skonfiguruj [kartę i mapę ról](docs/coordination.pl.md) dla danego zakresu dostępu. Z przewodnikiem i potwierdzonym ID karty wystarczy „Wróćmy do Atlasu”. Agent powinien odnaleźć rozmowę prowadzącą, decyzję, wyjątek i następny krok albo wskazać lukę. Jedna rozmowa archiwisty i audytora obejmuje cały projekt. Każde przedsięwzięcie ma własną rozmowę główną.

**Podgląd i mikroraport.** Podgląd zaczyna wyłączony. „Włącz podgląd HAC” dodaje najwyżej jeden wiersz z nazwami użytych metod przy kolejnych odpowiedziach w tym wątku. „Wyłącz podgląd HAC” ukrywa wiersz. „Mikroraport HAC” działa w obu trybach. Możesz wskazać odpowiedź cytatem. Raport odróżnia potwierdzony skutek, próbę, rekonstrukcję i brak danych. Polecenia nie włączają rejestracji.

**Czas i tokeny.** Liczniki jednej odpowiedzi mówią o jej koszcie. Aby ocenić wpływ wybranej metody, porównaj próby z metodą i bez niej według [planu pomiaru](docs/coordination.pl.md#plan-pomiaru). [Opcjonalne narzędzia lokalne](docs/local-tools.md) do karty, raportów i dostępnych liczników działają oddzielnie od przewodnika.

## Preferencje od wersji 0.3

Współpraca może się pogłębiać podczas zwykłych rozmów, korekt i świadomych wyborów. Agent rozróżnia wypowiedziane wprost preferencje od przypuszczeń. Może sprawdzić hipotezę na niewielkim odwracalnym kroku, ustalić czy wzorzec występuje niezależnie i uwzględnić korektę. To samo kryterium może być właściwe dla jednego projektu i nieprzydatne w innym.

Zapytaj „Czego nauczyłeś się o moim sposobie pracy? Co rzeczywiście potwierdziłem?”. Przegląd preferencji powinien wskazywać źródło, zakres, stan i wyjątki. Możesz skorygować wpis, zawęzić jego obowiązywanie lub go wycofać. Rozpoczęcie pracy nie wymaga profilu ani ankiety.

Opcjonalny [lokalny rejestr preferencji](docs/platforms.md#private-preferences) rozdziela właścicieli i zakresy, umożliwia przegląd dowodów i aktywnych reguł, określenie terminu wygaśnięcia, wstrzymanie, wycofanie oraz usunięcie zarządzanych wpisów. Wymaga jawnej konfiguracji i dostępu lokalnego. Sam mechanizm nie dowodzi, że przewidywanie preferencji poprawi jakość pracy modelu. [Sprawdź na własnych zadaniach](docs/evaluation.md#evaluate-personalization-separately).

## Jak zacząć w ChatGPT

**Najprostszy wariant** działa bez Pythona i bez instalacji aplikacji.

1. Otwórz [krótką instrukcję](chatgpt/core.pl.txt) i skopiuj jej treść.
2. W ustawieniach ChatGPT wybierz Personalizacja → Instrukcje niestandardowe. Zachowaj kopię wcześniejszych ustawień. Połącz obie treści w dostępnym limicie.
3. Rozpocznij nową rozmowę. Opisz zadanie własnymi słowami.

**Pełny wariant dla projektu** wykorzystuje wszystkie metody. Wstaw krótką instrukcję w ustawieniach projektu ChatGPT. Pobierz [przewodnik po polsku](chatgpt/guide.pl.md) przyciskiem pobierania na stronie pliku i dodaj go jako źródło projektu. Zawartość współdzielonego projektu może być dostępna dla innych uczestników.

**Wariant dla kont z obsługą umiejętności** wykorzystuje [archiwum ZIP](packages/human-agent-collaboration.zip) z tej wersji. Zawiera instrukcję, czternaście tekstów i licencję. Po sprawdzeniu zawartości otwórz Wtyczki → Umiejętności → Dodaj i wybierz przesłanie z komputera. Dostępność i wynik kontroli zależą od platformy. Wersja angielska przewodnika zawiera polecenie odpowiadania w języku rozmówcy.

## Jak sprawdzić, czy to pomaga

Zapytaj „Po przesunięciu etykiety o cztery piksele co warto sprawdzić?”. Następnie zapytaj „A co, jeśli zmieniłem sposób zapisu stanu we wszystkich panelach?”.

Pierwsza sytuacja zwykle uzasadnia sprawdzenie wyglądu i sąsiednich elementów. W drugiej ważne są także przełączanie paneli, trwałość danych i ponowne otwarcie programu. To dobry sposób, by sprawdzić, czy agent rozpoznaje zmianę ryzyka.

## Codex, Claude Code i GitHub Copilot

Pobierz kod repozytorium i rozpakuj. W katalogu głównym uruchom podgląd, podstawiając ścieżkę do swojego projektu. Wymagany jest Python 3.10 lub nowszy.

```sh
python tools/setup_project.py install ../moj-projekt --target codex --dry-run
python tools/setup_project.py install ../moj-projekt --target codex
python tools/setup_project.py status ../moj-projekt --target codex
```

Inne cele to `claude` i `copilot`. Wycofanie dopisku wykonuje `python tools/setup_project.py remove ../moj-projekt --target codex`. Wspólny przewodnik zostaje w projekcie. Szczegóły opisuje [instrukcja techniczna](docs/platforms.md).

Jeżeli masz już zainstalowaną wersję 0.2, 0.3.0, 0.4.0 lub 0.5.0, zachowaj jej kopię i sprawdź plan aktualizacji poleceniem `python -B tools/setup_project.py upgrade ../moj-projekt --dry-run`. Następnie uruchom je bez flagi podglądu. Przy zmodyfikowanych blokach porównaj lokalne zmiany z nową wersją i zachowaj własne instrukcje. Aktualizacja przewodnika nie przenosi automatycznie zapisanych preferencji.

**Powrót do 0.5.0, 0.4.0 lub 0.3.0** obejmuje wszystkie zainstalowane cele i wspólny przewodnik. Z katalogu 0.6 uruchom `python -B tools/setup_project.py rollback ../moj-projekt --from-release ../hac-0.5.0 --dry-run`, wskazując katalog poprzedniej wersji z oryginalnymi plikami w `chatgpt/`. Aby przywrócić 0.3.0, wskaż katalog tej wersji. Po sprawdzeniu planu usuń flagę podglądu i powtórz polecenie. W ChatGPT przywróć wcześniej zachowane fragmenty instrukcji, przewodnik lub ZIP. Sprawdź osobno dodaną instrukcję karty. Karta i preferencje pozostają w swoim miejscu.

## Jak zachować prywatność

Przechowuj [własny profil](examples/profile.example.md) poza publicznym repozytorium. Opcjonalny [rejestr preferencji 0.3](tools/preferences.py) działa lokalnie i nie szyfruje wpisów. Dla każdego właściciela używa osobnej bazy. [Dotychczasowy rejestr 0.2](tools/memory.py) nadal działa z pierwotnymi ograniczeniami. Bazy nie synchronizują się same z ChatGPT. Usunięcie wpisu rejestru nie usuwa wcześniejszych rozmów, zewnętrznych kopii ani backupów. Asystent korzysta z dostępnych narzędzi i przekazanych źródeł. Zastosowanie procedur zależy od kontekstu i modelu.

Aby wycofać konfigurację w ChatGPT, usuń tylko dodany fragment instrukcji oraz dodany przewodnik lub umiejętność.
