# Autopsy EU Identifiers – Identyfikatory UE

[English documentation](README.md)

**Wersja 1.8 — niezależny moduł ingest do programu Autopsy**

Moduł wyszukuje w dokumentach numery mogące odpowiadać identyfikatorom osobowym, firmowym i rachunkom bankowym. Sprawdza budowę numerów i dostępne algorytmy cyfr kontrolnych z użyciem dołączonej biblioteki `python-stdnum`. Może wykorzystywać tekst zapisany wcześniej przez Keyword Search, w tym tekst rozpoznany przez OCR, albo czytać pliki samodzielnie bez OCR.

**Autor i opiekun projektu: Robert Tomasik.** Projekt jest inicjatywą prywatną. Kod opracowano przy pomocy Claude’a i ChatGPT. Jest to niezależny dodatek, a nie oficjalny produkt Autopsy, Policji ani Europolu.

## Wymagania

- Moduł przetestowano w Autopsy **4.23.1 w systemie Windows**, z wbudowanym środowiskiem Jython 2.7.
- Innych wersji Autopsy i systemów operacyjnych nie zweryfikowano.
- Interfejs modułu jest w języku polskim.
- Moduł jest samowystarczalny pod względem dołączonej biblioteki walidatorów. Rozpoznawanie skanów wymaga OCR skonfigurowanego w Autopsy.

## Instalacja

1. Pobierz archiwum instalacyjne wersji 1.8 z sekcji **Releases** niniejszego repozytorium i rozpakuj je.
2. W Autopsy wybierz **Tools → Python Plugins**, żeby odnaleźć folder modułów Pythona. Zwykle jest to `%APPDATA%\autopsy\dev\python_modules`.
3. Zamknij Autopsy. Jeśli moduł był już zainstalowany, wykonaj kopię wcześniejszego folderu poza katalogiem modułów i usuń jego starą wersję, w tym wygenerowane pliki `.class`.
4. Skopiuj folder `IdentyfikatoryUE` do folderu modułów Pythona. Powinien zawierać pliki `IdentyfikatoryUE.py`, `wykrywanie_ue.py` oraz katalog `stdnum`. Nie kopiuj całego katalogu repozytorium ani samego archiwum ZIP do katalogu modułów.
5. Uruchom Autopsy. Na liście modułów ingest pojawi się **Identyfikatory UE**.

## Użytkowanie

### Tryb zalecany: tekst z Keyword Search

Najpierw uruchom **File Type Identification**, **Embedded File Extractor** oraz **Keyword Search**. Przy analizie skanów w Keyword Search włącz OCR i zapisywanie tekstu w indeksie Solr. Sprawdź również ograniczenia wielkości plików PDF i obrazów. Poczekaj na zakończenie tego przebiegu.

Następnie uruchom **Identyfikatory UE** dla tego samego źródła danych, wybierając **Tekst z Keyword Search (domyślnie)**. Moduł czyta dostępny w indeksie tekst, nie otwiera ponownie oryginalnych plików i nie wykonuje OCR.

Gdy historia sprawy nie potwierdza zakończonego Keyword Search, moduł ostrzega, ale nie blokuje analizy. Samo zakończenie Keyword Search nie gwarantuje kompletności indeksu ani poprawnego OCR.

### Tryb alternatywny: otwieranie plików

Wybierz **Otwieraj pliki (bez OCR)**. Moduł odczytuje tekst z obsługiwanych dokumentów za pomocą parserów Autopsy i stosuje odczyt rezerwowy do zwykłych plików tekstowych. Nie rozpoznaje tekstu na obrazach i w PDF-ach bez warstwy tekstowej.

### Pozostałe ustawienia

- Wybór państw (27 państw UE) oraz osobno grup: identyfikatory osób, firm i rachunki bankowe.
- Tagowanie dokumentów bez tekstu i dokumentów z niepełnym odczytem (domyślnie włączone).
- Zapis kontekstu: do 40 znaków z każdej strony pierwszego zapisanego wystąpienia, ze znormalizowanymi odstępami (domyślnie wyłączony).
- Limit różnych numerów na rodzaj i plik: domyślnie 5000. Przycięcie wyników jest sygnalizowane w komunikacie modułu.

