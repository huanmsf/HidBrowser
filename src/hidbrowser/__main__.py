"""Entry point: python -m hidbrowser"""

from __future__ import annotations

import argparse
import sys


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "HidBrowser — 默认使用 Qt WebEngine 窗口；可选 --browsh 调用终端里的 Browsh"
        )
    )
    parser.add_argument(
        "url",
        nargs="?",
        default=None,
        help="启动时打开的网址（两种模式均支持）",
    )
    parser.add_argument(
        "--browsh",
        action="store_true",
        help="使用 Browsh（需在系统 PATH 或环境变量 BROWSH_BINARY 中可用）",
    )
    args = parser.parse_args()

    if args.browsh:
        from hidbrowser.browsh import run_browsh

        return run_browsh(initial_url=args.url)

    try:
        from hidbrowser.webapp import run_browser
    except ImportError as e:
        print(
            "无法加载 Qt WebEngine，请安装 PySide6：\n"
            "  pip install PySide6\n"
            f"详情: {e}",
            file=sys.stderr,
        )
        return 1

    return run_browser(initial_url=args.url)


if __name__ == "__main__":
    sys.exit(main())
