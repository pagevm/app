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
