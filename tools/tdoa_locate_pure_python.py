#!/usr/bin/env python3
"""多站无源 TDOA 交叉定位 · 纯 Python 实现（零依赖）

与 UCNLNav Rust 库的 tdoa_locate_2d 算法思路一致：
用 Nelder-Mead 单纯形法最小化 TDOA 残差，反解辐射源位置。
可直接运行，不需要 numpy/scipy/编译器。

用法: python tdoa_locate_pure_python.py
"""

import math

EARTH_R = 6_371_000.0  # 地球平均半径（米）
VELOCITY = 299_792_458.0  # 电磁波传播速度 m/s（无源 FM/广播照射源场景）


def haversine(lat1_deg, lon1_deg, lat2_deg, lon2_deg):
    """两经纬点间大圆距离（米）"""
    p1, p2 = math.radians(lat1_deg), math.radians(lat2_deg)
    dp = p2 - p1
    dl = math.radians(lon2_deg - lon1_deg)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(a))


def slant_range(sta_lat, sta_lon, sta_z, tgt_lat, tgt_lon, tgt_z):
    """站到目标的斜距（米）：水平大圆距离 + 高度差"""
    d = haversine(sta_lat, sta_lon, tgt_lat, tgt_lon)
    return math.sqrt(d * d + (sta_z - tgt_z) ** 2)


def make_bases(stations, true_target, velocity=VELOCITY):
    """由真实目标位置生成各站的到达时间（模拟被动监听）"""
    bases = []
    for lat, lon, z in stations:
        r = slant_range(lat, lon, z, *true_target)
        bases.append((lat, lon, z, r / velocity))
    return bases


def tdoa_residual(x, y, bases, target_z, velocity=VELOCITY):
    """TDOA 残差：各站对之间『测得时差』与『假设位置推算时差』之差的平方和"""
    total = 0.0
    n = len(bases)
    for i in range(n):
        for j in range(i + 1, n):
            lat_i, lon_i, z_i, toa_i = bases[i]
            lat_j, lon_j, z_j, toa_j = bases[j]
            measured = (toa_i - toa_j) * velocity
            r_i = math.sqrt((x - lat_i) ** 2 + (y - lon_i) ** 2) if False else \
                haversine(x, y, lat_i, lon_i) + (target_z - z_i) ** 2 / (2 * EARTH_R)
            r_j = haversine(x, y, lat_j, lon_j) + (target_z - z_j) ** 2 / (2 * EARTH_R)
            predicted = r_i - r_j
            total += (measured - predicted) ** 2
    return total


def nelder_mead(f, x0, step=0.5, max_iter=2000, tol=1e-12):
    """Nelder-Mead 单纯形优化（二维）"""
    n = 2
    simplex = [list(x0)]
    for i in range(n):
        p = list(x0)
        p[i] += step
        simplex.append(p)
    values = [f(*p) for p in simplex]

    for _ in range(max_iter):
        order = sorted(range(n + 1), key=lambda k: values[k])
        simplex = [simplex[k] for k in order]
        values = [values[k] for k in order]

        if abs(values[-1] - values[0]) < tol:
            break

        centroid = [sum(simplex[k][d] for k in range(n)) / n for d in range(n)]
        worst = simplex[-1]

        # 反射
        reflected = [centroid[d] + (centroid[d] - worst[d]) for d in range(n)]
        fr = f(*reflected)
        if values[0] <= fr < values[-2]:
            simplex[-1], values[-1] = reflected, fr
            continue
        # 扩张
        if fr < values[0]:
            expanded = [centroid[d] + 2 * (centroid[d] - worst[d]) for d in range(n)]
            fe = f(*expanded)
            simplex[-1], values[-1] = (expanded, fe) if fe < fr else (reflected, fr)
            continue
        # 收缩
        contracted = [centroid[d] + 0.5 * (worst[d] - centroid[d]) for d in range(n)]
        fc = f(*contracted)
        if fc < values[-1]:
            simplex[-1], values[-1] = contracted, fc
            continue
        # 缩小
        best = simplex[0]
        for k in range(1, n + 1):
            simplex[k] = [best[d] + 0.5 * (simplex[k][d] - best[d]) for d in range(n)]
            values[k] = f(*simplex[k])

    best_idx = min(range(n + 1), key=lambda k: values[k])
    return simplex[best_idx], values[best_idx], max_iter


def main():
    # 真实目标（经纬度 + 高度）
    true_target = (44.505455, 48.547659, 25.0)
    # 4 个被动接收站（分布在目标周围）
    stations = [
        (44.65, 48.40, 10.0),
        (44.60, 48.70, 15.0),
        (44.38, 48.65, 12.0),
        (44.40, 48.42, 8.0),
    ]

    bases = make_bases(stations, true_target)

    print("=== 多站无源 TDOA 交叉定位 · 纯 Python 验证 ===")
    print(f"接收站数量: {len(bases)}")
    print(f"真实目标: 纬度 {true_target[0]:.6f}, 经度 {true_target[1]:.6f}, 高度 {true_target[2]:.1f} m\n")

    # 初始猜测：4 站的质心
    x0 = (sum(s[0] for s in stations) / len(stations),
          sum(s[1] for s in stations) / len(stations))

    (lat, lon), residual, iters = nelder_mead(
        lambda x, y: tdoa_residual(x, y, bases, true_target[2]), x0
    )

    err_m = haversine(lat, lon, true_target[0], true_target[1])

    print(f"解算目标: 纬度 {lat:.6f}, 经度 {lon:.6f}")
    print(f"残差: {residual:.6e}")
    print(f"水平定位误差: {err_m:.2f} m")
    print(f"纬度误差 {abs(lat - true_target[0]):.8f} 度, 经度误差 {abs(lon - true_target[1]):.8f} 度")


if __name__ == "__main__":
    main()
