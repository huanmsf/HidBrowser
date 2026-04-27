"""通过子进程调用 [Browsh](https://www.brow.sh/)：终端内渲染、Firefox headless + 完整网页能力。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys


_INSTALL_HINT = """未找到 browsh 可执行文件。

请先安装 Browsh，并确保终端能直接运行 browsh；
或设置环境变量 BROWSH_BINARY（或 HIDBROWSER_BROWSH）为 browsh/browsh.exe 的完整路径。

说明与下载：https://www.brow.sh/

提示：Browsh 依赖本机已安装的 Mozilla Firefox。"""


def resolve_browsh_exe() -> str | None:
    """解析 browsh 路径：环境变量优先，再在 PATH 中查找。"""
    override = os.environ.get("BROWSH_BINARY") or os.environ.get("HIDBROWSER_BROWSH")
    if override:
        cleaned = override.strip().strip('"')
        if os.path.isfile(cleaned):
            return cleaned
        found = shutil.which(cleaned)
        if found:
            return found
    return shutil.which("browsh")


def run_browsh(initial_url: str | None = None) -> int:
    exe = resolve_browsh_exe()
    if not exe:
        print(_INSTALL_HINT, file=sys.stderr)
        return 127

    cmd: list[str] = [exe]
    if initial_url and initial_url.strip():
        cmd.append(initial_url.strip())

    try:
        return int(subprocess.call(cmd))
    except OSError as e:
        print(f"无法启动 browsh: {e}", file=sys.stderr)
        return 126
