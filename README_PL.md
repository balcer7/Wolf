# WILK v3.0 – projekt aplikacji Windows

Polskojęzyczna aplikacja desktopowa do przygotowywania raportów bezpieczeństwa i przygotowania cywilnego. Dane profilu i historia raportów są zapisywane lokalnie w `%APPDATA%\WILKv3`. Do generowania raportów potrzebny jest osobny klucz OpenAI API; subskrypcja ChatGPT nie obejmuje automatycznie rozliczeń API.

## Najprostszy sposób uzyskania instalatora Windows

Repozytorium zawiera workflow GitHub Actions, który buduje gotowy instalator na maszynie Windows:

1. Utwórz prywatne lub publiczne repozytorium GitHub i wgraj zawartość tego katalogu.
2. Otwórz zakładkę **Actions**.
3. Wybierz **Build WILK Windows installer** i kliknij **Run workflow** (albo poczekaj na automatyczne uruchomienie po wypchnięciu zmian do `main`).
4. Po zakończeniu zadania otwórz jego stronę i pobierz artefakt **WILK-v3-Windows-Installer**.
5. Wewnątrz ZIP-a artefaktu znajduje się `WILK-v3-Setup-3.0.0.exe`.

GitHub Actions wykonuje kompilację na Windows. Sam plik instalacyjny nie jest dołączony do źródeł, ponieważ bieżące środowisko przygotowania projektu nie jest systemem Windows i nie może wiarygodnie wygenerować natywnego instalatora Windows.

## Budowanie lokalne na Windows

Wymagania dla osoby budującej: Windows 10/11, Python 3.11+ (z opcją Add Python to PATH) oraz Inno Setup 6.

Uruchom PowerShell w katalogu projektu:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\build_windows.ps1
```

Gotowy instalator pojawi się w `installer\Output\WILK-v3-Setup-3.0.0.exe`.

## Instalacja końcowa

Użytkownik końcowy uruchamia tylko `WILK-v3-Setup-3.0.0.exe`. Program instaluje się w profilu użytkownika (bez uprawnień administratora), tworzy skrót w menu Start i domyślnie proponuje skrót na pulpicie. Dane użytkownika są przechowywane oddzielnie od katalogu programu i pozostają po odinstalowaniu.

Cicha instalacja dla wdrożeń zarządzanych:

```powershell
.\WILK-v3-Setup-3.0.0.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-
```

## Ustawienie AI

W aplikacji otwórz **Ustawienia AI**, wprowadź klucz API utworzony na stronie https://platform.openai.com/api-keys i sprawdź połączenie. Klucz jest zapisywany przez bibliotekę `keyring` w magazynie poświadczeń systemu Windows. Wywołania API są rozliczane oddzielnie od ChatGPT.

## Ograniczenia obecnej wersji

- Raporty są generowane na żądanie; aplikacja nie prowadzi monitoringu w tle.
- Źródła i wyniki wyszukiwania należy oceniać zgodnie z ich wiarygodnością; raport AI nie zastępuje komunikatów służb.
- Integracja jest realizowana przez OpenAI API, a nie przez przejęcie sesji logowania do ChatGPT.
- Przed publiczną dystrybucją zalecane są testy na czystych instalacjach Windows 10/11, podpis cyfrowy instalatora i przegląd bezpieczeństwa.
