# PageVM account panel

The public preview computes example identifiers in the current tab. Copy the scope into Studio or Lab. Copying an address does not pair a device, authorize a request or confirm a live route. The permissions link opens the TellMesh owner console. The panel never sends credentials to TellMesh or OQLLM.

## Release boundary

Use PHP 8.3+ with cURL, PDO SQLite and file sessions. Serve only index.php, callback.php, portal.php, identity.php, catalog.php, view.php, portal.js, portal.css and the icon.svg from app/web. Keep tests, this guide and private files out of the web root. Enforce HTTPS. Exclude callback query strings and request bodies from application telemetry and restrict hosting access logs.

Create pagevm-user-private beside the release directory, owned by the PHP worker with mode 0700. Protect the whole hosting subscription as one trust boundary. PHP creates sessions and catalog.sqlite there under umask 0077. Preserve this directory across releases and restrict and expire backups as account data. Never copy production data into tests.

## Operator handoff

Login is off by default. The PersonAuth operator must first register the public client pagevm-com with consent, PKCE S256, scope openid and only https://user.pagevm.com/callback.php as redirect. No client secret or first-party exemption is needed. After confirming the exact registration and PHP outbound TLS access, an authorized PageVM operator may create the empty file personauth.enabled in the private directory. Test login and logout with an authorized account. Remove the marker to block protected operations. Revoke active sessions at PersonAuth when deactivating the integration.

The server checks issuer, subject, audience, client, scope and expiration through PersonAuth userinfo on every authenticated request. The access token stays in the server session. Logout drops the session and requests revocation. A failed revocation is reported separately. The catalog owner key is lowercase SHA-256 of issuer, a NUL byte and the verified subject. No email, prompts, model files or grant secrets are stored in the catalog.

Each account has a personal organization. An operator can atomically install memberships.json in the private directory with mode 0600. It maps full owner keys to arrays of authorized organization labels. Only grant labels approved by the organization owner. Removing a label hides its spaces on the next request. Membership permits private catalog organization only. Records remain owner-specific. TellMesh handles grants and revocation independently. The stored SHA-256 is supplied by the user. Desktop verifies the actual model before sharing.

## Local verification

In an isolated directory under the primary repository's ignored .subactor/recovery, stage the nine files above and create two empty fixture directories. Set TMPDIR to recovery, PORTAL_FIXTURE to one fixture, PERSONAUTH_SRC to the local personauth/php/src and SCOPE_STANDARD to wellmanifest/scope/standard. Run from the ticket with PHP, Chrome and the Python dependencies in tests/requirements.txt.

    php tests/portal.php "$second_fixture"
    python3 tests/portal_browser.py "$staged_directory"

The loopback router tests PKCE with a disposable reference provider and synthetic identity. It must never be shipped. The optional --live check expects login disabled and only tests preview and denial. Before switching releases, verify both the new files and previous root. Roll back by restoring only the previous document root.

## Verify registration before enabling login

Run the following command from the repository with PHP CLI and cURL. Keep the probe outside the web root.

    php tests/portal_readiness.php

It checks the public discovery document, sends an anonymous PKCE authorization request with prompt=none and reads the portal home page. It never follows the redirect, sends email, uses an account or changes activation. The expected provider response is login_required with matching issuer, callback and state. An invalid_client result requires the PersonAuth operator. A recognized request confirms only that the provider accepts the request. The operator must independently verify the exact redirect allowlist, consent policy and public client settings. Exit zero means an interactive test can start. It does not certify working sign-in.

The PersonAuth email code and the portal request have separate deadlines. PageVM keeps each attempt for five minutes. A delayed match consumes the pending state without exchanging the code. Retry starts a fresh PKCE flow and may reuse an active PersonAuth session. Declining consent returns to the local preview. The latest tab owns the pending login, so returning from an older tab cannot clear its state.
