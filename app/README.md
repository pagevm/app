# Onitok Studio

The [user guide](https://app.onitok.com/guide.html) covers GGUF profiles, local Ollama variants and optional publishing. Profiles change generation settings and instructions. They do not train weights.

## Build and test

Run from the root with Python 3.10+ and a new output directory. The builder checks the SHA-512 of the pinned wllama npm package before unpacking it. Use `--archive PATH` for offline builds.

```sh
python3 app/build.py dist
python3 -m unittest discover -s tests -p 'test_*.py'
python3 -m pip install -r tests/requirements.txt
python3 tests/browser.py dist /path/to/smollm2-135m-instruct-q4_k_m.gguf
(cd dist && sha256sum -c SHA256SUMS.txt)
python3 dist/onitok.pyz
```

The smoke test needs Chrome and a local compatible model. It maps the production origin to the build in a disposable browser context, grants loopback permission there and starts a temporary adapter on port 17433. Close any active Studio adapter first. Replace `dist` with `public` in the browser test to verify the released site.

## Trust boundary

The static site has no user credentials or hosted weights. Desktop uses Tk and the local Ollama API. Starting the adapter exposes just one alias to the authorized local client for up to one hour. The tab receives a temporary pairing credential only. Keep the TellMesh agent key out of the web page. The agent, device owner and OQLLM grant checks govern remote calls. Model owners should treat incoming prompts as untrusted. Do not expose the loopback port on a network.

## Scoped sharing

See the [administrator guide](https://app.onitok.com/guide.html#sharing) for the complete policy format. The desktop launcher is trusted. It provisions the absolute policy path, registered PersonAuth audience, scope, short-lived credentials and a separate high-entropy agent key per binding. No request, downloaded profile or user handle can install this policy. Local inference needs no account. Local Ollama tags remain visible to the operating system user. The scope selector is not an OS access control.

The Studio profile binds scope, service and GGUF hash. Managed sharing requires strict equality across all binding layers, including the service. Ancestor services are deliberately excluded. The immutable owner policy maps one PersonAuth subject and one TellMesh pregrant request ID to this exact scope, device, model digest, local source and key fingerprint. If TellMesh omits scope_uri on a standing device consent, the policy supplies this mapping. The adapter checks the principal derived from the verified issuer and subject, organization as tenant, read effect, device LLM group, independent approver and expiry. It never issues or claims grants. A narrower per-call receipt remains the responsibility of TellMesh and the gateway. The adapter authenticates its local agent, not the upstream caller.

Publish, list models, pair and chat are separate actions. Closing is unconditional. Chat rechecks before release so revoked access cannot return a pending result. Only the trusted local launcher should write the policy or provide its path. No access tokens, raw decisions, pairing codes or prompts belong in bindings. Real login needs a registered PersonAuth client and a provisioned launcher. The test providers do not configure a live account.

Reference parsers are unmodified from wellmanifest/scope, pinned in app/web/licenses.txt. Refresh both together and rerun browser and bridge tests. The portable Desktop zip includes the license notice.
