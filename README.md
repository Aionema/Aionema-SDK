<p align="center">
  <strong>双语 · Bilingual</strong> &nbsp; / &nbsp; <a href="README.zh-CN.md">简体中文</a> &nbsp; / &nbsp; <a href="README.en.md">English</a>
</p>

<p align="center">
  <img src="assets/aionema.svg" width="640" alt="Aionema 恒宇">
</p>

<h1 align="center">Aionema 恒宇 · Python Plugin SDK</h1>

<p align="center">
  <a href="docs/guide.zh-CN.md"><strong>插件开发指南</strong></a> &nbsp;·&nbsp;
  <a href="docs/guide.en.md"><strong>Plugin developer guide</strong></a> &nbsp;·&nbsp;
  <a href="examples/">九个示例 · Nine examples</a>
</p>

为[恒宇](https://github.com/Aionema/Aionema)开发原生插件。用 Python 编写命令、工具和聊天钩子，在本地模拟消息与回执，再把插件和运行模块打成一个文件。

Build native plugins for [Aionema](https://github.com/Aionema/Aionema). Write commands, tools and chat hooks in Python, simulate messages and receipts locally, then ship your plugin and its runtime in one file.

## 换算五公里 · Convert five kilometres

在本仓库根目录用 Python 3.10+ 运行，无需启动恒宇。

Run from the repository root with Python 3.10+ and the standard library. The host can stay offline.

```sh
python3 -m aionema_plugin run examples/units --kind tool --arguments '{"value":5,"unit":"km"}'
```

`"text":"3.11 mi"` · [处理函数 / Handler](examples/units/plugin.py) · [清单 / Manifest](examples/units/manifest.json)

## 申请收录 · Submit a plugin

用 `aionema-plugin catalog` [在本地生成版本记录](docs/guide.zh-CN.md#catalog)和插件包。准备好后，可向 [Aionema/Aionema](https://github.com/Aionema/Aionema) 的 `plugins/` 目录提交拉取请求，交由维护者审核。

Use `aionema-plugin catalog` to [prepare a release entry and package locally](docs/guide.en.md#catalog). When ready, open a pull request for `plugins/` in [Aionema/Aionema](https://github.com/Aionema/Aionema) for maintainer review.

[创建第一个插件](README.zh-CN.md) · [Create your first plugin](README.en.md) · [Protocol](docs/protocol.md) · [Maintainers](docs/maintainers.md) · [AGPL-3.0-only](LICENSE)
