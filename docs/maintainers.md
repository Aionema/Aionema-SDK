# Maintaining Aionema SDK

The SDK is released from [Aionema/Aionema-SDK](https://github.com/Aionema/Aionema-SDK). Its Python package, command-line tools, worker module, example plugins and contract tests build without a Cargo workspace or running host. See the [native protocol](protocol.md) for wire compatibility.

## Check a change

Run from the root with Python 3.10 or later. The Compass example uses pip with locally created wheels.

```sh
python3 -B -S -m unittest discover -s tests -v
python3 -B scripts/check_examples.py
python3 -B build_sdk.py --out dist
```

The build produces a wheel, a source distribution and `SHA256SUMS`. For an editable installation, use a virtual environment and `python -m pip install --no-index --no-build-isolation -e .`. To verify the wheel, install it in a fresh virtual environment and run the following commands from an empty directory outside this checkout.

```sh
aionema-plugin --version
aionema-plugin new hello --id demo.hello
aionema-plugin check hello
aionema-plugin pack hello -o hello.aionema-plugin
aionema-plugin inspect hello.aionema-plugin
aionema-plugin unpack hello.aionema-plugin -o review
aionema-plugin run hello.aionema-plugin --text Mira
```

Check for `Hello, Mira!` and compare the reported module digest with the extracted source. Check archive paths for local data before sharing a build.

## Release and integration

1. Set `__release__` in [the runtime](../aionema_plugin/__init__.py). Use `0.x.y-alpha.n` until the formal SDK release. The wheel version is derived from this value.
2. Keep example versions independent. Increment a plugin's own version when distributing changed code under its existing ID. Describe changes to permissions and the wire contract in the guides.
3. Build from the reviewed commit. The CI workflow runs the examples, installs the wheel and retains the release files as artifacts.
4. To refresh integration fixtures, run `python3 -B scripts/export_fixtures.py exported` with a new directory. It emits `starlight.aionema-plugin`, `examples.json` and `build_wheels.py`. The built-in example contains the runtime once. Each other example is represented by its manifest and entry. Host tests reassemble those packages with the same runtime after checking the digest.

The host can update its fixtures in a separate commit. An application release does not require a matching SDK release. The [Aionema host](https://github.com/Aionema/Aionema) owns installation, provider connections, platform delivery, the MaiBot adapter and authorization decisions.
