<?php
declare(strict_types=1);
require __DIR__ . '/../app/portal/portal.php';
function check(bool $ok): void {
    if (!$ok) throw new Exception('Unexpected result');
}
function denied(callable $fn): void {
    try { $fn(); } catch (RuntimeException | InvalidArgumentException) { return; }
    throw new Exception('Expected denial');
}
$dir = $argv[1];
$subject = 'pa_' . str_repeat('a', 24);
$info = ['iss'=>ISSUER, 'sub'=>$subject, 'scope'=>'openid', 'exp'=>time()+60, 'client_id'=>CLIENT, 'aud'=>CLIENT];
$owner = principal(fn() => $info, 'fixture', $subject);
foreach (['iss'=>'other', 'sub'=>'other', 'scope'=>'profile', 'exp'=>time(), 'client_id'=>'other', 'aud'=>'other'] as $k=>$v) {
    denied(fn() => principal(fn() => [$k=>$v] + $info, 'fixture', $subject));
}
foreach (['state'=>'bad', 'iss'=>'other', 'error'=>'denied', 'code'=>'bad', 'expired'=>true] as $k=>$v) {
    beginLogin();
    if ($k === 'expired') $_SESSION['pending'][2] = time()-1;
    $q = [$k=>$v] + ['state'=>$_SESSION['pending'][0], 'iss'=>ISSUER, 'code'=>'pa_code_' . str_repeat('a',48)];
    $unexpected = fn() => throw new Exception('Unexpected code exchange');
    denied(fn() => finishLogin($unexpected, $q));
    check(isset($_SESSION['pending']) === in_array($k, ['state', 'iss'], true));
    denied(fn() => finishLogin($unexpected, $q));
}
beginLogin();
$old = $_SESSION['pending'];
beginLogin();
$new = $_SESSION['pending'];
check($old[0] !== $new[0] && $old[1] !== $new[1]);
$callback = ['iss'=>ISSUER, 'code'=>'pa_code_' . str_repeat('a',48)];
foreach ([$old[0], [], ''] as $stale) {
    denied(fn() => finishLogin($unexpected, ['state'=>$stale] + $callback));
    check($_SESSION['pending'] === $new);
}
try {
    finishLogin($unexpected, ['state'=>$new[0], 'iss'=>ISSUER, 'error'=>'access_denied']);
    throw new Exception('Missing consent denial');
} catch (LoginDeclined) {
    check(!isset($_SESSION['pending']));
}
echo "OK stale callback isolation and consent denial\n";
$members = $dir . '/memberships.json';
file_put_contents($members, json_encode([$owner=>['team']]));
$a = new Catalog($dir, $owner);
$b = new Catalog($dir, hash('sha256','other'));
$home = $a->create($a->orgs[0], 'demo', 'desk');
$team = $a->create('team', 'demo', 'desk');
$other = $b->create($b->orgs[0], 'demo', 'desk');
$model = ['alias'=>'onitok-asystent', 'device'=>'laptop-01', 'digest'=>str_repeat('f',64)];
$a->change($team, 'add', $model);
check(count($a->models($team))===1 && !$a->models($home) && !$b->models($other));
denied(fn() => $b->create('team','demo','desk'));
denied(fn() => $b->models($team));
denied(fn() => $b->change($team, 'remove', $model));
denied(fn() => $a->change($team, 'add', $model));
denied(fn() => $a->change($team, 'remove', ['digest'=>''] + $model));
denied(fn() => $a->change($team, 'publish', $model));
foreach (['','a-','-b','A','a/b','sk-key','pa_at_x','<img>',str_repeat('x',64)] as $bad) {
    denied(fn() => $a->create('team',$bad,'desk'));
    denied(fn() => $a->change($team,'add',['device'=>$bad] + $model));
}
unlink($members);
$revoked = new Catalog($dir, $owner);
check($revoked->spaces()===[$home]);
denied(fn() => $revoked->models($team));
denied(fn() => $revoked->change($team, 'remove', $model));
echo "OK identity binding, replay, scope, isolation, removal, membership withdrawal\n";

require __DIR__ . '/portal_readiness.php';
$reply = CALLBACK . '?' . http_build_query(['iss'=>ISSUER, 'state'=>'known', 'error'=>'login_required']);
check(registration([302, '', $reply], 'known') === 'recognized');
check(registration([401, '{"error":"invalid_client"}', ''], 'known') === 'invalid_client');
foreach ([$reply . '&code=unexpected', $reply . '#fragment', $reply . '&state=known',
    str_replace('known','other',$reply), str_replace('user.onitok.com','example.invalid',$reply),
    str_replace('personauth.com','example.invalid',$reply)] as $target) {
    check(registration([302, '', $target], 'known') === 'unconfirmed');
}
$uncertain = readiness(function ($url) {
    check(!str_contains($url,'/oauth/authorize'));
    return [503, '', ''];
});
check(!$uncertain['ready_for_interactive_test']);
echo "OK readiness rejects malformed redirects and missing discovery\n";
$recognized = readiness(function ($url) {
    if (str_ends_with($url, '/.well-known/openid-configuration')) {
        return [200, json_encode([
            'issuer'=>ISSUER, 'authorization_endpoint'=>ISSUER . '/oauth/authorize',
            'token_endpoint'=>ISSUER . '/oauth/token', 'userinfo_endpoint'=>ISSUER . '/oauth/userinfo',
            'revocation_endpoint'=>ISSUER . '/oauth/revoke', 'code_challenge_methods_supported'=>['S256'],
            'token_endpoint_auth_methods_supported'=>['none'], 'scopes_supported'=>['openid'],
            'response_types_supported'=>['code'],
        ]), ''];
    }
    if (str_starts_with($url, ISSUER . '/oauth/authorize?')) {
        parse_str(parse_url($url, PHP_URL_QUERY), $args);
        check($args['prompt'] === 'none' && $args['redirect_uri'] === CALLBACK && $args['scope'] === 'openid');
        check($args['code_challenge_method'] === 'S256' && $args['client_id'] === CLIENT);
        return [302, '', CALLBACK . '?' . http_build_query([
            'state'=>$args['state'], 'iss'=>ISSUER, 'error'=>'login_required',
        ])];
    }
    check($url === 'https://user.onitok.com/');
    return [200, '<input name="action" value="login"><input name="csrf">', ''];
});
check($recognized['ready_for_interactive_test'] && !isset($_SESSION['pending']));
echo "OK recognized client and visible login form\n";
