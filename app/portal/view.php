<?php
declare(strict_types=1);
if (!defined('PAGEVM_VIEW')) {
    http_response_code(404);
    exit;
}
function fields(string $action, string $csrf, string $scope = ''): void { ?>
<input type="hidden" name="action" value="<?= $action ?>">
<input type="hidden" name="csrf" value="<?= $csrf ?>">
<input type="hidden" name="scope" value="<?= escape($scope) ?>">
<?php }
function entry(string $name, string $title, string $example, bool $demo = false): void {
    $alias = $name === 'alias'; ?>
<label><?= $title ?><input <?= $demo ? 'id' : 'name' ?>="<?= $name ?>" required autocomplete="off"
    pattern="(?!sk-)(?:<?= $alias ? 'pagevm-' : '' ?>)[a-z0-9](?:[a-z0-9\-]{0,<?= $alias ? 35 : 61 ?>}[a-z0-9])?"
    title="Małe litery łacińskie, cyfry i łączniki wewnątrz nazwy<?= $alias ? ', wymagany początek pagevm-' : '' ?>"
    placeholder="<?= $example ?>" <?= $demo ? 'value="' . $example . '"' : '' ?>></label>
<?php }
function outputRow(string $title, string $value): void { ?>
<div class="line"><small><?= $title ?></small><div><code><?= escape($value) ?></code>
<button type="button" class="copy" aria-label="Kopiuj · <?= $title ?>">Kopiuj</button></div></div>
<?php } ?>
<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PageVM · Panel modeli</title>
<link rel="icon" href="/icon.svg"><link rel="stylesheet" href="/portal.css">
<script src="/portal.js" defer></script>
</head>
<body>
<header><div class="wrap bar">
<a class="brand" href="/"><img src="/icon.svg" width="36" height="36" alt="">pagevm <span>konto</span></a>
<nav><a href="https://app.pagevm.com/">Studio ↗</a><a href="https://lab.pagevm.com/">Lab ↗</a><a href="https://blog.pagevm.com/">Blog ↗</a></nav>
<?php if ($account): ?>
<form method="post"><?php fields('logout', $csrf) ?><button>Wyloguj</button></form>
<?php elseif ($enabled): ?>
<?php if ($notice !== 'expired'): ?>
<form method="post"><?php fields('login', $csrf) ?><button class="primary">Zaloguj przez PersonAuth</button></form>
<?php endif ?>
<?php else: ?><span class="tag">Tryb lokalny</span><?php endif ?>
</div></header>
<main class="wrap">
<?php if (!$account): ?>
<?php if ($enabled && $notice === 'expired'): ?>
<aside role="alert">
<strong>Minęło 5 minut na powrót do PageVM</strong>
<p>Rozpocznij nową próbę. Jeśli sesja PersonAuth jest aktywna, kolejny kod może nie być potrzebny.</p>
<form method="post" action="/"><?php fields('login', $csrf) ?><button class="primary">Ponów logowanie</button></form>
</aside>
<?php elseif ($enabled && $notice === 'declined'): ?>
<aside role="status">Odmówiono zgody na logowanie. Możesz dalej korzystać z trybu lokalnego.</aside>
<?php endif ?>
<div class="hero">
<div><small>Panel modeli</small>
<h1>Przygotuj adres<br>swojego modelu<span>.</span></h1>
<p>Wpisz nazwy projektu, urządzenia i modelu. Skopiuj zakres do Studio i sprawdź, jak wywołasz model po udostępnieniu.</p>
<a class="button primary" href="https://app.pagevm.com/">Otwórz Studio ↗</a>
<a class="guide" href="https://app.pagevm.com/guide.html">Jak udostępnić model?</a>
</div>
<figure>
<svg viewBox="0 0 456 212" role="img" aria-label="Droga zapytania od OQLLM przez TellMesh do modelu na twoim urządzeniu">
<defs>
<pattern id="dots" width="15" height="15" patternUnits="userSpaceOnUse"><circle cx="7" cy="7" r=".9" fill="#435252"/></pattern>
<path id="route" d="M75 91H381"/>
</defs>
<rect width="456" height="212" fill="url(#dots)"/>
<use href="#route" stroke="#486361"/>
<use class="flow" href="#route" stroke="#7ee4d4" stroke-width="2" stroke-dasharray="6 14"/>
<g fill="#172427" stroke="#54706d">
<rect x="34" y="52" width="78" height="78" rx="22"/>
<rect x="189" y="52" width="78" height="78" rx="22"/>
<rect x="338" y="48" width="86" height="86" rx="24" fill="#b9f667" stroke="#b9f667"/>
</g>
<g fill="none" stroke="#78e0d1" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">
<path d="M64 80L53 91L64 102M82 80L93 91L82 102M77 74L69 108"/>
<path d="M228 70L246 78V90Q246 104 228 113Q210 104 210 90V78Z M220 91L226 97L237 85"/>
<path d="M357 82L381 70L405 82L381 94Z M357 92L381 104L405 92 M357 102L381 114L405 102" stroke="#182223"/>
</g>
<g text-anchor="middle" fill="#f3f8f6" font-size="16" font-weight="600">
<text x="73" y="162">OQLLM</text><text x="228" y="162">TellMesh</text><text x="381" y="162">Twój model</text>
</g></svg>
<figcaption>Przykładowa trasa zapytania · bez połączenia</figcaption>
</figure>
</div>
<div class="grid" id="preview">
<section><h2><i>01</i>Konfiguracja</h2>
<p>Zmień przykładowe wartości. Dane pozostaną w tej karcie.</p>
<noscript>Podgląd adresów wymaga JavaScript.</noscript>
<div class="pairs">
<?php entry('org','Organizacja','team',true); entry('project','Projekt','demo',true);
entry('workspace','Przestrzeń robocza','desk',true); entry('handle','Użytkownik','ola',true);
entry('device','Urządzenie','laptop-01',true); entry('alias','Nazwa w API','pagevm-asystent',true); ?>
</div><p id="error" role="alert" hidden>Użyj małych liter a–z, cyfr i łączników między nimi. Nazwa w API zaczyna się od pagevm-. Nie wpisuj kluczy.</p>
</section>
<section><h2><i>02</i>Podgląd adresów</h2>
<div id="results" hidden>
<?php outputRow('Zakres do Studio i Lab',''); outputRow('Usługa',''); outputRow('Operacja TellMesh',''); outputRow('Model w OQLLM',''); ?>
</div>
<p class="hint">Sam adres nie daje dostępu. Udostępnianie wymaga aktywnej zgody w TellMesh i uruchomionego Desktop.</p>
</section>
</div>
<?php if (!$enabled): ?>
<aside><strong>Konto PersonAuth</strong><p>Logowanie i zapis na koncie będą dostępne po rejestracji aplikacji przez operatora PersonAuth. Studio i Lab działają lokalnie bez logowania.</p></aside>
<?php endif ?>
<?php else: ?>
<div class="intro"><small>PersonAuth · <?= escape($account->handle) ?></small><h1>Moje modele<span>.</span></h1>
<p>Zapisywane są wyłącznie nazwy, adresy i opcjonalne skróty. Wagi pozostają na Twoim urządzeniu.</p></div>
<div class="grid"><section><h2><i>01</i>Przestrzeń robocza</h2>
<?php if ($spaces): ?>
<form method="post"><?php fields('select', $csrf, $scope) ?>
<label>Organizacja / projekt / przestrzeń<select name="target">
<?php foreach ($spaces as $candidate): ?>
<option value="<?= escape($candidate) ?>" <?= $candidate === $scope ? 'selected' : '' ?>><?= escape(implode(' / ', array_slice(explode('/', $candidate), 3, 3))) ?></option>
<?php endforeach ?></select></label>
<button>Zastosuj</button></form>
<?php outputRow('Zakres do Studio i Lab',$scope); endif ?>
<details <?= !$spaces ? 'open' : '' ?>><summary>Dodaj przestrzeń</summary>
<form method="post"><?php fields('create', $csrf, $scope) ?>
<label>Organizacja<select name="org"><?php foreach ($account->orgs as $org): ?>
<option><?= escape($org) ?></option><?php endforeach ?></select></label>
<div class="pairs"><?php entry('project','Projekt','demo'); entry('workspace','Przestrzeń robocza','desk'); ?></div>
<button class="primary">Utwórz i wybierz</button></form></details>
</section>
<section><h2><i>02</i>Dodaj model</h2>
<?php if ($scope): ?>
<form method="post"><?php fields('add',$csrf,$scope) ?>
<div class="pairs"><?php entry('alias','Nazwa w API','pagevm-asystent'); entry('device','Urządzenie','laptop-01'); ?></div>
<label>SHA-256 modelu (opcjonalnie)<input name="digest" pattern="[0-9a-f]{64}" placeholder="64 znaki szesnastkowe"></label>
<button class="primary">Zapisz w katalogu</button></form>
<?php else: ?><p>Najpierw utwórz przestrzeń roboczą.</p><?php endif ?>
<p>Wpis w katalogu nie uruchamia modelu ani nie przyznaje dostępu.</p></section></div>
<?php if ($scope): ?>
<h2 class="listing">Modele w tej przestrzeni · <?= count($models) ?></h2>
<?php foreach ($models as $model): $alias = $model['alias']; $device = $model['device']; ?>
<section class="model"><h2><?= escape($alias) ?> · <?= escape($device) ?></h2>
<?php outputRow('Usługa','service://' . substr($scope,8) . '/' . $alias);
outputRow('Operacja TellMesh',"proc://device/$device/llm/chat/v1");
outputRow('Model w OQLLM',"tellmesh/$device/$alias:latest");
if ($model['digest']) outputRow('SHA-256',$model['digest']); ?>
<details><summary>Usuń wpis</summary>
<form method="post"><?php fields('remove',$csrf,$scope);
foreach ($model as $name => $value): ?><input type="hidden" name="<?= $name ?>" value="<?= escape($value) ?>"><?php endforeach ?>
<p>Usuniesz tylko wpis z katalogu. Zgody pozostaną aktywne do ich odwołania w TellMesh.</p>
<button>Potwierdź usunięcie wpisu</button></form></details>
</section>
<?php endforeach; endif; endif ?>
</main>
<footer class="wrap"><a href="https://tellmesh.com/login/permissions.html">Zarządzaj zgodami w TellMesh ↗</a>
<a href="https://download.pagevm.com/">Pobierz narzędzia ↗</a></footer>
</body></html>
