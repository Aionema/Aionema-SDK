# Native plugin protocol 1

Aionema runs one command, tool, event or hook per worker. A plugin returns a candidate to the host. The host checks the active Life, source permissions, installed generation, settings, evidence and budget before it commits a change or hands a reply to a platform.

[Developer guide](guide.en.md) · [中文指南](guide.zh-CN.md) · [Runtime implementation](../aionema_plugin/__init__.py)

## Package and versions

A `.aionema-plugin` is one UTF-8 JSON object, up to 512 KiB. Its three top-level fields have separate jobs.

| Field | Contract |
| --- | --- |
| `manifest` | `aionema.plugin.v1` metadata, components, settings, capabilities and optional Python dependencies. The plugin author chooses the plugin version. |
| `code` | Up to 128 KiB of UTF-8 source for `plugin.py`, exporting a registered `plugin` object. |
| `runtime` | `protocol` is the integer 1. `version` identifies this SDK release. `source` is the complete standalone Python module, up to 128 KiB. `sha256` is the lowercase hexadecimal digest of its UTF-8 bytes. |

The SDK release, plugin release and host release can advance independently. This SDK line uses `0.x.y-alpha.n` versions and PEP 440 wheel names. The host checks the protocol and capabilities. The digest identifies the module contents. Use a trusted distribution channel to verify the publisher.

`check`, `inspect` and `unpack` use static parsing. When building from a source directory, `pack` includes the runtime supplied by the installed SDK. When running a packed file, the simulator and host execute its bundled module. The host can run the package with Python 3.10+ and any approved plugin dependencies, without access to the SDK checkout.

## Execution

The host stages the two Python files and an optional isolated wheel directory. It starts Python with `-I -B -S -X utf8`, preserves a binary protocol pipe and redirects ordinary stdout. Python code runs under the host's operating-system account. Protocol permissions constrain host operations. They do not isolate the process from files or network access available to that account.

Each frame is one UTF-8 JSON object followed by LF. The host sends one invocation, answers any permitted command service requests, then reads exactly one final outcome and EOF. It correlates every frame by `request_id`. Duplicate JSON keys, malformed frames, excess data or a failed process invalidate the result. The host applies a five-second worker deadline, measured separately from time in host services.

### Invocation

```json
{"protocol":1,"request_id":"example-7","action":"invoke","kind":"command","name":"hello","text":"Mira","config":{"greeting":"Hello"},"storage":{}}
```

The request size limit is 256 KiB. The host supplies validated settings and a snapshot of authorized plugin storage. Hooks also receive `hook`, read-only subscriptions receive `event`, typed planner tools receive `arguments`, and eligible commands receive `services`. Each kind has a distinct input schema. See [the examples](../examples) for executable handlers.

### Command services

The optional `services` object advertises the current command's model and history permissions. An optional `models` list contains at most one model ID. `generate`, `recent` and `readable` are booleans. A worker can ask for one history window and one generation. Formatting and listing available models run locally.

```json
{"protocol":1,"request_id":"example-7","action":"host_call","method":"message.get_recent","params":{"limit":5,"hours":1,"include_replies":true}}
{"protocol":1,"request_id":"example-7","action":"host_result","result":{"messages":[{"role":"user","at_ms":9000,"text":"Seven at the bridge?"}]}}
```

```json
{"protocol":1,"request_id":"example-7","action":"host_call","method":"llm.generate","params":{"prompt":"Summarize this suggestion.","model":"","temperature":0.2,"max_tokens":64}}
{"protocol":1,"request_id":"example-7","action":"host_result","result":{"success":true,"response":"A suggestion","reasoning":"","model":"example","model_name":"example"}}
```

The host derives the chat, endpoint, credentials and model from the claim. Failure, withdrawal or revoked permission can end the worker without a service result. The claim is single-use. The model service can incur costs in a live chat.

### Outcome

```json
{"protocol":1,"request_id":"example-7","text":"Hello, Mira!","storage":{},"logs":[]}
```

Return up to 64 KiB before media. An image adds one `image` object with `kind` of `image` or `emoji` and `data` in standard Base64. Decoded media is limited to 2 MiB. `blocked` and `omit` apply only to the appropriate hooks. The host verifies the result against the manifest and original inputs. Only the platform receipt confirms delivery.

## Test vectors

The [SDK checks](../tests/test_sdk.py) exercise the wire format, permission limits, stale frames and simulation. The [fixture exporter](../scripts/export_fixtures.py) creates a self-contained built-in package and compact inputs for the host's offline tests.
