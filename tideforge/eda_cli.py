"""嘉立创 EDA 专业版 CLI 封装（subprocess → JSON envelope）。

约定（来自 easyeda-cli-skill 实测）：
- 用检测到的绝对路径，不假设 PATH
- 每个响应先查 ok；invoke 的 ok 只代表代码跑过，还要看 value
- Source 写后必须等屏障；导出逐文件调用
"""
from __future__ import annotations
import json
import subprocess
import shutil
import sys
from pathlib import Path

TIMEOUT = 120


def detect() -> dict:
    """定位客户端可执行文件（跨平台，只读）。"""
    home = Path.home()
    cands = []
    if sys.platform == "darwin":
        cands += ["/Applications/嘉立创EDA(专业版).app/Contents/MacOS/LCEDA-Pro",
                  "/Applications/EasyEDA Pro.app/Contents/MacOS/EasyEDA-Pro"]
    elif sys.platform.startswith("win"):
        cands += ["lceda-pro.exe", "easyeda-pro.exe"]
    else:
        cands += ["lceda-pro", "easyeda-pro"]
    for c in cands:
        p = shutil.which(c) or (c if Path(c).exists() else None)
        if p:
            return {"executable": p}
    raise RuntimeError("未找到嘉立创 EDA 专业版桌面端（≥4.1.118），请先安装")


class EdaCli:
    def __init__(self, executable: str | None = None):
        self.exe = executable or detect()["executable"]
        self.session: str | None = None

    def _run(self, args: list[str], timeout: int = TIMEOUT) -> dict:
        r = subprocess.run([self.exe, *args], capture_output=True, text=True, timeout=timeout)
        out = r.stdout.strip()
        # 取最后一个 JSON 行（Fontconfig 警告可能前置）
        for line in reversed(out.splitlines()):
            line = line.strip()
            if line.startswith("{"):
                return json.loads(line)
        raise RuntimeError(f"no json output: {out[:200]} {r.stderr[:200]}")

    def open(self, path: str, headless: bool = True) -> str:
        j = self._run(["open", "--path", path, "--headless", "true" if headless else "false"])
        assert j["ok"], j
        self.session = j["value"]["sessionId"]
        return self.session

    def open_bare(self, headless: bool = True, mode: str = "offline") -> str:
        args = ["open", "--headless", "true" if headless else "false"]
        if mode:
            args += ["--mode", mode]
        j = self._run(args)
        assert j["ok"], j
        self.session = j["value"]["sessionId"]
        return self.session

    def invoke(self, code: str, args: dict | None = None, timeout: int = 300) -> object:
        a = ["invoke", "--session", self.session, "--code", code, "--timeout", str(timeout * 1000)]
        if args is not None:
            a += ["--args", json.dumps(args, ensure_ascii=False)]
        j = self._run(a, timeout=timeout + 30)
        if not j["ok"]:
            raise RuntimeError(json.dumps(j["error"], ensure_ascii=False))
        return j["value"]

    def close(self):
        if self.session:
            try:
                self._run(["session", "close", "--session", self.session, "--destroy"])
            finally:
                self.session = None