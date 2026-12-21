<?php
// CLI only. Never deploy this file. No cookie jar, redirect following or token exchange.
declare(strict_types=1);
if (PHP_SAPI !== 'cli') {
    exit;
}
require_once __DIR__ . '/../app/portal/identity.php';

function probeGet(string $url): array
{
    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true, CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_CONNECTTIMEOUT => 4, CURLOPT_TIMEOUT => 12, CURLOPT_PROTOCOLS => CURLPROTO_HTTPS,
    ]);
    $body = curl_exec($ch);
    if (!is_string($body)) {
        return [0, '', ''];
    }
    return [curl_getinfo($ch, CURLINFO_RESPONSE_CODE), $body, curl_getinfo($ch, CURLINFO_REDIRECT_URL) ?: ''];
}

function registration(array $response, string $state): string
{
    [$status, $body, $target] = $response;
    if ($status === 401 && (json_decode($body, true)['error'] ?? null) === 'invalid_client') {
        return 'invalid_client';
    }
    if ($status !== 302 || !str_starts_with($target, CALLBACK . '?') || str_contains($target, '#')) {
        return 'unconfirmed';
    }
    // A cookie-free prompt=none must require login at the original callback.
    $query = substr($target, strlen(CALLBACK) + 1);
    parse_str($query, $fields);
    if (count(explode('&', $query)) !== 3 || ($fields['iss'] ?? '') !== ISSUER
        || ($fields['error'] ?? '') !== 'login_required' || ($fields['state'] ?? '') !== $state) {
        return 'unconfirmed';
    }
    return 'recognized';
}

function readiness(callable $get): array
{
    [$http, $body] = $get(ISSUER . '/.well-known/openid-configuration');
    $meta = json_decode($body, true);
    $compatible = $http === 200 && ($meta['issuer'] ?? null) === ISSUER;
    foreach (['authorization'=>'authorize', 'token'=>'token', 'userinfo'=>'userinfo', 'revocation'=>'revoke'] as $name=>$path) {
        $compatible = $compatible && ($meta[$name . '_endpoint'] ?? null) === ISSUER . '/oauth/' . $path;
    }
    foreach (['code_challenge_methods_supported'=>'S256', 'token_endpoint_auth_methods_supported'=>'none',
        'scopes_supported'=>'openid', 'response_types_supported'=>'code'] as $name=>$value) {
        $compatible = $compatible && is_array($meta[$name] ?? null) && in_array($value, $meta[$name], true);
    }
    $client = 'unconfirmed';
    if ($compatible) {
        $url = beginLogin() . '&prompt=none';
        $state = $_SESSION['pending'][0];
        unset($_SESSION['pending']);
        $client = registration($get($url), $state);
    }
    [$pageStatus, $html] = $get('https://user.pagevm.com/');
    $form = 'unconfirmed';
    if ($pageStatus === 200) {
        if (str_contains($html, 'name="action" value="login"') && str_contains($html, 'name="csrf"')) {
            $form = 'visible';
        } elseif (str_contains($html, 'Tryb lokalny') && str_contains($html, 'po rejestracji aplikacji')) {
            $form = 'disabled';
        }
    }
    return ['discovery_compatible'=>$compatible, 'authorization_request'=>$client, 'login_form'=>$form,
        'ready_for_interactive_test'=>$compatible && $client === 'recognized' && $form === 'visible'];
}

if (realpath($argv[0]) === __FILE__) {
    $result = readiness('probeGet');
    echo json_encode($result, JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT), PHP_EOL;
    exit($result['ready_for_interactive_test'] ? 0 : 1);
}
