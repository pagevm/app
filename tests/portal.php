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
    check(!isset($_SESSION['pending']));
    denied(fn() => finishLogin($unexpected, $q));
}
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
