# 开发恒宇原生插件

[English](guide.en.md) · [SDK 首页](../README.zh-CN.md) · [通信协议](protocol.md) · [SDK 维护](maintainers.md)

先写一条问候命令，用两组输入验证结果，再把一个 `.aionema-plugin` 文件交给部署者。下文的九个示例都使用合成数据，开发工具、聊天钩子或模型调用时无需启动恒宇。

[第一条命令](#start) · [模板](#templates) · [测试](#tests) · [配置](#settings) · [工具](#tools) · [钩子](#hooks) · [事件](#events) · [历史与模型](#services) · [图片](#images) · [依赖](#wheels) · [发布](#release) · [申请收录](#catalog) · [排错](#debug)

<a id="start"></a>

## 第一条命令

选一个工作目录，把 `Aionema-SDK` 和自己的插件项目 `hello` 并排存放。如果已经按[快速入门](../README.zh-CN.md)完成操作，保持环境激活，在 `hello` 目录从[模板](#templates)继续。

准备带有 `venv` 和 `pip` 的 Python 3.10+。取得源码后可以离线安装。下文的 shell 命令使用 POSIX 引号规则。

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

在 Windows PowerShell 中，用 `py -3 -m venv .venv` 和 `.\.venv\Scripts\Activate.ps1` 替换创建和激活环境的两条命令。安装后，`aionema-plugin` 和 `python -m aionema_plugin` 支持相同操作。运行 `aionema-plugin run --help` 可查看模拟选项。

两次结果中的 `text` 分别为 `Hello, Mira!` 和 `Welcome, world!`。第二次只改了问候语，名字留空。每次 `run` 都会启动新的 Python 进程，输出一条 JSON 结果。该进程拥有当前系统账号的文件和网络权限，请使用可信的插件和 wheel。

### 清单和代码如何配合

`plugin.py` 在模块顶层创建名为 `plugin` 的对象，用装饰器注册同步函数。命令从 `ctx.text` 读取命令名后面的文字。返回字符串提交回复候选，返回 `None` 保持沉默。宿主负责核对授权并投递。

```python
from aionema_plugin import Context, Plugin

plugin = Plugin()


@plugin.command("hello")
def hello(ctx: Context) -> str:
    name = ctx.text.strip()[:64] or "world"
    return f"{ctx.config.text('greeting')}, {name}!"
```

`manifest.json` 声明这条命令、问候语的默认值和返回文字所需的权限。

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

发布自己的插件前，选用自己的 ID 前缀，后续版本保持同一 ID。`aionema.` 是内置插件的保留前缀。插件 ID 需匹配 `[a-z][a-z0-9._-]{2,79}`，组件名、参数名、配置键和存储键需匹配 `[a-z][a-z0-9_]{0,47}`。

在顶层函数的装饰器中直接写出参数值。静态检查会逐一比对组件类型、名称和钩子顺序，每个插件最多 16 个组件。`check` 按 Python 3.10 语法解析源码，不导入插件。`run` 还会执行导入，并按清单权限校验结果。

<a id="templates"></a>

## 选择 11 种模板之一

`new DIR --kind KIND` 生成一个可运行的组件。下面的只读规划工具把 `21` 翻倍，返回 `42`。

```sh
aionema-plugin new ../double --id demo.double --kind tool
aionema-plugin run ../double --kind tool --arguments '{"value":21}'
```

| `--kind` | 注册方式 | 输入与结果 |
| --- | --- | --- |
| `command`（默认） | `@plugin.command("hello")` | 读取 `ctx.text`，可返回文字、图片或保持沉默。 |
| `tool` | `@plugin.tool("double")` | 读取 `ctx.arguments`，向规划模型返回文字。 |
| `event` | `@plugin.event("watch")` | 在命令行或调试面板中手工触发事件。 |
| `filter_history` | `@plugin.hook("filter_history", "sample")` | 按 `ctx.roles` 的位置隐藏部分助手历史。 |
| `filter_recall` | `@plugin.hook("filter_recall", "sample")` | 略过本轮部分检索结果。 |
| `filter_learning` | `@plugin.hook("filter_learning", "sample")` | 略过部分学习提案。 |
| `before_plan` | `@plugin.hook("before_plan", "sample")` | 向规划模型提供提示。 |
| `after_reply` | `@plugin.hook("after_reply", "sample")` | 保留、修改或拦截草稿。 |
| `before_send` | `@plugin.hook("before_send", "sample")` | 核对待发文字和可选的群号。 |
| `message_observed` | `@plugin.event("watch", on="message_observed")` | 观察收到的消息，返回 `None`。 |
| `delivery_recorded` | `@plugin.event("watch", on="delivery_recorded")` | 观察投递状态，返回 `None`。 |

每个处理函数都收到一个 `Context`，含 `request_id`、`kind`、`name`、`text` 和只读的 `config`。其他字段按组件提供。同一类型有多个处理函数时，给 `run` 加上 `--name NAME` 选择一个。省略名称时，模拟器按顺序运行第一个匹配的组件。

<a id="tests"></a>

## 测试处理函数

在 `hello/plugin.py` 旁保存 `test_plugin.py`。`Plugin.invoke()` 接受一条[协议请求](protocol.md)，在内存中返回结果。直接测试时要提供完整配置。用命令行运行时，SDK 会自动合并清单默认值。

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

保持虚拟环境激活，在 `hello` 下执行以下命令。

```sh
python -m unittest -v
aionema-plugin check
aionema-plugin run --text " Mira " --config '{"greeting":"Welcome"}'
```

排查失败用例时，在 `hello()` 中设断点，用 `python -m pdb -m unittest test_plugin` 调试。直接调用能看到 Python 异常。命令行模拟器会隐藏插件打印内容和异常堆栈，避免污染通信数据或泄露输入。

<a id="settings"></a>

## 读取配置并按会话保存数据

回到 SDK 仓库运行九个示例。[星光](../examples/starlight/plugin.py)可以增加星星、读取计数和记录手工事件。对照[清单](../examples/starlight/manifest.json)查看所需配置和权限。

```sh
cd ../Aionema-SDK
aionema-plugin run examples/starlight --text Mira --config '{"step":3}'
aionema-plugin run examples/starlight --kind tool --name count --storage '{"count":"3"}'
aionema-plugin run examples/starlight --kind event --name observe --text "Test"
```

第一条结果包含 `"storage":{"count":"3"}`。第二条命令读取传入的快照，返回 `3`。第三条只输出一条事件日志。每次命令行调用独立运行。要模拟下一轮，把上一轮的 `storage` 对象传给 `--storage`。

部署者为一个 LifeId 保存一次配置，当前和未来的群聊、私聊共用这份配置。各会话的插件数据分别授权和存放。配置最多 16 个键，JSON 合计最多 128 KiB。读取时使用类型对应的方法。

| 配置类型 | 读取方法 | 可用值 |
| --- | --- | --- |
| `text` | `ctx.config.text("greeting")` | 最多 1,024 个 UTF-8 字节 |
| `integer` | `ctx.config.integer("step")` | 32 位有符号整数 |
| `boolean` | `ctx.config.boolean("show_count")` | JSON 的 `true` 或 `false` |
| `number` | `ctx.config.number("keep_ratio")` | 有限数值 |
| `strings` | `ctx.config.strings("blocked_terms")` | 最多 64 个字符串，每项最多 256 字节，读取结果为元组 |

把需要的权限逐项写入 `capabilities`。部署者在启用前核对并授权。

| 权限 | 用法 |
| --- | --- |
| `reply` | 命令、手动工具或手动事件返回文字。输入和返回文字各不超过 4,096 个 UTF-8 字节。图片说明也需要 `reply`。 |
| `storage` | 修改 `ctx.storage` 的字符串快照。最多 32 个键，每个值最多 1,024 字节，合计不超过 16 KiB。宿主核对后替换原快照。 |
| `log` | 调用 `ctx.log("Count updated.")`，每次运行最多 8 条，每条最多 512 字节。日志中避免记录凭据和聊天原文。 |
| `planner_tool` | 向规划模型提供带类型参数的工具。 |
| 钩子或订阅名称 | 按 `kind` 的原名逐项声明，如 `before_send` 或 `message_observed`。 |
| `message.*`、`llm.*`、`send.*` | 按下文的完整名称逐项声明命令能力。清单不接受通配符。 |

<a id="tools"></a>

## 向规划模型返回查询结果

[距离换算](../examples/units/plugin.py)将 5 公里换成 `3.11 mi`。可以对照[参数定义](../examples/units/manifest.json)尝试修改下方输入。

```sh
aionema-plugin run examples/units --kind tool --name convert_distance --arguments '{"value":5,"unit":"km"}'
```

带有 `parameters` 的 `tool` 组件需要 `planner_tool` 权限。零参数工具写 `[]`。可选字段 `argument_example` 用于预填调试输入。省略 `parameters` 时，组件是手工运行的工具，输入从 `ctx.text` 读取。

- 最多声明 12 个参数。每个参数都要有 `name`、`kind`、`description` 和布尔值 `required`。类型可用 `text`、`integer`、`number` 或 `boolean`。参数对象只接受已声明的键，合计最多 4,096 字节。
- 读取 `ctx.arguments` 及获准使用的当前来源只读存储。规划调用的 `text` 为空，不能写存储或日志。
- 返回非空白文字，最多 4,096 字节。规划模型结合结果决定是否回复以及如何措辞。工具向模型返回结果无需 `reply` 权限。

<a id="hooks"></a>

## 筛选上下文，编辑回复

[聊天钩子](../examples/hooks/plugin.py)展示普通聊天的四个处理阶段。显式插件命令走单独的流程。用 `@plugin.hook("before_send", "guard_send", order=10)` 这样的装饰器注册处理函数，按[清单](../examples/hooks/manifest.json)中的 `kind`、`name` 和 `order` 填写，并声明与阶段同名的权限。

```sh
aionema-plugin run examples/hooks --kind filter_history --roles '["assistant","user","assistant"]'
aionema-plugin run examples/hooks --kind before_plan --text 'Ready?'
aionema-plugin run examples/hooks --kind after_reply --text 'Assistant: Ready!'
aionema-plugin run examples/hooks --kind before_send --text '[draft] Ready!'
aionema-plugin run examples/hooks --kind before_send --text 'Ready!' --group-id 7 --config '{"muted_groups":["7"]}'
```

| 阶段 | 预期结果 |
| --- | --- |
| `filter_history` | `"omit":[0]` 隐藏最早的助手消息。`ctx.roles` 最多包含 64 个角色，只能隐藏助手消息。 |
| `before_plan` | `Answer the question first.` 是本轮的规划提示。返回 `None` 则不追加提示。 |
| `after_reply` | `Ready!` 替换草稿。返回 `None` 则保留草稿。 |
| `before_send` | 两次均返回 `"blocked":true`。第一次匹配草稿标记，第二次命中静默群号。私聊中 `ctx.group_id` 为 `None`。 |

后两个阶段都能用 `HookResult.block()` 拦截回复。非空草稿改写后仍须有正文。钩子无法访问插件存储。宿主按 `order` 从小到大执行，取值为 −100 至 100，默认 0。顺序相同时按插件 ID 和组件名排序。后一个处理函数接收前一个的处理结果。

[目录筛选](../examples/filters/plugin.py)从 `ctx.candidates` 读取由 `Candidate` 组成的元组。下面两次都返回 `"omit":[0]`。

```sh
aionema-plugin run examples/filters --kind filter_recall --candidates '[{"kind":"jargon","basis":"observation","label":"Sandbox","detail":"Trial room"}]'
aionema-plugin run examples/filters --kind filter_learning --candidates '[{"kind":"jargon","basis":"inference","label":"Sky","detail":"Tentative term"}]'
```

返回 `HookResult(omit=(0, 2))` 跳过第一项和第三项，返回 `None` 保留全部。下标从 0 开始，须严格递增。`filter_recall` 最多收到 9 项本轮获准使用的检索结果。`filter_learning` 最多收到 4 项 `basis` 为 `inference` 的模型提案，不含表情。这两个筛选器只能从当前列表删减条目，不能写日志。

<a id="events"></a>

## 观察收件和投递回执

[事件观察](../examples/observer/plugin.py)分别记录一条两字节的私聊消息和一次投递成功的回执。两个订阅函数均返回 `None`，存储保持为空。

```sh
aionema-plugin run examples/observer --kind message_observed --audience direct --text "Hi"
aionema-plugin run examples/observer --kind delivery_recorded --platform local --status delivered
```

`ctx.event` 包含两个不透明编号 `id` 和 `message_id`、平台 `platform`、会话类型 `audience`（`group` 或 `direct`）和状态 `status`。只有 `message_observed` 接收原文，最多 16 KiB，状态为 `None`。回执的正文为空，状态必填，可用 `uncertain`、`delivered`、`rejected` 或 `suppressed`。结果未知时，后续回执可以补充确认。要修改草稿，请使用回复钩子。

<a id="services"></a>

## 读取近期对话并调用模型

[观察笔记](../examples/fieldnote/plugin.py)整理传入的观察内容。[对话回顾](../examples/catchup/plugin.py)汇总最近最多 12 条文字。模拟器只从 `--history` 读取对话，模型回答采用 `--model-response` 指定的文字。再试一次省略历史，对话回顾会保持沉默。

```sh
aionema-plugin run examples/fieldnote --text "Two swifts" --model-response "Two swifts spotted."
aionema-plugin run examples/catchup --history '[{"role":"user","text":"Hike on Saturday."},{"role":"assistant","text":"Meet at seven?"}]' --model-response "Saturday hike. Time undecided."
```

这些能力供显式命令使用。参照[对话回顾清单](../examples/catchup/manifest.json)，按调用的方法逐项声明。

| 权限 | 用法 |
| --- | --- |
| `message.get_recent` | `ctx.message.get_recent(limit=20, hours=24, include_replies=True)` 可读取一次当前会话中触发命令前的获准文字。最近 24 小时内最多 32 条，合计不超过 16 KiB，按时间从旧到新排列。每条含 `role`、`text` 和 Unix 毫秒时间 `at_ms`。 |
| `message.build_readable` | `ctx.message.build_readable(rows)` 在本机把已读文字排成对话。须同时声明 `message.get_recent`。 |
| `llm.get_available_models` | `ctx.llm.get_available_models()` 返回包含当前绑定模型 ID 的列表，未绑定时返回空列表。 |
| `llm.generate` | `ctx.llm.generate(prompt, model="", temperature=None, max_tokens=None)` 可调用一次，从 `result["response"]` 取回正文。 |

提示可以是字符串，也可以是 1 至 32 项含有 `role` 和 `content` 的对象列表。首项可用 `system`，其他项使用 `user` 或 `assistant`，末项须为 `user`。正文合计最多 16 KiB。模型输出最长为 16 KiB，命令回复要控制在 4,096 个 UTF-8 字节内。

实际调用时，宿主把提示交给已绑定的模型，可能产生费用。提示中包含的对话原文也会一起发送。模型凭据由宿主管理。

<a id="images"></a>

## 返回图片

[折线图](../examples/sparkline/plugin.py)生成一张 PNG，并附上说明 `4 → 16`。模拟器会把图片保存到新文件，输出字节数和 SHA-256。

```sh
aionema-plugin run examples/sparkline --text "4 7 6 12 10 16" --image-out chart.png
```

每条命令可以返回一个 `Image(data, caption="4 → 16")`，需声明 `send.image` 和 `reply`。返回 `Image(data, kind="emoji")` 时声明 `send.emoji`。传入已编码的 PNG、JPEG、GIF 或 WebP 文件字节，最多 2 MiB。宿主会解码并检查宽高各不超过 4,096 像素。

<a id="wheels"></a>

## 离线准备插件依赖

[指南针清单](../examples/compass/manifest.json)在 `dependencies` 数组中声明 `{"type":"python_package","name":"aionema-example-bearing","version_spec":">=1.0,<2","local_only":true}`。[示例构建脚本](../examples/compass/build_wheels.py)会在新目录中生成两个版本和一个共用的间接依赖。按声明选出的 1.x 版本会把 45 度换算为 `NE`。

```sh
python examples/compass/build_wheels.py compass-wheels
aionema-plugin run examples/compass --wheelhouse compass-wheels --text 45
```

准备 wheel 需要 pip 22.2+。清单最多声明 16 个包名，可附版本范围。模拟器从 `--wheelhouse` 指定的目录解析依赖，安装到临时目录。请备齐适合目标系统和解释器的 wheel，包括所有间接依赖。这条流程不接受源码构建、安装命令或直接 URL。

`pack` 会带上依赖声明，wheel 另行提供。离线部署时，部署者在启动恒宇前将 `AIONEMA_PLUGIN_WHEELHOUSE` 设为 wheel 目录的绝对路径，再为已安装的插件版本准备依赖。`local_only` 要求使用本机目录。

<a id="release"></a>

## 团队审查与插件发布

在插件自己的仓库中维护 `plugin.py`、`manifest.json`、测试和使用说明。团队固定使用同一个 SDK 提交，记录 `aionema-plugin --version`。构建前审查权限、依赖和数据处理方式的变化。测试使用合成样本。

以下命令从 SDK 仓库出发，为教程中的 `demo.hello` 准备交付文件。每次构建请使用新的输出文件名和审查目录。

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

- **审查内容。** `check`、`inspect`、`pack` 和 `unpack` 不执行插件代码。`inspect` 显示清单、入口文件哈希和运行模块元信息。将解出的 `plugin.py`、`manifest.json`、`runtime/aionema_plugin.py` 和 `runtime/info.json` 与审查过的来源核对。运行模块的哈希覆盖 UTF-8 源码。最后一条命令计算整个插件包的哈希。
- **试跑成品。** 对插件包执行 `run`，会运行包内的模块，预期返回 `Hello, Mira!`。对源码目录执行 `run` 时使用当前 SDK 的运行模块，解包后的目录也按此处理。
- **交给部署者。** 提供插件包、源码提交号、所需权限、可选的 wheel 和一条示例命令，通过可信渠道提供整包 SHA-256。插件包是含 `manifest`、`code` 和 `runtime` 的 UTF-8 JSON 文件，总计最多 512 KiB。清单上限 64 KiB，入口文件和运行模块各上限 128 KiB。其他项目文件留在源码仓库。

SDK 版本为 `0.2.0-alpha.2`，Python 元数据中记作 `0.2.0a2`。新插件和九个示例的版本均为 `0.1.0-alpha.1`。发布内容有变化时，保留插件 ID 并提高插件版本。更新内嵌运行模块也要提高版本。教程的下一版可以用 `0.1.0-alpha.2`。插件版本也可采用 `X.Y.Z`。

### 在兼容宿主上验收

准备[支持内嵌运行模块的恒宇](https://github.com/Aionema/Aionema/blob/main/docs/guides/plugins.zh-CN.md)和 Python 3.10+。兼容性取决于 `aionema.plugin.v1` 清单、运行模块协议 1 和插件声明的能力。早期 alpha 版可能使用其他包结构。迁移旧版双字段插件包时，用本版 SDK 从原始源码目录重新打包，并更新插件版本。

1. 打开「插件 → 导入原生包」，选择文件并点「导入本机目录」。搜索 `demo.hello` 并安装。新安装的插件默认停用。
2. 在测试用 LifeId 上核对版本、配置和 `reply` 权限，点「授权并启用」。打开「调试组件」，给 `hello` 输入 `Mira` 并运行。调试时使用已保存的配置和临时空存储。
3. 在本机测试会话中发送 `/demo.hello:hello Mira`，默认应收到 `Hello, Mira!`。命令名唯一且未被宿主保留时，可简写为 `/hello Mira`。测试完成后停用插件。

<a id="catalog"></a>

## 生成插件收录记录

在 `hello` 目录中使用上面测过的插件包。以下发布者、仓库、提交号和日期都用于本机练习。命令静态解析文件，不执行插件，也不访问 GitHub。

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

打开 `../catalog-preview/plugins/index.json`。索引格式为 `aionema.catalog.v1`，`releases` 中有一条记录。把记录里的 `manifest` 和 `runtime` 与检查结果比对，再根据原包核对 `sha256` 和 `bytes`。整包哈希覆盖全部原始字节，包括空白字符。运行模块哈希只覆盖内嵌模块源码。

也可以把输入换成源码目录，命令会像 `pack` 一样使用当前 SDK 打包。要交付与测试时字节完全相同的文件，直接传入测过的插件包。

| 参数 | 填写内容 |
| --- | --- |
| `--out` | 目标 `plugins/` 目录。目录不存在时自动创建，已有索引时追加一条记录。 |
| `--publisher` 和 `--repository` | 发布者名称最多 100 个字符。仓库使用 `https://github.com/owner/repo`，末尾不带斜杠或 `.git`。同一插件 ID 的这两项保持不变。 |
| `--revision` | 插件源码的完整 Git 提交号，使用 40 或 64 位小写十六进制字符。 |
| `--released` | 真实存在的日期，格式为 `YYYY-MM-DD`。 |
| `--notes-zh` 和 `--notes-en` | 中英文说明均须填写，每种语言最多 1,000 个字符。新增权限或依赖时请写明。 |
| `--platforms` | 用英文逗号分隔平台名称，至少一项且不能重复。省略时默认三个平台都支持。按实际支持情况填写。 |

索引最多包含 2,048 个版本，总大小不超过 8 MiB。一个插件 ID 和版本号只能对应一条记录，已撤回的版本也保留。命令不会覆盖已有插件包。发布更新时，提高插件版本并重新验证。

### 向恒宇申请收录

1. 正式发布前选用自己的插件 ID，`demo.*` 和 `dev.*` 留作本机练习。从已审查的插件源码构建，在插件仓库用 `git status --short` 核对改动，用 `git rev-parse HEAD` 取得提交号。
2. 在最新的 [Aionema/Aionema](https://github.com/Aionema/Aionema) 工作副本中新建分支。将 `--out` 指向该副本的 `plugins/` 目录。例如，两个项目并排存放时，可在插件目录中填写 `../Aionema/plugins`。换用真实发布者、仓库、提交号、日期、平台和更新说明，执行命令，向现有索引追加本次记录。
3. 检查 `plugins/index.json` 的改动和新增的 `plugins/packages/<id>/<version>.aionema-plugin`。核对清单、权限、依赖和两项哈希。对外分享的代码和合成测试输入须适合公开。
4. 决定提交时，把这两个文件放入发往 `Aionema/Aionema` 的拉取请求。附上源码提交链接、可复现的测试步骤和预期结果，供维护者审核。Git 提交、上传与发起审核都由开发者自行操作。

<a id="debug"></a>

## 排查问题

| 现象 | 下一步 |
| --- | --- |
| 找不到 `aionema-plugin` | 激活虚拟环境并运行 `python -m aionema_plugin --version`。如未安装，在 SDK 仓库中安装。 |
| 组件不匹配或 `component not declared` | 核对清单和装饰器中的类型、名称和顺序。用 `--kind` 和 `--name` 指定处理函数。 |
| `plugin process failed` 或超时 | 在调试器中用 `Plugin.invoke()` 复现，检查导入、输入和返回类型。模拟器的执行时限为 5 秒。 |
| 未知配置项或类型不符 | 用 JSON 对象传入 `--config`，布尔值写 `true`，存储中的数字字符串写 `"3"`。 |
| `output already exists` | 换用新的插件包文件名、图片文件名或解包目录。 |
| 运行模块哈希不匹配 | 运行前先与可信构建结果比对，或从已审查的源码重新构建。 |
