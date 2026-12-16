"""Reproducible, allowlisted Studio and Python desktop bundle."""

import argparse
import base64
import gzip
import hashlib
import io
import tarfile
import urllib.request
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).parent
PACKAGE = "https://registry.npmjs.org/@wllama/wllama/-/wllama-4.1.0.tgz"
INTEGRITY = "xth8DsL5/pxqZXf48TiY7Y+kRz/mmpxe8DMwuxeid8Mbzj5NoymuLVk4NpAlHxg2R8eD3bcFJv/IIVqGlF8HxQ=="


def build(dest, archive):
    if archive:
        data = archive.read_bytes()
    else:
        with urllib.request.urlopen(PACKAGE, timeout=60) as res:
            data = res.read(5000000)
    if base64.b64encode(hashlib.sha512(data).digest()).decode() != INTEGRITY:
        raise ValueError("Unexpected wllama archive")
    dest.mkdir(parents=True, exist_ok=False)
    for name in (
        "index.html",
        "guide.html",
        "studio.css",
        "studio.js",
        "scope.js",
        "icon.svg",
        "gguf.js",
        "licenses.txt",
    ):
        (dest / name).write_bytes(
            (
                HERE
                / "web"
                / (
                    name.replace(".js", ".mjs")
                    if name in {"gguf.js", "scope.js"}
                    else name
                )
            ).read_bytes()
        )
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tgz:
        (dest / "engine.js").write_bytes(tgz.extractfile("package/esm/index.js").read())
        wasm = tgz.extractfile("package/esm/wasm/wllama.wasm").read()
    (dest / "runtime.js").write_bytes(
        b'export const binary = "'
        + base64.b64encode(gzip.compress(wasm, compresslevel=6, mtime=0))
        + b'";\n'
    )
    bundle = dest / "onitok.pyz"
    with ZipFile(bundle, "w") as z:
        for name in (
            "__main__.py",
            "bridge.py",
            "authority.py",
            "wm_scope.py",
            "licenses.txt",
        ):
            z.writestr(
                ZipInfo(name),
                (
                    HERE / ("web" if name == "licenses.txt" else "desktop") / name
                ).read_bytes(),
                compress_type=ZIP_DEFLATED,
            )
    (dest / "SHA256SUMS.txt").write_text(
        hashlib.sha256(bundle.read_bytes()).hexdigest() + "  onitok.pyz\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("destination", type=Path)
    cli.add_argument("--archive", type=Path)
    args = cli.parse_args()
    build(args.destination, args.archive)