## Gdzie są wyniki?

- **Tags**: oznaczone pliki według rodzaju identyfikatora, np. PESEL, NIP, REGON, RACHUNEK, IBAN, VAT.
- **Data Artifacts → Identyfikatory**: numer zapisany jako tekst, rodzaj, państwo lub państwa, pasujące reguły, ścieżka, źródło tekstu i ewentualny kontekst.
- **Koperta**: komunikaty ostrzegawcze i podsumowanie przebiegu, przycięte wyniki, brak tekstu i błędy.
- **Generate Report → Excel Report → All Results → Choose Result Types → Identyfikatory**: osobny arkusz w raporcie. W rzeczywistym raporcie Excel sprawdzono, że pełne 26 cyfr polskiego NRB pozostaje tekstem. Tagi plików znajdują się w arkuszu Tagged Files, a kolumna Tags w tabeli artefaktów może być pusta. Raportu HTML nie zweryfikowano oddzielnie.
- Ponowny przebieg z identycznymi ustawieniami nie dopisuje identycznych artefaktów. Istniejące wyniki pozostają w sprawie; zmiana parametrów nie przelicza wstecz już zapisanych rezultatów.

## Zakres i ograniczenia

Można wybierać spośród wszystkich państw UE, ale **nie oznacza to obsługi wszystkich typów identyfikatorów w każdym państwie**. Dla Polski sprawdzane są PESEL, NIP, REGON dziewięciocyfrowy i NRB; ponadto moduł kontroluje IBAN, VAT oraz wybrane krajowe identyfikatory osobowe i firmowe. Szczegółowy zakres reguł znajduje się w kodzie `wykrywanie_ue.py`. Jeden ciąg może spełniać reguły różnych państw.

Trafienie oznacza zgodność numeru z zaimplementowanymi regułami budowy i kontroli — **nie potwierdza nadania numeru ani związku z konkretną osobą, firmą lub sprawą**. Możliwe są fałszywe trafienia i pominięcia. Moduł nie odpytuje żadnych rejestrów i nie przesyła analizowanych danych do sieci. Nie wykonuje własnego OCR. Wyniki zależą m.in. od jakości OCR, ekstrakcji tekstu, indeksowania, formatu pliku i ustawionego limitu.

W przypadku PDF-a ze skanami trafienie może być przypisane do obrazu wydobytego z PDF-a — ścieżka pliku wskazuje dokument nadrzędny. Brak tagu nie świadczy o przeszukaniu każdej strony dokumentu.

Numery identyfikacyjne i kontekst mogą stanowić dane osobowe. Należy odpowiednio chronić sprawy Autopsy i raporty, analizować wyłącznie materiał, do którego ma się uprawnienia, oraz weryfikować wyniki w materiale źródłowym.

## Testy i zgłaszanie problemów

W [TESTING.md](TESTING.md) opisano rzeczywiste testy Autopsy i testy algorytmów. Przeprowadzono podstawowe testy na niewielkich danych przykładowych. Nie zweryfikowano działania na wielkich zbiorach materiału, wszystkich zagranicznych identyfikatorach w rzeczywistym Autopsy, innych wersjach programu ani raportu HTML.

Przy zgłaszaniu błędu podaj wersję Autopsy, ustawienia analizy, oczekiwany i rzeczywisty wynik oraz materiał umożliwiający powtórzenie błędu. **Nie publikuj danych z rzeczywistej sprawy, logów zawierających dane osobowe ani raportów dowodowych.**

## Licencja

Kod projektu i dokumentację udostępnia się na warunkach [Apache License 2.0](LICENSE), z wyjątkiem osobno licencjonowanej biblioteki `python-stdnum` 1.20, udostępnianej na licencji LGPL-2.1-or-later. Jej kod źródłowy, oryginalną licencję i informacje o zmianach dołączono do pakietu. Szczegóły: [NOTICE](NOTICE) i [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Moduł jest udostępniany w stanie, w jakim się znajduje, bez gwarancji kompletności i poprawności rezultatów kryminalistycznych.
