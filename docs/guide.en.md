# Build a native Aionema plugin

[简体中文](guide.zh-CN.md) · [SDK home](../README.en.md) · [Protocol](protocol.md) · [SDK maintenance](maintainers.md)

Create a greeting command, test it with two inputs and hand a single `.aionema-plugin` file to a host operator. The nine examples below use synthetic data, so you can also try tools, hooks and model calls without a running Aionema instance.

[First command](#start) · [Templates](#templates) · [Tests](#tests) · [Configuration](#settings) · [Tools](#tools) · [Hooks](#hooks) · [Events](#events) · [History and models](#services) · [Images](#images) · [Dependencies](#wheels) · [Release](#release) · [Catalog submission](#catalog) · [Troubleshooting](#debug)

<a id="start"></a>

## Your first command

Start in a directory where you can create two sibling projects, `Aionema-SDK` and `hello`. If you finished the [quickstart](../README.en.md), stay in `hello` with the environment active and skip to [templates](#templates).

Use Python 3.10+ with `venv` and `pip`. Installation from the checkout needs no package index. Shell examples use POSIX quoting.

```sh
git clone https://github.com/Aionema/Aionema-SDK.git
cd Aionema-SDK
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-index --no-build-isolation .
aionema-plugin --version
aionema-plugin new ../hello --id demo.hello
cd ../hello
aionema-plugin check
aionema-plugin run --text Mira
aionema-plugin run --config '{"greeting":"Welcome"}'
```

On Windows PowerShell, replace the two environment commands with `py -3 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`. The installed `aionema-plugin` command and `python -m aionema_plugin` offer the same operations. Run `aionema-plugin run --help` to list simulation options.

The two `text` results are `Hello, Mira!` and `Welcome, world!`. The second call overrides one setting and supplies no name. Each `run` starts a fresh Python process and prints one JSON result. Use trusted code and wheels. The process has the operating account's file and network access.

### How the two files fit together

`plugin.py` registers a synchronous function on a module-level object named `plugin`. A command receives the text after the command name. Return a string to propose a reply or `None` to stay silent. The host checks authorization and handles delivery.

```python
from aionema_plugin import Context, Plugin

plugin = Plugin()


@plugin.command("hello")
def hello(ctx: Context) -> str:
    name = ctx.text.strip()[:64] or "world"
    return f"{ctx.config.text('greeting')}, {name}!"
```

`manifest.json` describes the same command, its default greeting and the permission needed to return text.

```json
{
  "format": "aionema.plugin.v1",
  "id": "demo.hello",
  "name": "Hello",
  "version": "0.1.0-alpha.1",
  "author": "Local developer",
  "license": "AGPL-3.0-only",
  "description": "Greet a chat participant.",
  "tags": ["greeting"],
  "components": [
    {"kind": "command", "name": "hello", "description": "Say hello."}
  ],
  "settings": [
    {"key": "greeting", "label": "Greeting", "kind": "text", "default": "Hello"}
  ],
  "capabilities": ["reply"]
}
```

Keep the ID stable across versions. Choose your own prefix before distributing a plugin. Aionema reserves `aionema.` for built-ins. IDs match `[a-z][a-z0-9._-]{2,79}`. Component names, parameter names, setting keys and storage keys match `[a-z][a-z0-9_]{0,47}`.

Use literal arguments on top-level decorators. The checker compares the component kind, name and hook order with the manifest, and accepts up to 16 components. `check` parses Python 3.10 syntax without importing the plugin. `run` also exercises imports and validates the result against the declared capabilities.

<a id="templates"></a>

## Choose one of 11 templates

`new DIR --kind KIND` creates one working component. For example, try a read-only planner tool that doubles `21` and returns `42`.

```sh
aionema-plugin new ../double --id demo.double --kind tool
aionema-plugin run ../double --kind tool --arguments '{"value":21}'
```

| `--kind` | Registration | Input and result |
| --- | --- | --- |
| `command` (default) | `@plugin.command("hello")` | Read `ctx.text` and propose text, an image or silence. |
| `tool` | `@plugin.tool("double")` | Read `ctx.arguments` and return text to the planner. |
| `event` | `@plugin.event("watch")` | Run a manual event in the simulator or debugger. |
| `filter_history` | `@plugin.hook("filter_history", "sample")` | Omit selected assistant positions from `ctx.roles`. |
| `filter_recall` | `@plugin.hook("filter_recall", "sample")` | Omit recalled entries for this turn. |
| `filter_learning` | `@plugin.hook("filter_learning", "sample")` | Omit selected learning proposals. |
| `before_plan` | `@plugin.hook("before_plan", "sample")` | Suggest a hint for the planner. |
| `after_reply` | `@plugin.hook("after_reply", "sample")` | Keep, edit or block a draft. |
| `before_send` | `@plugin.hook("before_send", "sample")` | Check outgoing text and the optional group ID. |
| `message_observed` | `@plugin.event("watch", on="message_observed")` | Observe a received message and return `None`. |
| `delivery_recorded` | `@plugin.event("watch", on="delivery_recorded")` | Observe a delivery status and return `None`. |

Every handler gets a `Context` with `request_id`, `kind`, `name`, `text` and read-only `config`. The remaining fields depend on the component. To exercise one of several handlers of the same kind, add `--name NAME` to `run`. Without a name, the simulator runs the first matching component by order.

<a id="tests"></a>

## Test the handler

Save the following as `test_plugin.py` beside `hello/plugin.py`. `Plugin.invoke()` accepts one [protocol request](protocol.md) and returns the result in memory. Supply the entire configuration in the test. The CLI merges defaults from the manifest.

```python
import unittest

from plugin import plugin


class GreetingTests(unittest.TestCase):
    def test_greeting(self):
        for text, name in ((" Mira ", "Mira"), ("", "world")):
            with self.subTest(text=text):
                result = plugin.invoke({
                    "protocol": 1, "request_id": "test", "action": "invoke",
                    "kind": "command", "name": "hello", "text": text,
                    "config": {"greeting": "Welcome"}, "storage": {},
                })
                self.assertEqual(result["text"], f"Welcome, {name}!")
                self.assertEqual(result["storage"], {})
                self.assertEqual(result["logs"], [])
```

Run from `hello` with the virtual environment active.

```sh
python -m unittest -v
aionema-plugin check
aionema-plugin run --text " Mira " --config '{"greeting":"Welcome"}'
```

Set a breakpoint inside `hello()` and run `python -m pdb -m unittest test_plugin` to inspect a failing case. Direct tests expose Python exceptions. The CLI suppresses plugin output and tracebacks to keep the protocol clean and private inputs out of error reports.

<a id="settings"></a>

## Configure the plugin and keep per-chat data

Return to the SDK checkout for the nine examples. [Starlight](../examples/starlight/plugin.py) adds stars, reads the count and logs a manual event. Its [manifest](../examples/starlight/manifest.json) declares each setting and permission.

```sh
cd ../Aionema-SDK
aionema-plugin run examples/starlight --text Mira --config '{"step":3}'
aionema-plugin run examples/starlight --kind tool --name count --storage '{"count":"3"}'
aionema-plugin run examples/starlight --kind event --name observe --text "Test"
```

The first result contains `"storage":{"count":"3"}`. The second command reads the snapshot you passed in and returns `3`. The third returns a log entry, `Chat observation received.` To simulate another turn, pass the previous `storage` object to `--storage`. No state persists across CLI calls.

A host operator saves settings once per LifeId. The same values apply in current and future chats. Each chat has its own authorized plugin data. Read settings through the matching method. Configuration allows up to 16 keys and 128 KiB of JSON.

| Setting | Accessor | Accepted value |
| --- | --- | --- |
| `text` | `ctx.config.text("greeting")` | Up to 1,024 UTF-8 bytes |
| `integer` | `ctx.config.integer("step")` | Signed 32-bit integer |
| `boolean` | `ctx.config.boolean("show_count")` | JSON `true` or `false` |
| `number` | `ctx.config.number("keep_ratio")` | Finite number |
| `strings` | `ctx.config.strings("blocked_terms")` | Array of up to 64 strings of 256 bytes each, returned as a tuple |

Declare each capability you use in `capabilities`. The host operator reviews the grant before enabling the plugin.

| Capability | Use |
| --- | --- |
| `reply` | Return text from a command, manual tool or manual event. Input and output allow 4,096 UTF-8 bytes each. A caption also needs `reply`. |
| `storage` | Update `ctx.storage`, a snapshot of string values. Up to 32 keys, 1,024 bytes per value and 16 KiB total. The host reviews the replacement snapshot. |
| `log` | Call `ctx.log("Count updated.")` up to eight times per invocation, 512 bytes each. Keep credentials and chat content out of logs. |
| `planner_tool` | Offer tools with typed parameters to the planner. |
| Hook or subscription name | Declare each stage by its exact `kind`, for example `before_send` or `message_observed`. |
| `message.*`, `llm.*`, `send.*` | Declare the individual command capabilities listed below. Wildcards are invalid. |

<a id="tools"></a>

## Return a value to the planner

[Units](../examples/units/plugin.py) converts five kilometres to `3.11 mi`. Compare its [parameter schema](../examples/units/manifest.json) with the input below.

```sh
aionema-plugin run examples/units --kind tool --name convert_distance --arguments '{"value":5,"unit":"km"}'
```

A `tool` component with `parameters` requires `planner_tool`. Use `[]` for zero parameters. An optional `argument_example` pre-fills the debugger. Omitting `parameters` creates a manual tool that receives `ctx.text`.

- Define up to 12 parameters with `name`, `kind`, `description` and a boolean `required`. Types are `text`, `integer`, `number` and `boolean`. The argument object accepts declared keys only and fits in 4,096 bytes.
- Read `ctx.arguments` and, if granted, the source's read-only storage. Planner calls receive empty `text` and cannot write storage or logs.
- Return nonblank text up to 4,096 bytes. The planner uses the result to decide whether and how to reply. The result requires no `reply` grant.

<a id="hooks"></a>

## Filter context and edit replies

[Hooks](../examples/hooks/plugin.py) demonstrates four stages of ordinary chat. Explicit plugin commands take a separate path. Register a stage with a literal decorator such as `@plugin.hook("before_send", "guard_send", order=10)`. Match `kind`, `name` and `order` in the [manifest](../examples/hooks/manifest.json) and grant the stage by name.

```sh
aionema-plugin run examples/hooks --kind filter_history --roles '["assistant","user","assistant"]'
aionema-plugin run examples/hooks --kind before_plan --text 'Ready?'
aionema-plugin run examples/hooks --kind after_reply --text 'Assistant: Ready!'
aionema-plugin run examples/hooks --kind before_send --text '[draft] Ready!'
aionema-plugin run examples/hooks --kind before_send --text 'Ready!' --group-id 7 --config '{"muted_groups":["7"]}'
```

| Stage | Expected result |
| --- | --- |
| `filter_history` | `"omit":[0]` drops the oldest assistant turn. `ctx.roles` contains up to 64 roles. Only assistant positions can be omitted. |
| `before_plan` | `Answer the question first.` is a hint for this turn. Return `None` for no hint. |
| `after_reply` | `Ready!` replaces the draft. Return `None` to keep it. |
| `before_send` | Both calls return `"blocked":true`. The first matches a draft marker, the second a muted group. In a direct chat `ctx.group_id` is `None`. |

Use `HookResult.block()` to hold a reply at either of the last two stages. A nonempty draft must stay nonblank if edited. Hooks have no plugin storage. The host applies lower `order` values first (−100 to 100, default 0), then sorts ties by plugin ID and component name. Each handler receives the preceding handler's result.

[Filters](../examples/filters/plugin.py) receives a tuple of `Candidate` objects in `ctx.candidates`. Both commands below return `"omit":[0]`.

```sh
aionema-plugin run examples/filters --kind filter_recall --candidates '[{"kind":"jargon","basis":"observation","label":"Sandbox","detail":"Trial room"}]'
aionema-plugin run examples/filters --kind filter_learning --candidates '[{"kind":"jargon","basis":"inference","label":"Sky","detail":"Tentative term"}]'
```

Return `HookResult(omit=(0, 2))` to skip the first and third entries, or `None` to keep all. Use unique, increasing zero-based positions. `filter_recall` receives up to nine authorized entries for this turn. `filter_learning` receives up to four model proposals with `basis` set to `inference` and excludes stickers. These filters can only remove items from the current list. They cannot write logs.

<a id="events"></a>

## Observe messages and receipts

[Observer](../examples/observer/plugin.py) logs a two-byte direct message and a successful delivery. Both subscriptions return `None` and leave storage empty.

```sh
aionema-plugin run examples/observer --kind message_observed --audience direct --text "Hi"
aionema-plugin run examples/observer --kind delivery_recorded --platform local --status delivered
```

`ctx.event` exposes opaque `id` and `message_id` values, `platform`, `audience` (`group` or `direct`) and `status`. Only `message_observed` receives text, up to 16 KiB. Its status is `None`. A receipt has empty text and one required status, `uncertain`, `delivered`, `rejected` or `suppressed`. A later receipt can resolve an uncertain delivery. To change a draft, use a reply hook.

<a id="services"></a>

## Read recent messages and call a model

[Field note](../examples/fieldnote/plugin.py) formats a supplied observation. [Catch up](../examples/catchup/plugin.py) summarizes up to twelve recent messages. The simulator returns the supplied `--model-response` and uses only `--history` for conversation data. Try Catch up again with no history to see an empty reply.

```sh
aionema-plugin run examples/fieldnote --text "Two swifts" --model-response "Two swifts spotted."
aionema-plugin run examples/catchup --history '[{"role":"user","text":"Hike on Saturday."},{"role":"assistant","text":"Meet at seven?"}]' --model-response "Saturday hike. Time undecided."
```

These capabilities are available to explicit commands. Declare each method you call, as in the [Catch up manifest](../examples/catchup/manifest.json).

| Capability | API |
| --- | --- |
| `message.get_recent` | `ctx.message.get_recent(limit=20, hours=24, include_replies=True)` reads once from the current authorized conversation before the command. Up to 32 entries over 24 hours, 16 KiB total, oldest first. Each has `role`, `text` and Unix time `at_ms`. |
| `message.build_readable` | `ctx.message.build_readable(rows)` formats those entries locally. Also declare `message.get_recent`. |
| `llm.get_available_models` | `ctx.llm.get_available_models()` returns the assigned model ID in a list or an empty list. |
| `llm.generate` | `ctx.llm.generate(prompt, model="", temperature=None, max_tokens=None)` makes one request. Read `result["response"]`. |

A prompt can be a string or 1–32 objects containing `role` and `content`. An optional initial `system` message may precede `user` and `assistant` messages. End with `user` and keep the total content within 16 KiB. Model output can reach 16 KiB. Fit the command reply within 4,096 UTF-8 bytes.

On a live host the prompt goes to the bound model and can incur charges. If you include recent messages, those messages go with it. Keep model credentials on the host.

<a id="images"></a>

## Return an image

[Sparkline](../examples/sparkline/plugin.py) creates a PNG and returns a caption of `4 → 16`. The simulator saves the image to a new file and reports the byte count and SHA-256 digest.

```sh
aionema-plugin run examples/sparkline --text "4 7 6 12 10 16" --image-out chart.png
```

A command can return one `Image(data, caption="4 → 16")` with `send.image` and `reply`. For `Image(data, kind="emoji")` declare `send.emoji`. Pass encoded PNG, JPEG, GIF or WebP bytes up to 2 MiB. The host decodes the image and checks that each dimension is at most 4,096 pixels.

<a id="wheels"></a>

## Resolve plugin dependencies offline

[Compass](../examples/compass/manifest.json) declares `{"type":"python_package","name":"aionema-example-bearing","version_spec":">=1.0,<2","local_only":true}` inside its `dependencies` array. The [example builder](../examples/compass/build_wheels.py) creates two versions and their shared dependency in a new directory. Version 1.x returns `NE` for 45 degrees.

```sh
python examples/compass/build_wheels.py compass-wheels
aionema-plugin run examples/compass --wheelhouse compass-wheels --text 45
```

Use Python with pip 22.2+ for wheel installation. Declare up to 16 package names with optional version comparisons. The simulator resolves dependencies from `--wheelhouse` into a temporary directory. Include compatible wheels for all transitive dependencies. Source builds, install commands and direct URLs are unsupported.

`pack` includes the dependency declarations. Supply the wheels separately. For local installation, the operator sets `AIONEMA_PLUGIN_WHEELHOUSE` to the absolute wheel directory before starting Aionema, then prepares dependencies for the installed version. `local_only` requires local preparation.

<a id="release"></a>

## Review and release a plugin

Keep `plugin.py`, `manifest.json`, tests and usage instructions in the plugin's own repository. Pin the SDK revision in your team setup and record `aionema-plugin --version`. Review changes to permissions, dependencies and data handling before building. Use synthetic fixtures.

The following commands start in the SDK checkout and release the tutorial's `demo.hello`. Use a fresh output name and review directory for each build.

```sh
cd ../hello
python -m unittest -v
aionema-plugin check
aionema-plugin pack -o demo.hello-0.1.0-alpha.1.aionema-plugin
aionema-plugin check demo.hello-0.1.0-alpha.1.aionema-plugin
aionema-plugin inspect demo.hello-0.1.0-alpha.1.aionema-plugin
aionema-plugin unpack demo.hello-0.1.0-alpha.1.aionema-plugin -o ../hello-review
aionema-plugin run demo.hello-0.1.0-alpha.1.aionema-plugin --text Mira
python -c "import hashlib, pathlib; print(hashlib.sha256(pathlib.Path('demo.hello-0.1.0-alpha.1.aionema-plugin').read_bytes()).hexdigest())"
```

- **Review the contents.** `check`, `inspect`, `pack` and `unpack` do not execute plugin code. `inspect` reports the manifest, entry digest and runtime metadata. Compare the extracted `plugin.py`, `manifest.json`, `runtime/aionema_plugin.py` and `runtime/info.json` with the reviewed sources. The runtime hash covers the UTF-8 module source. The final command hashes the whole file.
- **Test the artifact.** `run` on the package executes its embedded module. The expected reply is `Hello, Mira!`. Running a source directory uses the installed SDK's runtime, including when you point it at an unpacked directory.
- **Hand off the release.** Share the package, its full SHA-256 through a trusted channel, the source revision, permissions, optional wheels and a sample call. The package is UTF-8 JSON with `manifest`, `code` and `runtime`, up to 512 KiB total. The manifest allows 64 KiB, the entry and runtime modules 128 KiB each. Extra plugin files stay in the repository.

The SDK version is `0.2.0-alpha.2` (`0.2.0a2` in Python metadata). The starter plugin and the nine examples use `0.1.0-alpha.1`. Bump the plugin version when shipping changed contents, including a new embedded runtime. Keep the same ID for an update. Use `0.1.0-alpha.2` for the next tutorial build. A plugin version may also use `X.Y.Z`.

### Verify on a compatible host

Use a [host with embedded runtime support](https://github.com/Aionema/Aionema/blob/main/docs/guides/plugins.en.md) and Python 3.10+. Compatibility depends on `aionema.plugin.v1`, runtime protocol 1 and the requested capabilities. Older alpha builds may expect a different package shape. To migrate a previous two-field package, rebuild from the original source directory with this SDK and a new plugin version.

1. Open **Plugins → Import native plugin**, select the file and choose **Import into local catalog**. Find `demo.hello` and install it. New installations start disabled.
2. On a test LifeId, check the version, settings and `reply` grant. Select **Authorize and enable**. In the component debugger, run `hello` with input `Mira`. It uses saved settings and temporary empty storage.
3. In a local test chat send `/demo.hello:hello Mira`. With default settings expect `Hello, Mira!`. The short form `/hello Mira` works for unique, unreserved names. Disable the plugin when finished.

<a id="catalog"></a>

## Prepare a catalog submission

From `hello`, use the package you tested above. This local exercise uses a sample publisher, repository, commit and date. The CLI parses the files without importing the plugin or contacting GitHub.

```sh
aionema-plugin catalog demo.hello-0.1.0-alpha.1.aionema-plugin \
  --out ../catalog-preview/plugins \
  --publisher "Example Team" \
  --repository https://github.com/example/hello \
  --revision 0123456789abcdef0123456789abcdef01234567 \
  --notes-zh "新增可配置的问候语。" \
  --notes-en "Add a configurable greeting." \
  --released 2026-12-15 \
  --platforms linux,macos,windows
aionema-plugin inspect ../catalog-preview/plugins/packages/demo.hello/0.1.0-alpha.1.aionema-plugin
```

Open `../catalog-preview/plugins/index.json`. The `aionema.catalog.v1` index contains one record in `releases`. Compare its `manifest` and `runtime` with the inspection output. Compare `sha256` and `bytes` with the original package. The package digest covers every byte, including whitespace. The runtime digest covers the embedded module.

You can pass a source directory in place of the package. The CLI then builds with the current SDK, just like `pack`. To submit exactly what you tested, pass the tested file.

| Input | What to provide |
| --- | --- |
| `--out` | The target `plugins/` directory. The CLI creates it if needed or appends to its current index. |
| `--publisher` and `--repository` | Up to 100 characters for the publisher. Use `https://github.com/owner/repo` without a trailing slash or `.git`. Keep both values unchanged for the same plugin ID. |
| `--revision` | The full lowercase Git commit ID of the plugin source, 40 or 64 hexadecimal digits. |
| `--released` | A valid calendar date in `YYYY-MM-DD` format. |
| `--notes-zh` and `--notes-en` | A nonempty release note in each language, up to 1,000 characters each. Describe new permissions or dependencies. |
| `--platforms` | Comma-separated platform names, each used once. Omit the option for all three defaults. List only the platforms you support. |

The index holds up to 2,048 releases and 8 MiB. A plugin ID and version identify a single release, including a withdrawn one. The CLI refuses to replace an existing package. For an update, increment the plugin version and repeat the checks.

### Request review in Aionema

1. Choose your own plugin ID for distribution. Keep `demo.*` and `dev.*` for local practice. Build from the reviewed plugin source, check `git status --short` and record `git rev-parse HEAD` in that repository.
2. On a branch of a current [Aionema/Aionema](https://github.com/Aionema/Aionema) checkout, use its `plugins/` directory as `--out`, for example `../Aionema/plugins` from a sibling plugin project. Run the command with your real publisher, repository, commit, date, platforms and notes. Append to the existing index so other releases stay intact.
3. Review the change to `plugins/index.json` and the new `plugins/packages/<id>/<version>.aionema-plugin`. Check the manifest, permissions, dependencies and both digests. Share only public code and synthetic test inputs.
4. When you choose to submit, include those two files in a pull request to `Aionema/Aionema`. Link the source commit and describe a reproducible test and expected result for maintainers. The CLI leaves Git commits, uploads and review requests to you.

<a id="debug"></a>

## Troubleshooting

| Symptom | Next check |
| --- | --- |
| `aionema-plugin` not found | Activate the environment and run `python -m aionema_plugin --version`. Install from the SDK checkout if needed. |
| Component mismatch or `component not declared` | Match the kind, name and order across the manifest and decorator. Add `--kind` and `--name` to select the handler. |
| `plugin process failed` or timeout | Reproduce with `Plugin.invoke()` under the debugger. Check imports, inputs, return type and the simulator's five-second execution limit. |
| Unknown setting or wrong type | Pass `--config` as a JSON object. Use `true` for a boolean and `"3"` for a storage value. |
| `output already exists` | Use a new package filename, image filename or extraction directory. |
| Runtime digest mismatch | Compare the package with a trusted build or rebuild from reviewed source before execution. |
