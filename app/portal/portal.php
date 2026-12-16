<?php
declare(strict_types=1);
require_once __DIR__ . '/identity.php';
require_once __DIR__ . '/catalog.php';

function redirect(string $url = '/'): never
{
    header('Location: ' . $url, true, 303);
    exit;
}

function stopRequest(int $status, string $message): never
{
    http_response_code($status);
    echo '<!doctype html><html lang="pl"><meta charset="utf-8"><title>Onitok</title><p>'
        . $message . '</p><a href="/">Wróć do panelu</a></html>';
    exit;
}

function escape(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function portal(string $folder, callable $request, bool $callback): void
{
    ini_set('display_errors', '0');
    umask(0077);
    header('Cache-Control: no-store');
    header('X-Content-Type-Options: nosniff');
    header('Referrer-Policy: no-referrer');
    header("Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self' https://personauth.com");
    header('Strict-Transport-Security: max-age=31536000');
    $method = $_SERVER['REQUEST_METHOD'];
    if (!in_array($method, ['GET', 'HEAD', 'POST'], true) || ($callback && $method !== 'GET')) {
        stopRequest(405, 'Niedozwolona metoda.');
    }
    try {
        $enabled = is_file($folder . '/personauth.enabled');
        if (!$enabled && !isset($_COOKIE['__Host-onitok'])) {
            if ($callback || $method === 'POST') {
                stopRequest(403, 'Logowanie nie jest jeszcze dostępne.');
            }
            $account = null;
            define('ONITOK_VIEW', true);
            require __DIR__ . '/view.php';
            return;
        }
        $sessions = $folder . '/sessions';
        if (!is_dir($sessions) && !mkdir($sessions, 0700) && !is_dir($sessions)) {
            throw new RuntimeException();
        }
        session_save_path($sessions);
        session_name('__Host-onitok');
        if (!session_start(['use_strict_mode' => 1, 'use_only_cookies' => 1, 'cookie_path' => '/',
            'cookie_domain' => '', 'cookie_secure' => 1, 'cookie_httponly' => 1, 'cookie_samesite' => 'Lax'])) {
            throw new RuntimeException();
        }
        $csrf = $_SESSION['csrf'] ??= bin2hex(random_bytes(32));
        $action = $method === 'POST' ? ($_POST['action'] ?? '') : null;
        if ($action !== null && (!is_string($action) || !is_string($_POST['csrf'] ?? null)
            || !hash_equals($csrf, $_POST['csrf']))) {
            stopRequest(403, 'Odśwież panel i spróbuj ponownie.');
        }
        if ($action === 'logout') {
            if (!signOut($request)) {
                stopRequest(502, 'Sesja lokalna zakończona. PersonAuth nie potwierdził unieważnienia tokenu.');
            }
            redirect();
        }
        if (!$enabled && ($callback || $action !== null || isset($_SESSION['token']))) {
            signOut($request);
            stopRequest(403, 'Logowanie nie jest jeszcze dostępne.');
        }
        if ($callback) {
            try {
                finishLogin($request, $_GET);
            } catch (LoginExpired) {
                $_SESSION['login_notice'] = 'expired';
            } catch (LoginDeclined) {
                $_SESSION['login_notice'] = 'declined';
            } catch (Throwable) {
                stopRequest(403, 'Nie udało się potwierdzić logowania. Rozpocznij je od nowa.');
            }
            redirect();
        }
        $account = null;
        $notice = $_SESSION['login_notice'] ?? null;
        unset($_SESSION['login_notice']);
        if (!isset($_SESSION['token'])) {
            if ($action === 'login') {
                redirect(beginLogin());
            }
            if ($action !== null) {
                stopRequest(403, 'Zaloguj się do panelu.');
            }
        } else {
            try {
                $owner = principal($request, $_SESSION['token'], $_SESSION['subject']);
            } catch (Throwable) {
                signOut($request);
                stopRequest(401, 'Nie można potwierdzić sesji. Zaloguj się ponownie.');
            }
            $account = new Catalog($folder, $owner);
            $spaces = $account->spaces();
            $scope = $_SESSION['scope'] ?? '';
            if (!in_array($scope, $spaces, true)) {
                $scope = $_SESSION['scope'] = $spaces[0] ?? '';
            }
            if ($action !== null) {
                if (($_POST['scope'] ?? null) !== $scope) {
                    stopRequest(409, 'Aktywna przestrzeń zmieniła się. Sprawdź bieżący zakres.');
                }
                if ($action === 'create') {
                    $_SESSION['scope'] = $account->create($_POST['org'] ?? '', $_POST['project'] ?? '', $_POST['workspace'] ?? '');
                } elseif ($action === 'select' && in_array($_POST['target'] ?? '', $spaces, true)) {
                    $_SESSION['scope'] = $_POST['target'];
                } else {
                    $account->change($scope, $action, $_POST);
                }
                redirect();
            }
            $models = $scope === '' ? [] : $account->models($scope);
        }
        define('ONITOK_VIEW', true);
        require __DIR__ . '/view.php';
    } catch (InvalidArgumentException | TypeError) {
        stopRequest(422, 'Sprawdź zakres, nazwy i skrót. Para modelu i urządzenia musi być unikalna w przestrzeni.');
    } catch (Throwable) {
        stopRequest(503, 'Panel jest chwilowo niedostępny.');
    }
}
