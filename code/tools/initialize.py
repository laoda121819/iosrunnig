import tools.utils as utils


# connect to the device and mount DevelopDiskImage
def connect(prompt_fn=None, log_fn=None) -> int:
    import os
    import sys
    from main import seperator
    from main import OS
    from tools.config import config

    prompt = prompt_fn or (lambda msg: input(msg))
    log = log_fn or print

    if OS != "win":
        os.system("chmod -R +rx " + config.libimobiledeviceDir)
        if OS == "linux":
            path = os.environ["PATH"].split(":")
            check = False
            for i in path:
                if os.path.exists("{}/{}".format(i, "usbmuxd")):
                    check = True
            if not check:
                log("你没有安装 usbmuxd，请按 README 操作后再试")
                prompt("按回车退出")
                return -1
        else:
            quarantine = not -1 == utils.cmd(
                ["xattr", "libimobiledevice/darwin/ideviceinfo"], libimobiledevice=False
            ).find("quarantine")
            if quarantine:
                os.system("sudo xattr -d -r com.apple.quarantine .")

    prompt("请解锁手机或 iPad 后点击继续")
    status = utils.pair(prompt_fn=prompt)
    while status == 1:
        log("无设备连接。Windows 需要安装 iTunes；可尝试解锁设备并重新插拔数据线。")
        prompt("确认设备已连接后点击继续")
        status = utils.pair(prompt_fn=prompt)
    if -1 == status:
        log("遇到了未知的问题")
        prompt("按回车退出")
        return -1

    deviceName, version = utils.getDeviceInfo()
    log("已连接到 {}".format(deviceName))
    log("系统版本：{}".format(version))

    if int(version.split(".")[0]) >= 16:
        developerMode = -1 == utils.cmd(["idevicedevmodectl", "list"]).find("disable")
        if not developerMode:
            utils.cmd(["idevicedevmodectl", "reveal"], False)
            log("请在系统设置-隐私与安全-开发者模式中打开开发者模式")
            log("可能需要按要求重启设备后再重新打开本程序")
            prompt("请开启开发者模式后重新启动程序")
            return -1

    image_root = config.imageDir
    imageStatus = os.path.exists(
        "{}/{}/DeveloperDiskImage.dmg".format(image_root, version)
    ) and os.path.exists(
        "{}/{}/DeveloperDiskImage.dmg.signature".format(image_root, version)
    )
    if not imageStatus:
        version = ".".join(version.split(".")[0:2])
        imageStatus = os.path.exists(
            "{}/{}/DeveloperDiskImage.dmg".format(image_root, version)
        ) and os.path.exists(
            "{}/{}/DeveloperDiskImage.dmg.signature".format(image_root, version)
        )

    if not imageStatus:
        log("没有在 {} 下找到 {} 版本的开发者镜像".format(image_root, version))
        prompt("请补全镜像文件后重试")
        return -1

    imageCMD = [
        "ideviceimagemounter",
        "{}{}{}{}DeveloperDiskImage.dmg".format(image_root, seperator, version, seperator),
        "{}{}{}{}DeveloperDiskImage.dmg.signature".format(
            image_root, seperator, version, seperator
        ),
    ]
    if -1 != utils.cmd(imageCMD).find("-3"):
        log("开发者镜像签名验证失败，请重新下载对应版本的镜像后重试")
        prompt("准备好新的镜像后重启程序")
        return -1
    return 0


# read route information
def init():
    import tools.parseRoute as parseRoute
    from tools.config import config

    with open(config.routeConfig, encoding="utf-8") as myFile:
        loc = parseRoute.split(myFile.read())
    return loc
