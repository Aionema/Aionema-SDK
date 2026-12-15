<p align="center">
  <a href="README.md">双语 · Bilingual</a> &nbsp; / &nbsp; <strong>简体中文</strong> &nbsp; / &nbsp; <a href="README.en.md">English</a>
</p>

<p align="center">
  <img src="assets/aionema.svg" width="480" alt="Aionema 恒宇">
</p>

# 恒宇插件 SDK

用 Python 3.10+ 和标准库开发[恒宇](https://github.com/Aionema/Aionema)原生插件。SDK 可以创建项目、校验清单、模拟一次调用，再把运行模块和插件代码打成一个文件。开发时无需启动恒宇、接入聊天账号或配置模型密钥。

**[插件开发指南](docs/guide.zh-CN.md)** · [九个示例](examples/) · [通信协议](docs/protocol.md) · [SDK 维护](docs/maintainers.md)

## 从源码安装

```sh
git clone https://github.com/Aionema/Aionema-SDK.git
cd Aionema-SDK
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-index --no-build-isolation .
aionema-plugin --version
```

Windows PowerShell 下用 `py -3 -m venv .venv` 创建环境，再用 `.\.venv\Scripts\Activate.ps1` 激活。命令行显示 `0.2.0-alpha.2`，Python 包版本为 `0.2.0a2`。在仓库根目录也可以直接用 `python -m aionema_plugin`。

## 写一条命令

在 SDK 仓库旁新建一个插件项目。模拟运行时，`--text` 只填**命令名后面的文字**。

```sh
aionema-plugin new ../hello --id demo.hello
cd ../hello
aionema-plugin check
aionema-plugin run --text Mira
```

输出中可以看到 `"text":"Hello, Mira!"`。打开 `plugin.py`，看看处理函数如何读取 `manifest.json` 里声明的 `greeting` 配置。

```python
from aionema_plugin import Context, Plugin

plugin = Plugin()


@plugin.command("hello")
def hello(ctx: Context) -> str:
    name = ctx.text.strip()[:64] or "world"
    return f"{ctx.config.text('greeting')}, {name}!"
```

## 打包并试用另一句问候

```sh
aionema-plugin pack -o hello.aionema-plugin
aionema-plugin inspect hello.aionema-plugin
aionema-plugin run hello.aionema-plugin --text Mira --config '{"greeting":"Welcome"}'
```

这次返回 `Welcome, Mira!`，问候语只在本次模拟中生效。`check`、`inspect`、`pack` 和 `unpack` 静态处理文件。`run` 会执行代码，请使用可信插件和依赖。

在[支持内嵌运行模块协议 v1 的恒宇](https://github.com/Aionema/Aionema/blob/main/docs/guides/plugins.zh-CN.md)中，打开「插件」导入文件，安装 `demo.hello`，核对 `reply` 权限并启用。发送 `/demo.hello:hello Mira` 即可试用。宿主需要 Python，无需安装开发用的 SDK。

## 准备收录资料

用 `aionema-plugin catalog` 为刚才试过的插件包生成本地版本记录。以下仓库和提交号是练习用的占位值。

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

命令只在本机写入 `index.json` 和对应版本的插件包。决定[申请收录](docs/guide.zh-CN.md#catalog)时，换用真实源码提交号，向 [Aionema/Aionema](https://github.com/Aionema/Aionema) 的 `plugins/` 目录提交拉取请求，交由维护者审核。

## 从示例开始

| 想做的事 | 示例 |
| --- | --- |
| 按会话计数，提供只读查询工具 | [星光](examples/starlight/) |
| 用带类型的参数换算距离 | [距离换算](examples/units/) |
| 修改回复草稿，筛选检索结果和学习提案 | [聊天钩子](examples/hooks/) · [目录筛选](examples/filters/) |
| 观察收件和投递状态 | [事件观察](examples/observer/) |
| 调用绑定模型，回顾近期对话 | [观察笔记](examples/fieldnote/) · [对话回顾](examples/catchup/) |
| 生成折线图，加载本机 wheel | [折线图](examples/sparkline/) · [指南针](examples/compass/) |

[查看 11 种模板、调试和发布步骤](docs/guide.zh-CN.md) · [AGPL-3.0-only](LICENSE)
