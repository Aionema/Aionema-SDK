<p align="center">
  <a href="README.md">双语 · Bilingual</a> &nbsp; / &nbsp; <a href="README.zh-CN.md">简体中文</a> &nbsp; / &nbsp; <strong>English</strong>
</p>

<p align="center">
  <img src="assets/aionema.svg" width="480" alt="Aionema 恒宇">
</p>

# Aionema Plugin SDK

Build native [Aionema](https://github.com/Aionema/Aionema) plugins with Python 3.10+ and the standard library. The SDK creates a project, checks its manifest, simulates a single call and packages the runtime with your code. Development needs no running host, chat account or model key.

**[Developer guide](docs/guide.en.md)** · [Nine examples](examples/) · [Protocol](docs/protocol.md) · [SDK maintenance](docs/maintainers.md)

## Install from source

```sh
git clone https://github.com/Aionema/Aionema-SDK.git
cd Aionema-SDK
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-index --no-build-isolation .
aionema-plugin --version
```

On Windows PowerShell, create the environment with `py -3 -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`. The CLI reports `0.2.0-alpha.2`, recorded as `0.2.0a2` in Python metadata. You can also run `python -m aionema_plugin` directly from the repository root.

## Write a command

Create a project next to the SDK checkout. The simulator takes the text **after** the command name.

```sh
aionema-plugin new ../hello --id demo.hello
cd ../hello
aionema-plugin check
aionema-plugin run --text Mira
```

The output contains `"text":"Hello, Mira!"`. Open `plugin.py` to see how the handler uses the `greeting` setting declared in `manifest.json`.

```python
from aionema_plugin import Context, Plugin

plugin = Plugin()


@plugin.command("hello")
def hello(ctx: Context) -> str:
    name = ctx.text.strip()[:64] or "world"
    return f"{ctx.config.text('greeting')}, {name}!"
```

## Package and try a different greeting

```sh
aionema-plugin pack -o hello.aionema-plugin
aionema-plugin inspect hello.aionema-plugin
aionema-plugin run hello.aionema-plugin --text Mira --config '{"greeting":"Welcome"}'
```

The packaged command returns `Welcome, Mira!`. The override applies to this run. `check`, `inspect`, `pack` and `unpack` read files without executing plugin code. Use `run` with trusted code and dependencies.

In a [compatible Aionema host](https://github.com/Aionema/Aionema/blob/main/docs/guides/plugins.en.md), import the file under **Plugins**, install `demo.hello`, review `reply` and enable the plugin. Try `/demo.hello:hello Mira`. The host needs Python and support for the embedded runtime protocol v1. The developer SDK stays on your machine.

## Prepare a catalog entry

Use `aionema-plugin catalog` to create a local release record from the package you just tested. This exercise uses placeholder source details.

```sh
aionema-plugin catalog hello.aionema-plugin \
  --out ../hello-preview/plugins \
  --publisher "Example Team" \
  --repository https://github.com/example/hello \
  --revision 0123456789abcdef0123456789abcdef01234567 \
  --notes-zh "新增可配置的问候语。" \
  --notes-en "Add a configurable greeting." \
  --released 2026-12-15 \
  --platforms linux,macos,windows
```

The CLI writes `index.json` and a versioned package under the output directory. It runs offline and leaves submission to you. To [request a catalog review](docs/guide.en.md#catalog), use your actual source commit and open a pull request for `plugins/` in [Aionema/Aionema](https://github.com/Aionema/Aionema).

## Choose a starting point

| Task | Example |
| --- | --- |
| Store a per-chat count and expose a read-only tool | [Starlight](examples/starlight/) |
| Convert distances with typed arguments | [Units](examples/units/) |
| Edit a draft or filter recall and learning proposals | [Hooks](examples/hooks/) · [Filters](examples/filters/) |
| Observe messages and delivery status | [Observer](examples/observer/) |
| Use the assigned model or recap recent messages | [Field note](examples/fieldnote/) · [Catch up](examples/catchup/) |
| Draw a chart or load a local wheel | [Sparkline](examples/sparkline/) · [Compass](examples/compass/) |

[All 11 templates, debugging and release steps](docs/guide.en.md) · [AGPL-3.0-only](LICENSE)
