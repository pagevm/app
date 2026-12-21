"""Owner-installed scope binding. No web request can select the policy or issuer."""

import hashlib
import http.client
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import quote

if __package__:
    from .wm_scope import assert_secret_free, parse_scope, validate_scope_binding
else:
    from wm_scope import assert_secret_free, parse_scope, validate_scope_binding

ISSUER = "https://personauth.com"
LOCAL = "scope://pagevm.com/pagevm/local"
DENIED = "Brak zgodnej polityki, tożsamości PersonAuth lub aktywnej zgody TellMesh."


def require(ok):
    if not ok:
        raise ValueError(DENIED)


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()))


def unique(pairs):
    require(len(dict(pairs)) == len(pairs))
    return dict(pairs)


def read_json(host, path, token):
    # No redirect following, client-provided origins, cookies or HTTP proxies.
    con = http.client.HTTPSConnection(host, timeout=6)
    try:
        con.request(
            "GET",
            path,
            headers={
                "Authorization": "Bearer " + token,
                "Accept": "application/json",
                "Cache-Control": "no-store",
            },
        )
        r = con.getresponse()
        require(r.status == 200 and r.headers.get_content_type() == "application/json")
        raw = r.read(65537)
        require(len(raw) <= 65536)
        data = json.loads(raw, object_pairs_hook=unique)
        require(type(data) is dict)
        return data
    finally:
        con.close()


def address(uri):
    scope = parse_scope(uri)
    require(scope.uri == uri)
    assert_secret_free(list(scope.segments))
    return scope


def ref(item):
    fields(item, "entry field origin")
    require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:-]{0,159}", item["entry"]))
    require(
        item["field"] == "api_key"
        and re.fullmatch(r"https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?", item["origin"])
    )
    return item["entry"], item["origin"].lower().removesuffix(":443")


def validate(policy, alias, model, key):
    fields(
        policy,
        "binding derived_credential_ref source model_sha256 agent_key_sha256 actions",
    )
    assert_secret_free(policy)
    doc = policy["binding"]
    fields(doc, "schema scope identity custody runtime delivery consumer")
    validate_scope_binding(doc)
    scope = address(doc["scope"])
    require(scope.uri != LOCAL)
    identity = doc["identity"]
    fields(identity, "issuer sub")
    require(
        identity["issuer"] == ISSUER
        and re.fullmatch(r"pa_[a-f0-9]{24}", identity["sub"])
    )
    custody = doc["custody"]
    fields(custody, "scope entry field origin")
    source = ref({k: v for k, v in custody.items() if k != "scope"})
    require(source != ref(policy["derived_credential_ref"]))
    runtime = doc["runtime"]
    fields(runtime, "scope vm_id session_ref")
    device = runtime["vm_id"]
    require(
        re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", device) and not device.endswith("-")
    )
    require(
        re.fullmatch(r"session://[a-z0-9-]+/[A-Za-z0-9._-]+", runtime["session_ref"])
    )
    delivery = doc["delivery"]
    fields(delivery, "scope service_ref grant_id")
    require(delivery["service_ref"] == f"service://{scope.path}/{alias}")
    require(re.fullmatch(r"[a-zA-Z0-9._:-]{4,128}", delivery["grant_id"]))
    consumer = doc["consumer"]
    fields(consumer, "scope operation model exposure")
    require(
        consumer["model"] == alias + ":latest"
        and consumer["exposure"] == "tenant-grant"
    )
    require(consumer["operation"] == f"proc://device/{device}/llm/chat/v1")
    require(policy["source"] == (model if model else "wasm"))
    require(re.fullmatch("[0-9a-f]{64}", policy["model_sha256"]))
    require(policy["agent_key_sha256"] == hashlib.sha256(key.encode()).hexdigest())
    actions = policy["actions"]
    require(
        type(actions) is list and set(actions) <= {"publish", "pair", "models", "chat"}
    )
    require("publish" in actions)
    return scope


class Authority:
    """One trusted launcher policy per adapter. Recheck revocation on use."""

    def __init__(self, alias, model, key):
        try:
            self.path = Path(os.environ["PAGEVM_POLICY"])
            require(self.path.is_absolute())
            raw = self.read()
            self.fingerprint = hashlib.sha256(raw).digest()
            policy = json.loads(raw, object_pairs_hook=unique)
            parsed = validate(policy, alias, model, key)
            require(parsed.uri == os.environ.get("PAGEVM_SCOPE"))
            self.scope = parsed.uri
            self.tenant = parsed.org
            self.digest = policy["model_sha256"]
            doc = policy["binding"]
            self.device = doc["runtime"]["vm_id"]
            self.service = doc["delivery"]["service_ref"]
            self.grant = doc["delivery"]["grant_id"]
            self.subject = doc["identity"]["sub"]
            self.actions = frozenset(policy["actions"])
            self.until = 0
            require(self.allow("publish"))
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            RecursionError,
            AttributeError,
        ):
            raise ValueError(DENIED) from None

    def read(self):
        with self.path.open("rb") as f:
            raw = f.read(32769)
        require(len(raw) <= 32768)
        return raw

    def allow(self, action):
        try:
            require(
                action in self.actions
                and hashlib.sha256(self.read()).digest() == self.fingerprint
            )
            who = os.environ["PAGEVM_PERSONAUTH_ACCESS_TOKEN"]
            cli = os.environ["TELLMESH_CLI_TOKEN"]
            client = os.environ["PAGEVM_PERSONAUTH_CLIENT_ID"]
            require(who.startswith("pa_at_") and cli.startswith("hsc_") and client)
            user = read_json("personauth.com", "/oauth/userinfo", who)
            require(user["iss"] == ISSUER and user["sub"] == self.subject)
            require(
                user["aud"] == user["client_id"] == client
                and "openid" in user["scope"].split()
            )
            require(user.get("tenant") in (None, self.tenant))
            require(type(user["exp"]) is int and user["exp"] > time.time())
            principal = (
                "pa:"
                + hashlib.sha256((ISSUER + "\0" + self.subject).encode()).hexdigest()
            )
            data = read_json(
                "tellmesh.com",
                "/login/permissions-api.php?action=get&id="
                + quote(self.grant, safe=""),
                cli,
            )
            require(data["ok"] is True and data["role"] == "agent_client")
            d = data["item"]
            require(
                d["source"] == "tellmesh-pregrant" and d["request_id"] == self.grant
            )
            require(d["status"] == "approved" and d["tenant"] == self.tenant)
            require(
                d["requested_by"] == principal
                and d["decided_by"]
                and d["decided_by"] != principal
            )
            require(d["device_id"] == self.device and d["effect"] == "read")
            require(d["uri"] == f"proc://device/{self.device}/llm/*")
            require(d.get("scope_uri") in (None, self.scope))
            require(type(d["grant_expires_at"]) is int)
            deadline = min(user["exp"], d["grant_expires_at"])
            if self.until:
                deadline = min(deadline, self.until)
            require(time.time() < deadline)
            self.until = deadline
            return True
        except (
            KeyError,
            TypeError,
            AttributeError,
            OSError,
            ValueError,
            RecursionError,
            http.client.HTTPException,
        ):
            return False
