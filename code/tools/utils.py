"""
utils.py
"""

# execute a command and return the output
def cmd(i_cmd, getoutp=True, libimobiledevice=True):
    from main import seperator
    from main import libimobiledeviceDir
    from main import OS, env
    import subprocess
    if libimobiledevice:
        if isinstance(i_cmd, str):
            i_cmd = seperator.join([libimobiledeviceDir, i_cmd])
        else:
            i_cmd[0] = seperator.join([libimobiledeviceDir, i_cmd[0]])
    if getoutp:
        return (
            subprocess.Popen(
                i_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env[OS]
            )
            .stdout.read()
            .decode("utf-8")
        )
    else:
        subprocess.run(i_cmd, env=env[OS])


# get the OS
def getOS():
    import sys

    OS = sys.platform
    if -1 != OS.find("win32"):
        return "win"
    elif -1 != OS.find("darwin"):
        return "darwin"
    else:
        return "linux"


# pair the device
def pair(prompt_fn=None) -> int:
    """
    Return:
      0  paired
      1  no device found
     -1  unknown error
    """
    prompt = prompt_fn or (lambda msg: input(msg))

    resp = cmd(["idevicepair", "pair"])
    if -1 != resp.find("SUCCESS"):
        return 0
    if -1 != resp.find("No device found"):
        return 1
    if -1 != resp.find("passcode"):
        while -1 != resp.find("passcode"):
            prompt("请在设备上输入解锁密码后点击继续")
            resp = cmd(["idevicepair", "pair"])
        if -1 != resp.find("SUCCESS"):
            return 0
    if -1 != resp.find("trust"):
        while -1 != resp.find("trust"):
            prompt("请在设备上点击“信任此电脑”后继续")
            resp = cmd(["idevicepair", "pair"])
        if -1 != resp.find("SUCCESS"):
            return 0
        else:
            return -1
    else:
        return -1


def getDeviceInfo():
    import re

    info = cmd("ideviceinfo")
    deviceName = re.search(r"DeviceName: (.+)\n", info).group(1).strip()
    version = re.search(r"ProductVersion: (.+)\n", info).group(1).strip()
    return deviceName, version


def setLoc(loc):
    cmd(["idevicesetlocation", "--", str(loc["lat"]), str(loc["lng"])], False)


def resetLoc():
    cmd(["idevicesetlocation", "reset"], False)


ES_CONTINUOUS = 0x80000000
ES_DISPLAY_REQUIRED = 0x00000002


def setDisplayRequired():
    import ctypes

    ctypes.windll.kernel32.SetThreadExecutionState(
        ES_CONTINUOUS | ES_DISPLAY_REQUIRED
    )


def resetDisplayRequired():
    import ctypes

    ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
