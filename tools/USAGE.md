# Local Codex audit / Lokalny audyt Codex

Python 3.10+ · `hac_meter.py`, `hac_usage.py`, `hac_observe.py`

```sh
python -B tools/hac_meter.py audit --sessions DIR --session UUID1 --session UUID2
python -B tools/hac_meter.py audit --sessions DIR --session UUID1 --turn TURN_UUID
```

## English

Replace `DIR` with an authorized local rollout directory and the placeholders with full lowercase UUIDs. Use `session_meta.payload.id` for each distinct thread. A child can share its parent's `session_id`. List each child explicitly. The command scans names recursively and reads only matching `rollout-*-UUID.jsonl` files. It writes no files and prints JSON in argument order without messages, paths or IDs.

- `complete` covers the selected recorded turns only. A gap, missing usage, duplicate turn, unfinished selection or uncertain inheritance gives an `issue`, `total: null` and exit code 1. Inherited history requires an explicit `subagent_history_start_ordinal` and contiguous ordinals. Review the log locally before retrying.
- `total_tokens` adds input and output once. Cache and reasoning are included subsets. Missing components are omitted. These counters do not measure account charges.
- `turn_ms` sums reported durations, including parallel work. `covered_ms` counts overlapping timestamp intervals once and excludes gaps. Both can include pauses. Unknown clocks and actual user wait (`user_wait_ms`) are `null`.

## Polski

Zastąp `DIR` dozwolonym katalogiem lokalnych logów, a identyfikatory pełnymi UUID zapisanymi małymi literami. Dla każdego wątku użyj `session_meta.payload.id`. Podagent może dzielić `session_id` z wątkiem nadrzędnym. Wskaż każdego podagenta osobno. Polecenie przegląda nazwy w podkatalogach i czyta tylko pasujące pliki `rollout-*-UUID.jsonl`. Niczego nie zapisuje. Zwraca JSON w kolejności argumentów bez wiadomości, ścieżek i identyfikatorów.

- `complete` dotyczy tylko wybranych zarejestrowanych tur. Luka, brak licznika, powtórzona tura, niedokończona praca lub niepewne pochodzenie dają `issue`, `total: null` i kod wyjścia 1. Odziedziczoną historię można oddzielić przy jawnej granicy `subagent_history_start_ordinal` i ciągłej numeracji. Przed ponowieniem sprawdź log lokalnie.
- `total_tokens` sumuje wejście i wyjście. Cache i rozumowanie już się w nich zawierają. Brakujące składowe są pomijane. Liczniki nie określają opłat.
- `turn_ms` sumuje raportowane czasy tur, w tym pracę równoległą. `covered_ms` liczy wspólne odcinki czasu raz i pomija przerwy między turami. Oba pomiary mogą zawierać postoje. Brak pomiaru czasu oraz rzeczywiste oczekiwanie użytkownika (`user_wait_ms`) oznaczono jako `null`.
