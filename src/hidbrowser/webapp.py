"""基于 Qt WebEngine，界面与阅读风格贴近 Browsh：深色、无图、等宽字体。"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlparse

from PySide6.QtCore import Qt, QStandardPaths, QUrl
from PySide6.QtGui import QAction, QColor, QPalette, QShortcut, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QSlider,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineScript,
    QWebEngineSettings,
)
from PySide6.QtWebEngineWidgets import QWebEngineView


# 首次生成书签文件时的默认项
_DEFAULT_BOOKMARKS: list[dict[str, str]] = [
    {"title": "选股通 · 主题库", "url": "https://xuangutong.com.cn/zhutiku"},
]


def _bookmarks_path() -> Path:
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation)
    if base:
        d = Path(base) / "HidBrowser"
    else:
        d = Path.home() / ".hidbrowser"
    d.mkdir(parents=True, exist_ok=True)
    return d / "bookmarks.json"


def _load_bookmarks_from_disk() -> list[dict[str, str]]:
    path = _bookmarks_path()
    if not path.is_file():
        data = [dict(x) for x in _DEFAULT_BOOKMARKS]
        try:
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass
        return data
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return [dict(x) for x in _DEFAULT_BOOKMARKS]
    if not isinstance(raw, list):
        return [dict(x) for x in _DEFAULT_BOOKMARKS]
    out: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        url = item.get("url")
        if not isinstance(url, str) or not url.strip():
            continue
        title = item.get("title")
        if not isinstance(title, str) or not title.strip():
            title = url.strip()
        out.append({"title": title.strip(), "url": url.strip()})
    if not out:
        return [dict(x) for x in _DEFAULT_BOOKMARKS]
    return out


def _save_bookmarks_to_disk(bookmarks: list[dict[str, str]]) -> None:
    try:
        _bookmarks_path().write_text(
            json.dumps(bookmarks, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass


# IDE 暗色主题（Darcula / IntelliJ IDEA + Cursor 取向）：整窗统一
_IDE_THEME_QSS = """
/* 基底：接近 Darcula #2B2B2B / Cursor #1e1e1e 之间 */
QMainWindow {
    background-color: #2B2B2B;
    color: #BBBBBB;
}
QWidget {
    background-color: #2B2B2B;
    color: #BBBBBB;
}
/* 地址栏区域略抬高，类似 IDE 工具条 */
QWidget#chromeBar {
    background-color: #313335;
    border-bottom: 1px solid #515658;
}
QLineEdit {
    background-color: #45494A;
    color: #A9B7C6;
    border: 1px solid #646668;
    border-radius: 3px;
    padding: 7px 10px;
    selection-background-color: #214283;
    selection-color: #FFFFFF;
}
QLineEdit:focus {
    border: 1px solid #589DF6;
}
QPushButton {
    background-color: #4C5052;
    color: #BBBBBB;
    border: 1px solid #5E6060;
    border-radius: 3px;
    padding: 6px 14px;
    min-height: 18px;
}
QPushButton:hover {
    background-color: #555B5E;
    border-color: #6B6F71;
}
QPushButton:pressed {
    background-color: #3D4245;
}
QPushButton:disabled {
    background-color: #3C3F41;
    color: #777777;
    border-color: #4C5052;
}
/* 标签：未选类似 IDEA 工具窗，选中与内容区连成一体 */
QTabWidget::pane {
    border: 1px solid #515658;
    border-top: 1px solid #515658;
    top: -1px;
    background-color: #1E1E1E;
}
QTabBar::tab {
    background-color: #3C3F41;
    color: #9E9E9E;
    padding: 9px 20px;
    margin-right: 2px;
    border: 1px solid #515658;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    min-width: 48px;
}
QTabBar::tab:selected {
    background-color: #1E1E1E;
    color: #D0D0D0;
    border-bottom-color: #1E1E1E;
    font-weight: normal;
}
QTabBar::tab:hover:!selected {
    background-color: #4E5254;
    color: #CCCCCC;
}
QTabBar::close-button {
    subcontrol-position: right;
    margin: 2px;
    padding: 2px;
    width: 14px;
    height: 14px;
    border-radius: 3px;
    background-color: transparent;
}
QTabBar::close-button:hover {
    background-color: #5A5D5E;
}
QTabBar::close-button:pressed {
    background-color: #747778;
}
QToolButton {
    background-color: #4C5052;
    color: #BBBBBB;
    border: 1px solid #5E6060;
    border-radius: 3px;
    padding: 4px;
}
QToolButton:hover {
    background-color: #555B5E;
}
/* 滚动条：细条 + 中性灰（部分内置控件） */
QScrollBar:vertical {
    background: #2B2B2B;
    width: 11px;
    margin: 0;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #5A5D5E;
    min-height: 32px;
    border-radius: 4px;
    margin: 2px;
}
QScrollBar::handle:vertical:hover {
    background: #6E7173;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
    subcontrol-origin: margin;
}
QScrollBar:horizontal {
    background: #2B2B2B;
    height: 11px;
    margin: 0;
}
QScrollBar::handle:horizontal {
    background: #5A5D5E;
    min-width: 32px;
    border-radius: 4px;
    margin: 2px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
/* 工具提示 */
QToolTip {
    background-color: #4B4D4D;
    color: #E0E0E0;
    border: 1px solid #646668;
    padding: 6px 8px;
}
/* 菜单（若后续扩展） */
QMenuBar {
    background-color: #313335;
    color: #BBBBBB;
    border-bottom: 1px solid #515658;
}
QMenuBar::item:selected {
    background-color: #4E5254;
}
QMenu {
    background-color: #3C3F41;
    color: #BBBBBB;
    border: 1px solid #515658;
}
QMenu::item:selected {
    background-color: #505050;
    color: #F0F0F0;
}
/* 不透明度滑块 */
QSlider::groove:horizontal {
    border: 1px solid #555555;
    height: 6px;
    background: #3c3c3c;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #888888;
    border: 1px solid #222222;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 4px;
}
QSlider::sub-page:horizontal {
    background: #666666;
    border-radius: 3px;
}
"""


# 页面：背景统一为 IDE 主色 #2B2B2B；正文灰白色；链接加粗斜体灰白色
_BROWSH_STYLE_CSS = """
/* 主色与正文色（与窗口 Darcula 区一致） */
:root {
  --hb-bg: #2B2B2B;
  --hb-text: #e8e8e8;
  --hb-link: #ececec;
  --hb-border: #555555;
}
html {
  color-scheme: dark !important;
  background: var(--hb-bg) !important;
  min-height: 100% !important;
  /* 整页灰度：压住内联样式/渐变/小标签等残留的证券红绿块（如主题库列表） */
  filter: grayscale(100%) contrast(1.06) brightness(1.03) !important;
}
body {
  font-family: "Cascadia Code", "Cascadia Mono", "JetBrains Mono", ui-monospace,
    SFMono-Regular, Consolas, "Liberation Mono", "Courier New", monospace !important;
  font-size: 14px !important;
  line-height: 1.55 !important;
  letter-spacing: 0.02em !important;
  font-feature-settings: "liga" 0 !important;
  background: var(--hb-bg) !important;
  color: var(--hb-text) !important;
  -webkit-font-smoothing: antialiased;
  padding: 12px 16px 24px !important;
  margin: 0 auto !important;
  max-width: 92rem !important;
}
/* 大面积容器与小标签：统一深灰底 + 灰白字（span/li 等常被用于涨跌幅色块） */
article, aside, div, footer, header, main, nav, section, figure, figcaption,
form, fieldset, dialog, details, summary,
span, mark, li, ul, ol, dt, dd, dl, address, cite, label,
h1, h2, h3, h4, h5, h6 {
  background-color: var(--hb-bg) !important;
  background-image: none !important;
  color: var(--hb-text) !important;
  border-color: var(--hb-border) !important;
}
h1, h2, h3, h4, h5, h6 {
  font-family: inherit !important;
  font-weight: 600 !important;
  background-color: var(--hb-bg) !important;
  color: var(--hb-text) !important;
  border-bottom: 1px solid #444444 !important;
  padding-bottom: 0.25em !important;
  margin-top: 1.35em !important;
  margin-bottom: 0.6em !important;
  line-height: 1.35 !important;
}
h1 { font-size: 1.45rem !important; }
h2 { font-size: 1.25rem !important; }
h3 { font-size: 1.1rem !important; border-bottom: none !important; }
p, li, dd, dt, td, th, span, label, caption, address {
  font-family: inherit !important;
  color: var(--hb-text) !important;
}
p { margin: 0.65em 0 !important; }
li::marker { color: #999999 !important; }
ul, ol { padding-left: 1.6em !important; }
em, i:not(a i) { color: var(--hb-text) !important; }
strong, b:not(a b) { color: var(--hb-text) !important; }
/* 链接：加粗 + 斜体 + 灰白色（覆盖普通正文样式） */
a,
a:link,
a:visited,
a:hover,
a:active {
  background-color: var(--hb-bg) !important;
  color: var(--hb-link) !important;
  font-weight: bold !important;
  font-style: italic !important;
  text-decoration: underline !important;
  text-underline-offset: 2px !important;
}
code, kbd, samp {
  font-family: inherit !important;
  background: var(--hb-bg) !important;
  color: var(--hb-text) !important;
  padding: 0.12em 0.45em !important;
  border-radius: 2px !important;
  border: 1px solid var(--hb-border) !important;
  font-size: 0.9em !important;
}
pre {
  font-family: inherit !important;
  background: var(--hb-bg) !important;
  color: var(--hb-text) !important;
  border: 1px solid var(--hb-border) !important;
  border-left: 4px solid #707070 !important;
  padding: 14px 16px !important;
  overflow-x: auto !important;
  border-radius: 2px !important;
  line-height: 1.5 !important;
  font-size: 13px !important;
}
pre code {
  background: transparent !important;
  border: none !important;
  padding: 0 !important;
  color: var(--hb-text) !important;
}
blockquote {
  border-left: 4px solid #666666 !important;
  margin: 1em 0 !important;
  padding: 0.6em 1em !important;
  background: var(--hb-bg) !important;
  color: var(--hb-text) !important;
}
table:not(.hidbrowser-icon-slot) {
  border-collapse: collapse !important;
  font-family: inherit !important;
  font-size: 13px !important;
  width: 100% !important;
  background: var(--hb-bg) !important;
}
table:not(.hidbrowser-icon-slot) th,
table:not(.hidbrowser-icon-slot) td {
  border: 1px solid #505050 !important;
  padding: 7px 11px !important;
  vertical-align: top !important;
  background: var(--hb-bg) !important;
  color: var(--hb-text) !important;
}
table:not(.hidbrowser-icon-slot) th {
  font-weight: 600 !important;
}
table.hidbrowser-icon-slot {
  display: inline-table !important;
  border-collapse: collapse !important;
  border: 1px solid #666666 !important;
  background: var(--hb-bg) !important;
  margin: 2px 4px !important;
  vertical-align: middle !important;
}
table.hidbrowser-icon-slot td {
  padding: 6px 10px !important;
  font-family: monospace !important;
  font-size: 12px !important;
  color: var(--hb-text) !important;
  background: var(--hb-bg) !important;
  border: none !important;
  text-align: center !important;
  line-height: 1 !important;
}
input, textarea, select {
  font-family: inherit !important;
  background: var(--hb-bg) !important;
  color: var(--hb-text) !important;
  border: 1px solid var(--hb-border) !important;
  border-radius: 2px !important;
  padding: 6px 10px !important;
}
button,
input[type="submit"],
input[type="button"],
input[type="reset"],
[role="button"] {
  font-family: inherit !important;
  background: var(--hb-bg) !important;
  color: var(--hb-text) !important;
  border: 2px solid var(--hb-border) !important;
  border-radius: 2px !important;
  padding: 8px 16px !important;
  box-shadow: none !important;
  font-weight: normal !important;
  font-style: normal !important;
}
button:hover,
input[type="submit"]:hover,
input[type="button"]:hover,
[role="button"]:hover {
  background: #3c3f41 !important;
  color: #f0f0f0 !important;
}
button:active,
input[type="submit"]:active,
input[type="button"]:active {
  background: #232323 !important;
}
/* 图表 / 可视化：彩色折线、柱状等统一转灰阶（canvas、svg 及常见库容器） */
canvas,
svg:not(table.hidbrowser-icon-slot svg),
object[type="image/svg+xml"] {
  filter: grayscale(100%) contrast(1.06) brightness(1.03) !important;
}
.highcharts-root,
.highcharts-container,
.highcharts-background,
[data-highcharts-chart],
.echarts-container,
[data-echarts],
.plotly-graph-div,
.plot-container,
[class*="chartjs"],
[class*="ChartContainer"],
[class*="recharts"],
svg[class*="apexcharts"],
svg[class*="visx"],
[class*="mp-plot"],
[class*="vega"],
[class*="chart"] svg,
[class*="Chart"] svg {
  filter: grayscale(100%) contrast(1.06) brightness(1.03) !important;
}
/* 嵌入的统计图 iframe 尽量灰度（跨域时效果因浏览器而异） */
iframe[title*="chart"], iframe[title*="Chart"],
iframe[src*="chart"], iframe[id*="chart"] {
  filter: grayscale(100%) contrast(1.06) !important;
}
img, picture, video {
  display: none !important;
  visibility: hidden !important;
}
* {
  box-shadow: none !important;
  text-shadow: none !important;
}
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: var(--hb-bg); }
::-webkit-scrollbar-thumb { background: #555555; border-radius: 5px; }
::-webkit-scrollbar-thumb:hover { background: #666666; }
"""


def _terminal_inject_script_source() -> str:
    css = json.dumps(_BROWSH_STYLE_CSS.strip())
    return (
        "(function(){var css="
        + css
        + ";function inject(){var o=document.getElementById('hidbrowser-browsh-theme');"
        "if(o)o.remove();var s=document.createElement('style');s.id='hidbrowser-browsh-theme';"
        "s.type='text/css';s.appendChild(document.createTextNode(css));"
        "(document.head||document.documentElement).appendChild(s);}inject();})();"
    )


def _icon_table_script_source() -> str:
    """隐藏图片/视频并插表格占位；MutationObserver 捕获 JS 后插入的媒体；canvas/svg 灰度。"""
    return r"""
(function () {
    function mk(ch) {
        var t = document.createElement("table");
        t.className = "hidbrowser-icon-slot";
        t.setAttribute("role", "presentation");
        var tr = document.createElement("tr");
        var td = document.createElement("td");
        td.appendChild(document.createTextNode(ch));
        tr.appendChild(td);
        t.appendChild(tr);
        return t;
    }
    function slot() {
        document.querySelectorAll("img:not([data-hidb-slot])").forEach(function (el) {
            el.setAttribute("data-hidb-slot", "1");
            el.style.cssText =
                "display:none!important;visibility:hidden!important;width:0!important;height:0!important;" +
                "opacity:0!important;margin:0!important;padding:0!important;border:0!important";
            if (!el.parentNode) return;
            try {
                el.parentNode.insertBefore(mk("\u25a1"), el);
            } catch (e) {}
        });
        document.querySelectorAll("picture:not([data-hidb-slot])").forEach(function (el) {
            el.setAttribute("data-hidb-slot", "1");
            el.style.cssText = "display:none!important";
            if (!el.parentNode) return;
            try {
                el.parentNode.insertBefore(mk("\u25a1"), el);
            } catch (e) {}
        });
        document.querySelectorAll("video:not([data-hidb-slot])").forEach(function (el) {
            el.setAttribute("data-hidb-slot", "1");
            el.style.cssText = "display:none!important";
            if (!el.parentNode) return;
            try {
                el.parentNode.insertBefore(mk("\u25b6"), el);
            } catch (e) {}
        });
    }
    function applyChartGrayscale(root) {
        if (!root || !root.querySelectorAll) return;
        var f = "grayscale(100%) contrast(1.06) brightness(1.03)";
        root.querySelectorAll("canvas").forEach(function (c) {
            if (c.getAttribute("data-hidb-gray") === "1") return;
            c.setAttribute("data-hidb-gray", "1");
            try {
                c.style.setProperty("filter", f, "important");
            } catch (e) {}
        });
        root.querySelectorAll("svg").forEach(function (s) {
            if (s.closest && s.closest("table.hidbrowser-icon-slot")) return;
            if (s.getAttribute("data-hidb-gray") === "1") return;
            s.setAttribute("data-hidb-gray", "1");
            try {
                s.style.setProperty("filter", f, "important");
            } catch (e) {}
        });
    }
    function sweep() {
        slot();
        applyChartGrayscale(document);
    }
    var debTimer = null;
    function debouncedSweep() {
        if (debTimer) clearTimeout(debTimer);
        debTimer = setTimeout(function () {
            sweep();
            debTimer = null;
        }, 80);
    }
    function startObserver() {
        try {
            var mo = new MutationObserver(function () {
                debouncedSweep();
            });
            mo.observe(document.documentElement, { childList: true, subtree: true });
        } catch (e) {}
        setInterval(function () {
            applyChartGrayscale(document);
        }, 2800);
    }
    function run() {
        sweep();
        startObserver();
    }
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", run);
    } else {
        run();
    }
})();
"""


def _normalize_input(text: str) -> QUrl:
    text = text.strip()
    if not text:
        return QUrl("about:blank")
    p = urlparse(text)
    if p.scheme in ("http", "https", "file", "qrc", "about"):
        return QUrl(text)
    if "." in text and " " not in text and not text.startswith("/"):
        return QUrl(f"https://{text}")
    return QUrl.fromUserInput(text)


def _apply_ide_dark_palette(app: QApplication) -> None:
    """与 Darcula / IDEA 深色主题对齐的调色板（Fusion）。"""
    app.setStyle("Fusion")
    pal = QPalette()
    # #2B2B2B 主背景
    pal.setColor(QPalette.ColorRole.Window, QColor(43, 43, 43))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(187, 187, 187))
    # 输入区 #45494A
    pal.setColor(QPalette.ColorRole.Base, QColor(69, 73, 74))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(60, 63, 65))
    pal.setColor(QPalette.ColorRole.Text, QColor(169, 183, 198))
    pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(128, 128, 128))
    pal.setColor(QPalette.ColorRole.Button, QColor(76, 80, 82))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(187, 187, 187))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(33, 66, 131))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(75, 77, 77))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor(224, 224, 224))
    app.setPalette(pal)


def _apply_native_dark_chrome(app: QApplication) -> None:
    """告知系统使用深色外壳（标题栏、部分控件），否则 Windows 标题栏仍为浅色。"""
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    except Exception:
        pass


def _windows_immersive_dark_titlebar(window: QMainWindow) -> None:
    """Windows 10 1809+ / 11：DWM 沉浸式深色标题栏（Qt 样式管不到的非客户区）。"""
    if sys.platform != "win32":
        return
    try:
        hwnd = int(window.winId())
        if hwnd == 0:
            return
        import ctypes

        value = ctypes.c_int(1)
        dwm = ctypes.windll.dwmapi
        # DWMWA_USE_IMMERSIVE_DARK_MODE：Win10 1903+ 为 19，Win11 SDK 常为 20
        for attr in (20, 19):
            hr = dwm.DwmSetWindowAttribute(
                ctypes.wintypes.HWND(hwnd),
                ctypes.c_uint(attr),
                ctypes.byref(value),
                ctypes.sizeof(value),
            )
            if hr == 0:
                break
    except Exception:
        pass


def _install_browsh_user_script(profile: QWebEngineProfile) -> None:
    src = _terminal_inject_script_source()
    for name, point in (
        ("hidbrowser-browsh-doccreate", QWebEngineScript.InjectionPoint.DocumentCreation),
        ("hidbrowser-browsh-docready", QWebEngineScript.InjectionPoint.DocumentReady),
    ):
        script = QWebEngineScript()
        script.setName(name)
        script.setSourceCode(src)
        script.setInjectionPoint(point)
        script.setRunsOnSubFrames(True)
        script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        profile.scripts().insert(script)

    icon_src = _icon_table_script_source()
    for name, point in (
        ("hidbrowser-icon-ready", QWebEngineScript.InjectionPoint.DocumentReady),
        ("hidbrowser-icon-deferred", QWebEngineScript.InjectionPoint.Deferred),
    ):
        script = QWebEngineScript()
        script.setName(name)
        script.setSourceCode(icon_src)
        script.setInjectionPoint(point)
        script.setRunsOnSubFrames(True)
        script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        profile.scripts().insert(script)


class BrowserPage(QWebEnginePage):
    def __init__(self, main: "MainWindow", profile: QWebEngineProfile) -> None:
        super().__init__(profile, main)
        self._main = main

    def createWindow(self, wtype: QWebEnginePage.WebWindowType) -> QWebEnginePage | None:
        return self._main.create_detached_page()


class MainWindow(QMainWindow):
    def __init__(self, initial_url: str | None = None) -> None:
        super().__init__()
        self.setWindowTitle("HidBrowser · IDE 暗色")
        self.resize(1180, 780)

        self._profile = QWebEngineProfile("hidbrowser")
        ua = self._profile.httpUserAgent()
        if "HidBrowser" not in ua:
            self._profile.setHttpUserAgent(f"{ua} HidBrowser/browsh-style")

        _install_browsh_user_script(self._profile)
        self._setup_settings()

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        chrome_bar = QWidget()
        chrome_bar.setObjectName("chromeBar")
        row = QHBoxLayout(chrome_bar)
        row.setContentsMargins(10, 8, 10, 8)
        row.setSpacing(10)
        self._url_edit = QLineEdit()
        self._url_edit.setPlaceholderText(
            "网址或关键词，Enter 打开 · Ctrl+L · Ctrl+T / Ctrl+W · 无图暗色阅读模式"
        )
        self._url_edit.returnPressed.connect(self._load_from_bar)
        row.addWidget(self._url_edit, 1)

        self._bookmarks_data = _load_bookmarks_from_disk()
        self._bookmark_menu = QMenu(self)
        self._bookmark_btn = QToolButton()
        self._bookmark_btn.setText("收藏夹")
        self._bookmark_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self._bookmark_btn.setMenu(self._bookmark_menu)
        self._bookmark_btn.setToolTip("书签列表 · 添加当前页")
        row.addWidget(self._bookmark_btn, 0)
        self._populate_bookmarks_menu()

        opacity_box = QWidget()
        opacity_row = QHBoxLayout(opacity_box)
        opacity_row.setContentsMargins(0, 0, 0, 0)
        opacity_row.setSpacing(6)
        opacity_row.addWidget(QLabel("不透明"))
        self._opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self._opacity_slider.setRange(0, 100)
        self._opacity_slider.setFixedWidth(130)
        self._opacity_slider.setToolTip(
            "窗口不透明度：0 全透明，100 完全不透明（部分显卡/Web 页合成可能略有差异）"
        )
        self._opacity_value_label = QLabel("30%")
        self._opacity_value_label.setMinimumWidth(40)
        self._opacity_slider.valueChanged.connect(self._on_window_opacity_changed)
        self._opacity_slider.setValue(30)
        opacity_row.addWidget(self._opacity_slider)
        opacity_row.addWidget(self._opacity_value_label)
        row.addWidget(opacity_box, 0)

        go = QPushButton("打开")
        go.setFixedWidth(56)
        go.clicked.connect(self._load_from_bar)
        row.addWidget(go)
        layout.addWidget(chrome_bar)

        self._tabs = QTabWidget()
        self._tabs.setDocumentMode(True)
        self._tabs.setTabsClosable(True)
        self._tabs.setMovable(True)
        self._tabs.tabCloseRequested.connect(self._on_tab_close)
        self._tabs.currentChanged.connect(self._sync_bar_from_tab)
        layout.addWidget(self._tabs)

        QShortcut("Ctrl+T", self, activated=self._new_tab_blank)
        QShortcut("Ctrl+W", self, activated=self._close_current_tab)
        QShortcut("Ctrl+L", self, activated=self._url_edit.setFocus)
        QShortcut("Ctrl+R", self, activated=self._reload)
        QShortcut("Alt+Left", self, activated=self._back)
        QShortcut("Alt+Right", self, activated=self._forward)
        QShortcut("Escape", self, activated=self._stop)

        if initial_url and initial_url.strip():
            self._add_tab(_normalize_input(initial_url), make_current=True)
            self._url_edit.setText(initial_url.strip())
        else:
            self._add_tab(QUrl("about:blank"), make_current=True)

        self._native_dark_title_done = False

    def _populate_bookmarks_menu(self) -> None:
        self._bookmark_menu.clear()
        for b in self._bookmarks_data:
            title = (b.get("title") or b["url"])[:80]
            url = b["url"]
            act = QAction(title, self)
            act.triggered.connect(lambda *_, u=url: self._open_bookmark(u))
            self._bookmark_menu.addAction(act)
        self._bookmark_menu.addSeparator()
        add_act = QAction("添加当前页到收藏夹", self)
        add_act.triggered.connect(self._add_current_page_bookmark)
        self._bookmark_menu.addAction(add_act)

    def _open_bookmark(self, url: str) -> None:
        view = self._current_view()
        if view is None:
            return
        view.load(QUrl(url))

    def _add_current_page_bookmark(self) -> None:
        view = self._current_view()
        if view is None:
            return
        u = view.url().toString()
        if not u or u in ("about:blank",):
            return
        for b in self._bookmarks_data:
            if b["url"] == u:
                return
        idx = self._tabs.currentIndex()
        title = self._tabs.tabText(idx) if idx >= 0 else u
        title = (title or u)[:120]
        self._bookmarks_data.append({"title": title.strip() or u, "url": u})
        _save_bookmarks_to_disk(self._bookmarks_data)
        self._populate_bookmarks_menu()

    def _on_window_opacity_changed(self, value: int) -> None:
        """0–100：不透明度，映射为 Qt 窗口 0.0–1.0。"""
        self._opacity_value_label.setText(f"{value}%")
        self.setWindowOpacity(max(0.0, min(1.0, value / 100.0)))

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        # 原生 HWND 需在首次显示后才稳定；仅应用一次
        if self._native_dark_title_done:
            return
        self._native_dark_title_done = True
        _windows_immersive_dark_titlebar(self)

    def _setup_settings(self) -> None:
        s = self._profile.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.PdfViewerEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        # 不加载图片（与脚本里隐藏 img 双保险）
        s.setAttribute(QWebEngineSettings.WebAttribute.AutoLoadImages, False)
        # 关闭 Chromium 强制深色，避免引擎再叠加彩色主题滤镜
        s.setAttribute(QWebEngineSettings.WebAttribute.ForceDarkMode, False)

    def create_detached_page(self) -> QWebEnginePage:
        view = QWebEngineView(self)
        page = BrowserPage(self, self._profile)
        view.setPage(page)
        view.setStyleSheet("QWebEngineView { background-color: #2B2B2B; border: none; }")
        self._wire_view(view)
        idx = self._tabs.addTab(view, "新标签")
        self._tabs.setCurrentIndex(idx)
        return page

    def _wire_view(self, view: QWebEngineView) -> None:
        view.titleChanged.connect(lambda t, v=view: self._on_title(v, t))
        view.urlChanged.connect(lambda u, v=view: self._on_url_for_bar(v, u))
        view.loadFinished.connect(lambda ok, v=view: self._on_loaded(v, ok))

    def _add_tab(self, url: QUrl, *, make_current: bool) -> QWebEngineView:
        view = QWebEngineView(self)
        page = BrowserPage(self, self._profile)
        view.setPage(page)
        view.setStyleSheet("QWebEngineView { background-color: #2B2B2B; border: none; }")
        self._wire_view(view)
        title = "加载中…" if url.toString() not in ("about:blank", "") else "新标签"
        idx = self._tabs.addTab(view, title)
        if make_current:
            self._tabs.setCurrentIndex(idx)
        if url.isValid() and url.toString() not in ("about:blank",):
            view.load(url)
        return view

    def _new_tab_blank(self) -> None:
        self._add_tab(QUrl("about:blank"), make_current=True)
        self._url_edit.clear()

    def _close_current_tab(self) -> None:
        idx = self._tabs.currentIndex()
        if self._tabs.count() <= 1:
            view = self._tabs.currentWidget()
            if isinstance(view, QWebEngineView):
                view.load(QUrl("about:blank"))
            return
        self._tabs.removeTab(idx)

    def _on_tab_close(self, index: int) -> None:
        if self._tabs.count() <= 1:
            w = self._tabs.widget(index)
            if isinstance(w, QWebEngineView):
                w.load(QUrl("about:blank"))
            return
        self._tabs.removeTab(index)

    def _load_from_bar(self) -> None:
        view = self._tabs.currentWidget()
        if not isinstance(view, QWebEngineView):
            return
        url = _normalize_input(self._url_edit.text())
        if url.isValid():
            view.load(url)

    def _reload(self) -> None:
        view = self._tabs.currentWidget()
        if isinstance(view, QWebEngineView):
            view.reload()

    def _back(self) -> None:
        view = self._tabs.currentWidget()
        if isinstance(view, QWebEngineView) and view.history().canGoBack():
            view.back()

    def _forward(self) -> None:
        view = self._tabs.currentWidget()
        if isinstance(view, QWebEngineView) and view.history().canGoForward():
            view.forward()

    def _stop(self) -> None:
        view = self._tabs.currentWidget()
        if isinstance(view, QWebEngineView):
            view.stop()

    def _current_view(self) -> QWebEngineView | None:
        w = self._tabs.currentWidget()
        return w if isinstance(w, QWebEngineView) else None

    def _sync_bar_from_tab(self) -> None:
        view = self._current_view()
        if view is not None:
            self._url_edit.setText(view.url().toString())

    def _on_title(self, view: QWebEngineView, title: str) -> None:
        idx = self._tabs.indexOf(view)
        if idx >= 0:
            self._tabs.setTabText(idx, (title or "页面")[:32])

    def _on_url_for_bar(self, view: QWebEngineView, url: QUrl) -> None:
        if view is self._current_view():
            self._url_edit.setText(url.toString())

    def _on_loaded(self, view: QWebEngineView, ok: bool) -> None:
        if not ok:
            idx = self._tabs.indexOf(view)
            if idx >= 0:
                self._tabs.setTabText(idx, "加载失败")


def run_browser(*, initial_url: str | None = None) -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("HidBrowser")
    app.setOrganizationName("HidBrowser")
    _apply_ide_dark_palette(app)
    _apply_native_dark_chrome(app)
    app.setStyleSheet(_IDE_THEME_QSS)

    win = MainWindow(initial_url=initial_url)
    win.show()

    return app.exec()
