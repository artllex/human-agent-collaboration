# Powrót do pracy w kilku rozmowach · 0.5.0

[English](conversation-roles.md) · [Przewodnik](../chatgpt/guide.pl.md) · [Przykładowa karta](../examples/project-card.example.md)

## Konfiguracja karty

1. Ustal stały kod projektu i jedną prywatną kartę na każdy zakres dostępu. Za zgodą użyj dokumentu z kontrolą wersji dostępnego dla właściwych rozmów, np. pliku Biblioteki, jeśli dany klient go obsługuje. Sprawdź dostęp w każdej używanej aplikacji. ID wskazuje plik, samo nie daje uprawnień.
2. W instrukcjach projektu obok odwołania do przewodnika wstaw poniższy tekst. Zastąp znaczniki właściwymi wartościami. Lokalnie kartę można wskazać uzgodnioną prywatną ścieżką. Własne dopiski umieść poza blokiem zarządzanym przez instalator. Nie ujawniaj zastrzeżonych nazw i ID we wspólnych instrukcjach ani w repozytorium.
3. Sprawdź, jakie wersje można rzeczywiście odzyskać. Chroń niezależną kopię zgodnie z uprawnieniami. Instrukcje nie włączają synchronizacji ani monitorowania w tle.

> Projekt `<KOD>`. Karta `<MAGAZYN>` / `<ID_KARTY>`. Przy zwykłym wznowieniu i przed zależną decyzją, scaleniem lub pokazem odczytaj w obecnym zakresie uprawnień dokładnie tę kartę. Sprawdź kod, wersję, przedsięwzięcie, prowadzącego, decyzje i korekty. Zgłoś brak dostępu. Nie wybieraj po tytule. Przy zmianach i przejęciu roli stosuj §12 przewodnika. Zapis tylko za zgodą, z kontrolą wersji i ponownym odczytem.

**Próba.** Powiedz „Wróćmy do Atlasu”. W przykładowej karcie prowadzi chat-05. D1 wymaga zachowania filtra edytora, żeby ułatwić kolejne eksporty. Gość jest wyjątkiem. Korekta C1 ogranicza wynik z pracowni do wersji 2.3. Następny krok to sprawdzenie eksportu edytora na laptopie pokazowym. Propozycja dotycząca Beacon pozostaje osobną sprawą.

## Role i przejęcie

| Rola | Zadanie |
| --- | --- |
| Jedna rozmowa archiwisty i audytora dla całego projektu | Na żądanie porównuje źródła, wskazuje miejsce powrotu, luki, konflikty i skutki zmian. |
| Główna dla każdego przedsięwzięcia | Prowadzi cel, wymagania, decyzje z powodami i wyjątkami oraz plan. |
| Pokaz | Demonstruje sprawdzoną wersję w określonym środowisku. Przekazuje odkryte luki. Sam pokaz nie upoważnia do zmian. |
| Utrzymanie | Odtwarza usterkę, przekazuje skutek naprawy, zakres prób i pozostałe ryzyko. |
| Badania, opcjonalnie | Rozróżniają hipotezę i wynik oraz wskazują warunek zmiany rekomendacji. |

Role można łączyć. Na mapie zachowaj przedsięwzięcie, rolę, stabilne wskazanie wątku, przypisanie przez autora albo przypuszczenie, datę sprawdzenia, źródło i otwartą sprawę. Jeśli archiwista jest niedostępny, wróć do uprawnionych źródeł. Po rozwidleniu porównaj różnice, wspólną historię licz raz.

Samo przypisanie roli nie upoważnia do uruchomienia agenta ani kontaktu z inną rozmową. Stosuj §7 i §14 [przewodnika](../chatgpt/guide.pl.md). Wspólną zależność sprawdza jedna osoba lub agent, chyba że chodzi o niezależną kontrolę. Przekazuj wyłącznie potrzebne zmiany, dowody i ograniczenia. Prowadzący sprawdza syntezę względem celu, zachowując wyjątki i rozbieżności.

Pytanie o powrót nie zleca otwarcia rozmowy. Twórz ją tylko na prośbę. Zweryfikuj utworzenie i przypisanie do projektu oddzielnie. Po niepewnym wyniku sprawdź stan przed ponowieniem. Bez narzędzi podaj tekst do ręcznego użycia. Zmiana prowadzenia wymaga wskazania autora. Następca sprawdza dostęp i odtwarza cel, decyzję z powodem, wyjątek, sprawdzony stan, lukę, odpowiedzialnego i następny krok. Dopiero wtedy odnotuj poprzednika, następcę i przyjęty zakres.

