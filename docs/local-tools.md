# HAC 0.5 · Local tools / Narzędzia lokalne

Python 3.10+ and the standard library are enough for the Python tools. Run the examples from the root of the source distribution. The optional text-only assistant package does not execute programs. No command below enables background collection.

Wystarczy Python 3.10+ bez dodatkowych bibliotek. Przykłady PowerShell uruchamiaj w katalogu źródeł. Sam przewodnik tekstowy nie uruchamia skryptów. Przykłady nie włączają monitorowania w tle.

## 1. Project card / Karta projektu

Use [a fictional card](../examples/project-card.example.md) for a read-only trial. Choose an authorized private directory and a unique project code for real work. One card can cover several initiatives with the same audience. Keep different access scopes separate. A project code is only an identity check. Filesystem permissions still apply.

W [karcie demonstracyjnej](../examples/project-card.example.md) sprawdź, kto przejął Atlas oraz jaki wynik wycofano. Właściwą kartę przechowuj w uzgodnionym prywatnym katalogu. Zarejestruj w instrukcji projektu kod, stabilne wskazanie i zakres dostępu. Przy wznowieniu odczytaj najnowszą wersję i sprawdź korekty.

```powershell
python -B tools/hac_card.py read examples/project-card.example.md --project DEMO
```

Create a local trial in an empty, private directory. Replace the sample path as needed. Do not mix a Library version number and the local version string.

W pustym prywatnym katalogu utwórz testowy plik. W przykładzie nowy katalog otrzymuje niepowtarzalną nazwę. Wersja lokalna jest skrótem bajtów pliku.

```powershell
$dir = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
$card = Join-Path $dir.FullName 'trial.md'
python -B tools/hac_card.py init $card --project TRIAL
$state = python -B tools/hac_card.py read $card --project TRIAL
if ($LASTEXITCODE -ne 0) { throw 'Read failed' }
$version = $state[0].Split(' ')[1]
python -B tools/hac_card.py add $card --project TRIAL --expect $version --id D1 --initiative Atlas --kind decision --source brief-1 --text 'Keep the filter for repeated exports. Guests are exempt.'
python -B tools/hac_card.py read $card --project TRIAL
```

Use `role --help` for ownership. Use initiative `"@project"` for its archivist. A transfer names the predecessor, the new thread and the owner's decision. A correction cites an earlier entry and what remains true. All writers must use the same local path and the same locking protocol. After an uncertain result or conflict, read again, check the operation ID and reconcile changes. Do not force a write or clear an active lock.

Polecenie `role --help` opisuje przypisanie ról i przejęcie pracy. Wszyscy autorzy muszą korzystać z tego samego mechanizmu i tej samej lokalnej ścieżki. Po konflikcie lub niepewnym wyniku ponownie odczytaj stan i sprawdź identyfikator wpisu. Jeśli operacja już się powiodła, zachowaj jej ID. Nie nadpisuj nowszej treści. Zachowaj niezależną kopię.

## 2. Reports / Podgląd i mikroraport

One JSON object per line on standard input. The following input is synthetic. The turn envelope and the list of actions come from the caller. The script does not read other conversations or infer methods from text.

Dane wejściowe przekazuje użytkownik lub uprawnione narzędzie. Ten fikcyjny przykład pokazuje próbę zapisu, którą odrzucono.

```powershell
$row = '{"id":"r2","kind":"answer","actions":[{"method":"knowledge-capture","operation":"write","status":"rejected","evidence":"observed"}],"clock":"tool","ms":240}'
$row | python -B tools/hac_observe.py preview r2
$row | python -B tools/hac_observe.py micro r2 --lang en
```

Select by answer ID, or use `micro --user QUESTION_ID`. Specify `--session` and `--version` to distinguish revisions. Without a selector, `micro` finds the last substantive answer. Evidence can be confirmed, observed, reconstructed or absent. Keep source permissions current. The script cannot revoke existing copies.

