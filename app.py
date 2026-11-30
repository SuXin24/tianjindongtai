# -*- coding: utf-8 -*-
"""天津动态 · 独立窗口启动器"""

import os
import sys

import webview

HERE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(HERE, "index.html")


def main():
    if not os.path.exists(INDEX):
        import subprocess
        subprocess.run([sys.executable, os.path.join(HERE, "build_ui.py")],
                       cwd=HERE, timeout=120)
    webview.create_window(
        "天津动态",
        url="file:///" + INDEX.replace("\\", "/"),
        width=1180,
        height=900,
        min_size=(900, 600),
        text_select=True,
    )
    webview.start()


if __name__ == "__main__":
    main()