## Zapis i konflikt

Każda uprawniona rozmowa może raz odnotować istotną zmianę z datą, źródłem, powodem, zakresem, dowodem i jego granicami, zainteresowanymi rolami i następnym krokiem. Oddziel decyzję od propozycji, wykonania, relacji i weryfikacji. Zachowaj datę zdarzenia osobno od sprawdzenia. Diagnostyka zostaje u wykonawcy. Korekta wskazuje, co zastępuje i co nadal obowiązuje.

Sprawdź osobno prawo odczytu i zapisu. Użyj odczytanej wersji jako warunku aktualizacji. Odczytaj to samo ID, potwierdź wersję, wpis i zachowanie innych zmian. Po konflikcie lub niepewnym wyniku odczytaj kartę na nowo. Porównaj ID i treść. Na świeżej wersji ponów tylko niesprzeczny, brakujący wpis z tym samym ID. Przy kolizji ustaleń wstrzymaj sporną część. Nie nadpisuj karty ze starego eksportu.

Bez bezpiecznej kontroli wersji wyznacz jednego redaktora. Gdy nie ma dostępu, pracuj z dozwolonego fragmentu, zaznacz niepewną aktualność i nazwij lukę. Nie zakładaj drugiej karty. Bez bezpiecznego kanału pozostaw krótką notatkę do ręcznego przekazania. Nie zmieniaj statusu decyzji z powodu braku potwierdzenia zapisu.

> **Do przekazania · Atlas · C1.** Przegląd próby 12 wycofuje z V1 twierdzenie o wersji 2.4. W pracowni sprawdzono 2.3. D1 obowiązuje. Przed zmianą pokazu sprawdź eksport edytora na laptopie. Zapis we wspólnej karcie niepotwierdzony.

## Mikroraport zasobów

„Pokaż koszt tej odpowiedzi” i „Mikroraport zasobów HAC” dotyczą wskazanej lub ostatniej merytorycznej odpowiedzi. Działają też przy wyłączonym podglądzie. Przy niejednoznacznej wersji doprecyzuj wybór. Wskaż, co sprawdzono, które wyniki zachowały ważność, udział agentów, źródło i zakres pomiaru. Zaznacz braki, zwłaszcza gdy dysponujesz tylko sumą dla sesji. [Lokalne narzędzia](local-tools.md) są opcjonalne.

## Plan pomiaru

1. Oddziel koszt krótkiej instrukcji od kosztu użytej funkcji. Porównaj zwykłą odpowiedź bez HAC i z minimalną instrukcją, potem cztery ustawienia przy tej samej instrukcji. Sprawdź wyłączony podgląd i pomiar, sam podgląd, sam pomiar i oba razem. Do oszacowania różnicy zmieniaj jeden czynnik. Działania wynikające z jego użycia wlicz do skutku.
2. Przed próbą ustal zadanie, model, ustawienia, źródła, narzędzia, uprawnienia, stan pamięci i cache oraz kryterium poprawności. Użyj świeżych porównywalnych kontekstów, kolejności AB i BA. Zachowaj wymagane zabezpieczenia.
3. Sprawdź osobno dla każdego klienta dwie różne tury kontrolne i próbę bez jednoznacznego ID. Przypisz pomiar tylko do potwierdzonej wersji odpowiedzi. Odróżniaj czas od wysłania do wyniku, czas narzędzi i interfejsu oraz oczekiwanie na użytkownika. Nie sumuj równoległych operacji. Wejście i wyjście licz raz wraz z rozłącznymi próbami i agentami. Cache i składowa rozumowania są już w odpowiednich sumach.
4. Podaj medianę różnic B − A, rozrzut, liczbę par, odsetek poprawnych wyników, interwencje i przyczyny wykluczeń. Sprawdź koszt jednej odpowiedzi i dojścia do celu z korektami. Pokazuj znany koszt przerwanych prób osobno. Przy niepełnym pomiarze, innych zmianach lub odwróceniu kierunku różnic pozostaw wniosek otwarty. Brak danych nie jest pomiarem zera.

Przełączenie podglądu nie zmienia retencji. Przy mikroraporcie ponownie sprawdź uprawnienia, także do metadanych. Nie odtwarzaj czynności przez ponowne wykonanie. Do pomiaru użyj minimum dozwolonych danych bez treści rozmów i parametrów narzędzi. Ewentualna ciągła rejestracja wymaga osobnego uzgodnienia zakresu, kosztu, czasu przechowywania i usuwania.
