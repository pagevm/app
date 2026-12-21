<?php
declare(strict_types=1);

function label(string $value): string
{
    if (!preg_match('/^(?!sk-)[a-z0-9][a-z0-9-]{0,62}(?<!-)$/D', $value)) {
        throw new InvalidArgumentException();
    }
    return $value;
}

final class Catalog
{
    private PDO $db;
    public readonly array $orgs;
    public readonly string $handle;

    public function __construct(string $folder, private readonly string $owner)
    {
        $id = substr($owner, 0, 20);
        $this->handle = 'user-' . $id;
        $orgs = ['personal-' . $id];
        $path = $folder . '/memberships.json';
        if (is_file($path)) {
            $directory = json_decode(file_get_contents($path), true, 8, JSON_THROW_ON_ERROR);
            $teams = $directory[$owner] ?? [];
            if (!is_array($teams) || !array_is_list($teams)) {
                throw new RuntimeException();
            }
            foreach ($teams as $team) {
                if (!str_starts_with($team, 'personal-')) {
                    $orgs[] = label($team);
                }
            }
        }
        $this->orgs = array_unique($orgs);
        $this->db = new PDO('sqlite:' . $folder . '/catalog.sqlite');
        $this->db->exec('PRAGMA busy_timeout=3000;
            CREATE TABLE IF NOT EXISTS spaces (
                owner TEXT, scope TEXT, PRIMARY KEY(owner,scope));
            CREATE TABLE IF NOT EXISTS models (
                owner TEXT, scope TEXT, alias TEXT, device TEXT, digest TEXT,
                PRIMARY KEY(owner,scope,alias,device));');
    }

    private function query(string $sql, array $data = []): PDOStatement
    {
        $stmt = $this->db->prepare($sql);
        $stmt->execute([$this->owner, ...$data]);
        return $stmt;
    }

    public function create(string $org, string $project, string $workspace): string
    {
        if (!in_array($org, $this->orgs, true)) {
            throw new InvalidArgumentException();
        }
        $scope = implode('/', ['scope://pagevm.com', $org, label($project), label($workspace), $this->handle]);
        $this->query('INSERT OR IGNORE INTO spaces VALUES (?,?)', [$scope]);
        return $scope;
    }

    public function spaces(): array
    {
        $rows = $this->query('SELECT scope FROM spaces WHERE owner=? ORDER BY scope')->fetchAll(PDO::FETCH_COLUMN);
        return array_values(array_filter($rows, function ($scope) {
            $parts = explode('/', $scope);
            return count($parts) === 7 && in_array($parts[3], $this->orgs, true)
                && $parts[6] === $this->handle && str_starts_with($scope, 'scope://pagevm.com/');
        }));
    }

    public function models(string $scope): array
    {
        $this->check($scope);
        return $this->query('SELECT alias,device,digest FROM models WHERE owner=? AND scope=? ORDER BY alias,device',
            [$scope])->fetchAll(PDO::FETCH_ASSOC);
    }

    private function check(string $scope): void
    {
        if (!in_array($scope, $this->spaces(), true)) {
            throw new InvalidArgumentException();
        }
    }

    public function change(string $scope, string $action, array $data): void
    {
        $this->check($scope);
        $alias = label($data['alias'] ?? '');
        $device = label($data['device'] ?? '');
        $digest = $data['digest'] ?? '';
        if (!preg_match('/^pagevm-[a-z0-9][a-z0-9-]{0,36}$/D', $alias)
            || ($digest !== '' && !preg_match('/^[0-9a-f]{64}$/D', $digest))) {
            throw new InvalidArgumentException();
        }
        if ($action === 'remove') {
            $changed = $this->query('DELETE FROM models WHERE owner=? AND scope=? AND alias=? AND device=? AND digest=?',
                [$scope, $alias, $device, $digest]);
        } elseif ($action === 'add') {
            $changed = $this->query('INSERT OR IGNORE INTO models VALUES (?,?,?,?,?)', [$scope, $alias, $device, $digest]);
        } else {
            throw new InvalidArgumentException();
        }
        if (!$changed->rowCount()) {
            throw new InvalidArgumentException();
        }
    }
}
