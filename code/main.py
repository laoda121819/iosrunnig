#!/usr/bin/env python3
"""
main.py
UI-first entrypoint
"""

import sys
from pathlib import Path
import tools.utils as utils
from tools.config import config
from tools.paths import BASE_DIR

# ensure logs go next to the executable/script
log_dir = Path(BASE_DIR) / "log"
log_dir.mkdir(exist_ok=True)
sys.stderr = open(log_dir / "error.log", "w", encoding="utf-8")  # redirect error message


OS = utils.getOS()  # get the OS, possible values: win, darwin, linux
seperator = {"win": "\\", "darwin": "/", "linux": "/"}[OS]  # path separator
libimobiledeviceDir = str(Path(config.libimobiledeviceDir) / OS)  # path to libimobiledevice
v = config.v  # simulate speed, unit: m/s
env = {  # environment variables for library
    "win": None,
    "darwin": {"DYLD_LIBRARY_PATH": str(Path(libimobiledeviceDir))},
    "linux": {"LD_LIBRARY_PATH": str(Path(libimobiledeviceDir))},
}

# make sure project root is on sys.path for ui package
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# ensure imports of `main` resolve to this module when executed as __main__
sys.modules["main"] = sys.modules[__name__]


def run_cli():
    """Legacy CLI entry; keeps behaviour for headless use."""
    import tools.run as run
    from tools.initialize import connect, init

    connect()
    loc = init()
    print("路线信息读取成功")

    if OS == "win":
        utils.setDisplayRequired()
    print("已开始模拟跑步 速度大约为{} m/s".format(str(v)))
    print("会无限绕圈，要停可以按Ctrl+C")
    print("请勿直接关闭窗口，否则无法还原正常定位")

    try:
        run.run(loc, v)
    finally:
        utils.resetLoc()
        if OS == "win":
            utils.resetDisplayRequired()
        print("现在你可以关闭当前窗口或终端了")


def main():
    if "--cli" in sys.argv:
        run_cli()
        return

    try:
        from ui.ui import launch_ui
    except Exception:
        run_cli()
        return
    launch_ui()


if __name__ == "__main__":
    main()
