# Konta wydawców PageVM i OQLLM

Uruchom w prywatnym repozytorium z Pythonem 3.11+, Git, Lockerless CLI z aktywnym kontem, CoTutorial i Firefoksem. Sprawdź konto poleceniem `lockerless whoami`. Narzędzie korzysta z bieżącej konfiguracji skarbca.

```sh
python3 app/publisher/access.py guide --mail
```

CoTutorial uruchamia lokalny przegląd metadanych. Otwiera formularz nowego wpisu Lockerless, stronę zgłoszeń PersonAuth i raport. Flaga `--mail` otwiera dodatkowo stronę webmail.oqllm.com. Pomiń ją, jeśli korzystasz z innego operatora. Kod wyjścia 2 z wynikiem `awaiting_human` oznacza oczekiwanie na właściciela. Po błędzie sprawdź status pierwszego kroku przed użyciem starszego raportu.

## Uzupełnienie wybranego dostępu

1. W raporcie wybierz portal. Zacznij od P0. Potwierdź konto i rolę wydawcy w jego panelu.
2. W Firefoksie wybierz menu **Hasła** lub wpisz `about:logins`. Wyszukaj dokładną domenę logowania. Przy SSO użyj dotychczasowego dostawcy. Pozostaw jego dane przypisane do jego domeny.
3. Dla jednego własnego konta bez wpisu otwórz [Nowy sekret](https://lockerless.com/?tab=add), wybierz **Login + Hasło** i podaj rzeczywisty origin logowania z HTTPS. Nadaj unikalną nazwę. Nie zastępuj wpisów katalogowych. Jeśli masz już plik przygotowany wyłącznie dla wybranego konta, [Szybki import](https://lockerless.com/?tab=import) pozwala sprawdzić znalezione wpisy przed zapisem. Nie eksportuj całego profilu.
4. Potwierdź logowanie bezpośrednio u dostawcy. Zachowaj kod jednorazowy dla siebie. Po zmianie wpisów uruchom `python3 app/publisher/access.py report` i przeładuj raport.

Przykładowe polecenie dla operatora przy braku dostępu do JetBrains

> Otwórz panel JetBrains Marketplace w Firefoksie. Sprawdź, z którego konta JetBrains korzysta wydawca. Jeśli w moim skarbcu Lockerless brakuje tego konta, dodaj tylko wybrany wpis na dokładnej domenie logowania. Pozostaw istniejące wpisy bez zmian. Potwierdź rolę Developer w panelu. Zwróć sam status.

## Zakres kontroli

Lista obejmuje 15 paneli. Plik `portals.json` zawiera publiczne adresy i wymagania. Test porównuje je z katalogiem `docs/SERVICE/marketplaces.csv`, gdy jest dostępny. Wpisy z samym URL są pomijane. Klucz API, konto u dostawcy logowania i rola wydawcy to trzy niezależne informacje. MCP Registry wymaga sprawdzenia własności nazwy. Wpisy z innym zakresem, wieloma domenami lub po terminie wymagają kontroli. Wyboru konta dokonuje właściciel.

Raport i pokwitowanie ostatniego uruchomienia pozostają w ignorowanym katalogu `.subactor/recovery/publisher/` głównego repozytorium. Historia uruchomień znajduje się w podkatalogu `runs`. Aby po wykonaniu kroku właściciela odnotować to w CoTutorial, ustaw `COTUTORIAL_RUNS_DIR` na pełną ścieżkę tego podkatalogu i użyj polecenia wznowienia z własnego uruchomienia. Potwierdzenie kroku jest deklaracją operatora. Prawa do publikacji weryfikuje sam portal.

Program nie odczytuje profilu przeglądarki, skrzynki ani wartości sekretów. Nie wysyła zgłoszeń, nie nadaje ról i nie zmienia skarbca. Nie publikuj raportu, pokwitowań ani katalogu narzędzia razem z aplikacją webową.

Testy uruchom poleceniem `python3 -m unittest discover -s tests -p 'publisher*.py'`.
