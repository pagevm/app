---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "marketplaces",
  "kind": "service",
  "version": 3,
  "title": "Konta wydawców i aktualizacje integracji PageVM i OQLLM",
  "status": "proposed",
  "owner": "pagevm/app",
  "scope": "repository",
  "updated": "2026-12-21",
  "source_revision": "6f89cab09c1fe7bd49942902e86019ac667665b5",
  "priority": "P2",
  "evidence": ["repo://docs/SERVICE/marketplaces.csv", "repo://docs/SERVICE/lockerless-portals.json", "https://github.com/oqllm/oqllm/blob/a79557ac5bf4a4a1f460d36a0d58c0d5b10546e0/packages/cli/README.md"]
}
---

# Konta wydawców i aktualizacje integracji PageVM i OQLLM

<!-- docs:section summary -->
## Cel i rezultat

[Lista 15 paneli](marketplaces.csv) zawiera adresy, role, pierwsze zgłoszenia, aktualizacje i źródła. Zacznij od zdalnego MCP OQLLM. Studio PageVM i lokalne warianty modeli pozostają prywatne. Zapis adresu w Lockerless nie nadaje uprawnień wydawcy.

<!-- docs:section details -->
## Kolejność prac

| Etap | Dostęp | Pierwsze wydanie i aktualizacje |
|---|---|---|
| P0 | [MCP Registry](https://modelcontextprotocol.io/registry/quickstart) i GitHub | Wybierz właściciela nazwy, np. com.oqllm/chat po potwierdzeniu domeny. Wskaż publiczny transport w remotes. Kolejne [wersje](https://modelcontextprotocol.io/registry/versioning) zachowują nazwę. |
| P0 | [ChatGPT](https://developers.openai.com/plugins/deploy/submission) i [Claude](https://claude.com/changelog/claude-directory-submission-portal) | Zweryfikuj organizację OpenAI, domenę i płatny plan Claude. Dla usługi chronionej zapewnij [OAuth](https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy), konto testowe i politykę prywatności. |
| P1 | VS Code i Open VSX | Przygotuj VSIX. Microsoft i Eclipse wymagają oddzielnych rejestracji. Sprawdź licencję i prawa do nazwy. |
| P1 | [JetBrains](https://plugins.jetbrains.com/docs/marketplace/roles.html) i Cursor | JetBrains wymaga osobnego pluginu. Dla Cursor sprawdź warunki dostępu do źródła przed zgłoszeniem. |
| P2 | Zapier, Make i Slack | Najpierw przetestuj prywatne akcje, zgodę użytkownika i cofanie dostępu. Przy zmianie uprawnień ponów wymaganą ocenę. |
| P2 | n8n, npm i PyPI | Przy prywatnych repozytoriach korzystaj z HTTP Request w n8n. Weryfikacja węzła wymaga [publicznego repozytorium](https://docs.n8n.io/integrations/creating-nodes/build/reference/verification-guidelines) i [potwierdzenia pochodzenia npm](https://docs.n8n.io/integrations/creating-nodes/deploy/submit-community-nodes/). PyPI służy do dystrybucji CLI. |

<!-- docs:section validation -->
## Weryfikacja w Lockerless

[Manifest](lockerless-portals.json) zawiera tylko publiczne adresy w polu url. Wpisy portal-pagevm-* należą do zakresu scope://pagevm.com/pagevm/marketplaces. Sprawdź skarbiec i podgląd przed importem.

~~~sh
lockerless import --file docs/SERVICE/lockerless-portals.json --dry-run
lockerless import --file docs/SERVICE/lockerless-portals.json
~~~

Po imporcie podgląd powinien wykazać 15 pominiętych nazw i 0 nowych. Porównaj także origin, zakres i pole url. Pominięcie nazwy nie potwierdza zgodności zawartości. Dane kont przechowuj osobno. Uprawnienie wydawcy potwierdź przez odczyt konkretnej organizacji i listy jej aplikacji.

<!-- docs:section risks -->
## Przed udostępnieniem

21 grudnia 2026 po wdrożeniu [oqllm/api@0bb6941](https://github.com/oqllm/api/commit/0bb694130d57f4f15f2dc3b497df949cc96716f9) na `https://api.oqllm.com` obie ścieżki metadanych OAuth (`/.well-known/oauth-protected-resource` oraz `/.well-known/oauth-protected-resource/mcp`) zwracają HTTP 200 (`authorization_servers: ["https://personauth.com"]`), a anonimowe `POST https://api.oqllm.com/mcp` zwraca HTTP 401 z nagłówkiem `WWW-Authenticate: Bearer resource_metadata="https://api.oqllm.com/.well-known/oauth-protected-resource"`. Przed zgłoszeniem sprawdź jeszcze interaktywną zgodę OAuth i odwołanie dostępu, konto testowe, politykę prywatności oraz dostęp organizacji wydawcy. Stały klucz API nie spełnia wymogów publicznej integracji zdalnej ChatGPT.

Zachowaj identyfikator oferty, poprzedni artefakt i zapis decyzji recenzenta. Wycofuj wadliwe wydanie przez panel wydawcy. Nie przesyłaj do katalogu prywatnych wag, kluczy ani danych użytkowników.
