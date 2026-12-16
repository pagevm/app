<?php
// Test-only adapter, run with php -S on loopback. Outside the release allowlist.
declare(strict_types=1);
if (PHP_SAPI !== 'cli-server' || $_SERVER['REMOTE_ADDR'] !== '127.0.0.1') {
    exit;
}
require __DIR__ . '/../app/portal/portal.php';
require getenv('PERSONAUTH_SRC') . '/autoload.php';
$dir = getenv('PORTAL_FIXTURE');
$store = new Personauth\Store($dir . '/provider.db');
$provider = new Personauth\Provider($store, ISSUER, [
    CLIENT => ['scopes' => ['openid'], 'redirect_uris' => [CALLBACK], 'first_party' => false],
], new Personauth\DeviceGrant($store, ISSUER . '/device'));
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if ($path === '/authorize-test') {
    $request = $provider->authorize($_GET);
    $user = $store->userForEmail('test@example.invalid', time());
    $redirect = $provider->approve($request, (int)$user['id']);
    redirect('/callback.php?' . parse_url($redirect, PHP_URL_QUERY));
}
if (!in_array($path, ['/', '/callback.php'], true)) {
    return false;
}
// Keep the full redirect chain inside the test server, including the authorization page.
header_register_callback(function () {
    foreach (headers_list() as $header) {
        $prefix = 'Location: ' . ISSUER . '/oauth/authorize?';
        if (str_starts_with($header, $prefix)) {
            header('Location: /authorize-test?' . substr($header, strlen($prefix)), true, 303);
        }
    }
});
portal($dir, function ($action, $fields) use ($provider) {
    if ($action === 'revoke') {
        $provider->revoke($fields['token']);
        return [];
    }
    return $action === 'token' ? $provider->token($fields) : $provider->userinfo($fields['token']);
}, $path === '/callback.php');
