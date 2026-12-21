<?php
declare(strict_types=1);

const ISSUER = 'https://personauth.com';
const CLIENT = 'pagevm-com';
const CALLBACK = 'https://user.pagevm.com/callback.php';

function provider(string $action, array $fields): array
{
    $ch = curl_init(ISSUER . '/oauth/' . $action);
    $options = [CURLOPT_RETURNTRANSFER => true, CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_CONNECTTIMEOUT => 3, CURLOPT_TIMEOUT => 8, CURLOPT_PROTOCOLS => CURLPROTO_HTTPS];
    if ($action === 'userinfo') {
        $options[CURLOPT_HTTPHEADER] = ['Authorization: Bearer ' . $fields['token']];
    } else {
        $options[CURLOPT_POSTFIELDS] = http_build_query($fields);
    }
    curl_setopt_array($ch, $options);
    $body = curl_exec($ch);
    if (!is_string($body) || !in_array(curl_getinfo($ch, CURLINFO_RESPONSE_CODE), [200, 204], true)) {
        throw new RuntimeException();
    }
    return $action === 'revoke' ? [] : json_decode($body, true, 16, JSON_THROW_ON_ERROR);
}

final class LoginExpired extends RuntimeException {}
final class LoginDeclined extends RuntimeException {}

function beginLogin(): string
{
    $verifier = bin2hex(random_bytes(32));
    $state = bin2hex(random_bytes(32));
    $_SESSION['pending'] = [$state, $verifier, time() + 300];
    $challenge = rtrim(strtr(base64_encode(hash('sha256', $verifier, true)), '+/', '-_'), '=');
    return ISSUER . '/oauth/authorize?' . http_build_query([
        'response_type' => 'code', 'client_id' => CLIENT, 'redirect_uri' => CALLBACK,
        'scope' => 'openid', 'state' => $state,
        'code_challenge' => $challenge, 'code_challenge_method' => 'S256',
    ]);
}

function principal(callable $request, string $token, string $subject): string
{
    $info = $request('userinfo', ['token' => $token]);
    if (($info['iss'] ?? '') !== ISSUER || ($info['aud'] ?? '') !== CLIENT
        || ($info['client_id'] ?? '') !== CLIENT || ($info['scope'] ?? '') !== 'openid'
        || !is_int($info['exp'] ?? null) || $info['exp'] <= time()
        || !preg_match('/^pa_[a-f0-9]{24}$/D', $subject) || ($info['sub'] ?? '') !== $subject) {
        throw new RuntimeException();
    }
    return hash('sha256', ISSUER . "\0" . $subject);
}

function finishLogin(callable $request, array $query): void
{
    $pending = $_SESSION['pending'] ?? null;
    // A callback from an older tab must not invalidate the current login.
    if (!$pending || ($query['iss'] ?? '') !== ISSUER || !is_string($query['state'] ?? null)
        || !hash_equals($pending[0], $query['state'])) {
        throw new RuntimeException();
    }
    unset($_SESSION['pending']);
    if (($query['error'] ?? '') === 'access_denied' && !isset($query['code'])) {
        throw new LoginDeclined();
    }
    if (isset($query['error']) || !is_string($query['code'] ?? null)
        || !preg_match('/^pa_code_[a-f0-9]{48}$/D', $query['code'])) {
        throw new RuntimeException();
    }
    if ($pending[2] <= time()) {
        throw new LoginExpired();
    }
    $result = $request('token', [
        'client_id' => CLIENT, 'redirect_uri' => CALLBACK, 'grant_type' => 'authorization_code',
        'code' => $query['code'], 'code_verifier' => $pending[1],
    ]);
    if (($result['token_type'] ?? '') !== 'Bearer' || ($result['scope'] ?? '') !== 'openid'
        || !preg_match('/^pa_at_[a-f0-9]{64}$/D', $result['access_token'] ?? '')) {
        throw new RuntimeException();
    }
    principal($request, $result['access_token'], $result['sub'] ?? '');
    if (!session_regenerate_id(true)) {
        throw new RuntimeException();
    }
    $_SESSION = ['token' => $result['access_token'], 'subject' => $result['sub']];
}

function signOut(callable $request): bool
{
    $token = $_SESSION['token'] ?? null;
    $_SESSION = [];
    session_destroy();
    setcookie(session_name(), '', ['expires' => 1, 'secure' => true, 'httponly' => true,
        'samesite' => 'Lax', 'path' => '/']);
    if ($token) {
        try {
            $request('revoke', ['client_id' => CLIENT, 'token' => $token]);
        } catch (Throwable) {
            return false;
        }
    }
    return true;
}
