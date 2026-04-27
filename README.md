# HidBrowser

默认使用 **Qt WebEngine**（Chromium）打开一个精简桌面窗口：支持 JavaScript、表单、多标签，**不需要安装 Browsh**。

为贴近 [Browsh](https://www.brow.sh/) 的阅读体验，默认 Qt 模式已启用：**暗色界面**、**不加载页面图片**（并隐藏 `img`/`picture`/`video` 占位）、**等宽字体与深色正文底**、以及 Chromium **强制深色站点**（可能与部分站点配色叠加，属预期范围）。

若你已安装 Browsh，可用 **`--browsh`** 在终端里使用 Firefox headless + 字符画面浏览。

## 不能安装 Browsh 时怎么做？

直接使用默认模式即可：

```bash
pip install -e .
python -m hidbrowser
python -m hidbrowser https://example.com
```

只需 **Python + PySide6**（`pip install` 会从 PyPI 拉取），无需 Browsh、也无需单独配置 Browsh 的二进制。

- 界面：一行地址栏 + 多标签（见窗口内快捷键）。
- 适合需要完整网页能力、又无法在机器上安装 Browsh 的场景。

## 可选：Browsh 模式

若系统里已有 `browsh`（并安装 Firefox），可：

```bash
python -m hidbrowser --browsh https://example.com
```

找不到时可设置环境变量 `BROWSH_BINARY` 指向 `browsh.exe` 完整路径。

## 依赖

- **默认模式**：`PySide6`（含 Qt WebEngine，体积较大属正常）。
- **Browsh 模式**：无额外 Python 依赖；需自行安装 Browsh。

## 快捷键（Qt 模式）

| 按键 | 作用 |
|------|------|
| Enter（地址栏） | 打开网址 |
| Ctrl+T / Ctrl+W | 新标签 / 关闭标签 |
| Ctrl+L | 焦点到地址栏 |
| Ctrl+R | 刷新 |
| Alt+← / Alt+→ | 后退 / 前进 |
| Esc | 停止加载 |
