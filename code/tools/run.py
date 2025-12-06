"""
run.py
automatically run the route
"""

PACE_CORRECTION = 8.0 / 5.0


def bd09Towgs84(position):
    """修正坐标误差：百度取点使用 BD-09，iOS 使用 WGS-84"""
    import math

    wgs_p = {}

    x_pi = 3.14159265358979324 * 3000.0 / 180.0
    pi = 3.141592653589793238462643383
    a = 6378245.0
    ee = 0.00669342162296594323

    def transform_lat(x, y):
        ret = (
            -100.0
            + 2.0 * x
            + 3.0 * y
            + 0.2 * y * y
            + 0.1 * x * y
            + 0.2 * math.sqrt(abs(x))
        )
        ret += (20.0 * math.sin(6.0 * x * pi) + 20.0 * math.sin(2.0 * x * pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(y * pi) + 40.0 * math.sin(y / 3.0 * pi)) * 2.0 / 3.0
        ret += (160.0 * math.sin(y / 12.0 * pi) + 320 * math.sin(y * pi / 30.0)) * 2.0 / 3.0
        return ret

    def transform_lon(x, y):
        ret = (
            300.0
            + x
            + 2.0 * y
            + 0.1 * x * x
            + 0.1 * x * y
            + 0.1 * math.sqrt(abs(x))
        )
        ret += (20.0 * math.sin(6.0 * x * pi) + 20.0 * math.sin(2.0 * x * pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(x * pi) + 40.0 * math.sin(x / 3.0 * pi)) * 2.0 / 3.0
        ret += (150.0 * math.sin(x / 12.0 * pi) + 300.0 * math.sin(x / 30.0 * pi)) * 2.0 / 3.0
        return ret

    x = position["lng"] - 0.0065
    y = position["lat"] - 0.006
    z = math.sqrt(x * x + y * y) - 0.00002 * math.sin(y * x_pi)
    theta = math.atan2(y, x) - 0.000003 * math.cos(x * x_pi)

    gcj_lng = z * math.cos(theta)
    gcj_lat = z * math.sin(theta)

    d_lat = transform_lat(gcj_lng - 105.0, gcj_lat - 35.0)
    d_lng = transform_lon(gcj_lng - 105.0, gcj_lat - 35.0)

    rad_lat = gcj_lat / 180.0 * pi
    magic = math.sin(rad_lat)
    magic = 1 - ee * magic * magic
    sqrt_magic = math.sqrt(magic)

    d_lng = (d_lng * 180.0) / (a / sqrt_magic * math.cos(rad_lat) * pi)
    d_lat = (d_lat * 180.0) / (a * (1 - ee) / (magic * sqrt_magic) * pi)

    wgs_p["lat"] = gcj_lat * 2 - gcj_lat - d_lat
    wgs_p["lng"] = gcj_lng * 2 - gcj_lng - d_lng
    return wgs_p


def geodistance(p1, p2):
    """get the distance according to the latitude and longitude"""
    from geopy.distance import geodesic

    return geodesic((p1["lat"], p1["lng"]), (p2["lat"], p2["lng"])).m


def smooth(start, end, i):
    import math

    i = (i - start) / (end - start) * math.pi
    return math.sin(i) ** 2


def randLoc(loc: list, d=0.000025, n=5):
    import random
    import time
    import math

    result = []
    for i in loc:
        result.append(i.copy())

    center = {"lat": 0, "lng": 0}
    for i in result:
        center["lat"] += i["lat"]
        center["lng"] += i["lng"]
    center["lat"] /= len(result)
    center["lng"] /= len(result)

    random.seed(time.time())
    for i in range(n):
        start = int(i * len(result) / n)
        end = int((i + 1) * len(result) / n)
        offset = (2 * random.random() - 1) * d
        for j in range(start, end):
            distance = math.sqrt(
                (result[j]["lat"] - center["lat"]) ** 2 + (result[j]["lng"] - center["lng"]) ** 2
            )
            if distance == 0:
                continue
            result[j]["lat"] += (
                (result[j]["lat"] - center["lat"]) / distance * offset * smooth(start, end, j)
            )
            result[j]["lng"] += (
                (result[j]["lng"] - center["lng"]) / distance * offset * smooth(start, end, j)
            )

    start = int(i * len(result) / n)
    end = len(result)
    offset = (2 * random.random() - 1) * d
    for j in range(start, end):
        distance = math.sqrt(
            (result[j]["lat"] - center["lat"]) ** 2 + (result[j]["lng"] - center["lng"]) ** 2
        )
        if distance == 0:
            continue
        result[j]["lat"] += (result[j]["lat"] - center["lat"]) / distance * offset * smooth(start, end, j)
        result[j]["lng"] += (result[j]["lng"] - center["lng"]) / distance * offset * smooth(start, end, j)

    return result


def fixLockT(loc: list, v, dt):
    fixedLoc = []
    t = 0.0
    T = []
    T.append(geodistance(loc[1], loc[0]) / v)
    a = loc[0].copy()
    b = loc[1].copy()
    j = 0
    while t < T[0]:
        steps = max(1, int(T[0] / dt))
        xa = a["lat"] + j * (b["lat"] - a["lat"]) / steps
        xb = a["lng"] + j * (b["lng"] - a["lng"]) / steps
        fixedLoc.append({"lat": xa, "lng": xb})
        j += 1
        t += dt

    for i in range(1, len(loc)):
        T.append(geodistance(loc[(i + 1) % len(loc)], loc[i]) / v + T[-1])
        a = loc[i].copy()
        b = loc[(i + 1) % len(loc)].copy()
        j = 0
        while t < T[i]:
            steps = max(1, int((T[i] - T[i - 1]) / dt))
            xa = a["lat"] + j * (b["lat"] - a["lat"]) / steps
            xb = a["lng"] + j * (b["lng"] - a["lng"]) / steps
            fixedLoc.append({"lat": xa, "lng": xb})
            j += 1
            t += dt
    return fixedLoc


def run1(
    loc: list,
    v,
    dt=0.2,
    speed_min_factor=0.85,
    speed_max_factor=1.15,
    print_interval=5.0,
    log=None,
    stop_event=None,
):
    """
    阳间变速 + 配速校正
    loc: 路径点（百度坐标）
    v:   配置中的基准速度（m/s），比如 3.3 ≈ 5 分配
    dt:  用来生成插值点的基准时间步长
    speed_min_factor / speed_max_factor:
         当前速度限制在 [v * PACE_CORRECTION * speed_min_factor,
                       v * PACE_CORRECTION * speed_max_factor]
    print_interval: 每隔多久打印一次当前速度
    """
    import time
    import random
    import tools.utils as utils

    log = log or print

    v_base = v * PACE_CORRECTION
    fixedLoc = fixLockT(loc, v_base, dt)

    nList = (5, 6, 7, 8, 9)
    n = nList[random.randint(0, len(nList) - 1)]
    fixedLoc = randLoc(fixedLoc, n=n)

    wgsLoc = [bd09Towgs84(p) for p in fixedLoc]
    if not wgsLoc:
        return

    min_v = v_base * speed_min_factor
    max_v = v_base * speed_max_factor
    if min_v <= 0:
        min_v = 0.5
    if max_v <= min_v:
        max_v = min_v + 0.5

    cur_v = v_base

    utils.setLoc(wgsLoc[0])
    prev_wgs = wgsLoc[0]
    last_print_time = time.time()

    for idx in range(1, len(wgsLoc)):
        if stop_event and stop_event.is_set():
            return
        point = wgsLoc[idx]

        delta_factor = random.uniform(-0.03, 0.03)
        cur_v *= 1.0 + delta_factor
        if cur_v < min_v:
            cur_v = min_v
        elif cur_v > max_v:
            cur_v = max_v

        step_dist = geodistance(prev_wgs, point)
        if cur_v <= 0:
            cur_v = v_base
        step_dt = step_dist / cur_v if cur_v > 0 else dt

        if step_dt < 0.05:
            step_dt = 0.05
        elif step_dt > 1.0:
            step_dt = 1.0

        now = time.time()
        if now - last_print_time >= print_interval:
            kmh = cur_v * 3.6
            pace_sec_per_km = 1000.0 / cur_v
            pace_min = int(pace_sec_per_km // 60)
            pace_sec = int(pace_sec_per_km % 60)
            log(
                f"当前速度约 {cur_v:.2f} m/s "
                f"({kmh:.2f} km/h)，配速约 {pace_min}:{pace_sec:02d} 分/公里"
            )
            last_print_time = now

        utils.setLoc(point)
        time.sleep(step_dt)
        prev_wgs = point


def run(loc: list, v, d=15, log=None, stop_event=None):
    """
    总控：每圈在目标配速附近小幅波动
    v: 配置里的基准速度（m/s），建议按照目标配速来设置
    PACE_CORRECTION 已在 run1 里做了校正，这里只做轻微圈间波动。
    """
    import random
    import time

    log = log or print

    random.seed(time.time())

    lap_min_factor = 0.95
    lap_max_factor = 1.05

    while True:
        if stop_event and stop_event.is_set():
            break
        lap_factor = random.uniform(lap_min_factor, lap_max_factor)
        lap_v = v * lap_factor
        log(f"本圈基准速度约 {lap_v:.2f} m/s（配置基准 {v:.2f} m/s）")
        run1(loc, lap_v, log=log, stop_event=stop_event)
        if stop_event and stop_event.is_set():
            break
        log("跑完一圈了")