Możesz wskazać odpowiedź, pytanie, sesję i wersję. Bez wskazania `micro` dotyczy ostatniej odpowiedzi merytorycznej. Parametry dostępu nie zastępują uprawnień systemowych. Dla strumienia JSONL jednej zakończonej tury Codex CLI użyj `python -B tools/hac_observe.py usage` na standardowym wejściu. Nie udostępniaj oryginalnego strumienia ani jego zawartości.

For A/B comparisons feed `compare` a plan followed by pairs. Each result references the same task and configuration. Vary only the declared feature, alternate order, and specify coverage. See [the executable examples](../tests/test_observe.py). Input includes cached tokens. Output includes reasoning tokens. Count each call once. Do not infer the cost of a method from a single turn.

Przy porównaniu A/B zadeklaruj badany czynnik i wariant bazowy. Pozostałe warunki pozostaw stałe. Porównuj różnice B − A. Przykłady rekordów są w [testach](../tests/test_observe.py). Odróżniaj czas całej odpowiedzi, wskazanie interfejsu i czas narzędzi.

## 3. Optional Codex Meter reader / Odczyt z Codex Meter

Use a trusted checkout of [Codex Meter](https://github.com/artllex/CodexMeter/tree/d6713de5c5b8921c04e2c3ba2de1cfa89f67c12c) at this exact revision, PowerShell 7.2+ and an explicitly authorized local session file. The optional helper verifies the normalized contents of the two C# source files before compiling them in a separate process. The parser sees the selected file. Only the matching counters and flags are returned to Python. It does not use a running Meter instance, modify its installation, or scan the session directory.

Podaj ścieżkę do zaufanych źródeł wskazanej wersji, jeden dozwolony plik sesji, jego ID i ID tury. To opcjonalny odczyt na żądanie z wykorzystaniem parsera Meter. Wymaga dostępu do pliku na danym komputerze. Same tytuły i godziny nie identyfikują wiarygodnie wiadomości. Wykonanie wymaga rzeczywistych wartości w zmiennych.

```powershell
python -B tools/hac_meter.py --meter-source $MeterSource --session-file $SessionFile --session $SessionId --turn $TurnId --id r2 | python -B tools/hac_observe.py micro r2
```

If you already have an authorized JSONL projection of PromptUsage on standard input, omit both paths. Required fields are SessionId, Key (session UUID, colon, turn UUID), InputTokens, OutputTokens, Tokens, Complete, Failed, Cancelled and Partial. Use a non-sensitive unique local alias for each selected response. A timestamp fallback or ambiguous ID fails closed. The result intentionally omits prompts, raw arguments, paths, original IDs and unverified wall time. Its coverage is partial, even when the selected turn finished. No automatic mapping to a web conversation is assumed.

Bez ścieżek program przyjmuje wybrane rekordy PromptUsage ze standardowego wejścia. Nie wyprowadza treści rozmów ani surowych identyfikatorów. Numerów nie należy przypisywać innym agentom i sesjom. Brak danych należy pozostawić jako brak pomiaru.

## 4. Selected sessions / Wybrane sesje

For an optional local audit, select only authorized sessions by UUID. The Python command below uses the local session files. It is separate from the Meter source adapter above. Replace the placeholders with real values. Use `--turn` only with one session. See [usage and coverage](../tools/USAGE.md) before interpreting the results.

Do audytu wybierz wyłącznie dozwolone sesje po UUID. Podstaw ścieżkę i identyfikatory. Polecenie z `--turn` dotyczy jednej tury w jednej sesji. Przy kilku sesjach powtórz `--session` i pomiń `--turn`. Przed interpretacją sprawdź [zakres pomiaru](../tools/USAGE.md).

```powershell
python -B tools/hac_meter.py audit --sessions DIR --session UUID --turn TURN_UUID
python -B tools/hac_meter.py audit --sessions DIR --session UUID --session OTHER_UUID
```

A session total may cover many answers. Report it as such. Missing or partial data cannot establish full cost or savings.

Suma dla całej sesji może obejmować wiele odpowiedzi. Nie przypisuj jej pojedynczej odpowiedzi. Niepełne dane nie wystarczają do oceny całkowitego kosztu ani oszczędności.
