//! 多站无源 TDOA 交叉定位示例
//! 模拟 4 个接收站被动监听同一辐射源，用到达时间差反解目标位置。
//! 运行: cargo run --example tdoa_demo

use ucnlnav::*;

fn main() {
    // WGS84 椭球
    let ellipsoid = Ellipsoid::from_descriptor(&WGS84_ELLIPSOID_DESCRIPTOR);

    // 信号传播速度：取电磁波速度（FM 广播等无源照射源场景）
    let velocity = 299_792_458.0_f64;

    // 真实目标位置（经纬度，单位：度）与高度
    let true_lat = 44.505455_f64;
    let true_lon = 48.547659_f64;
    let true_z = 25.0_f64;

    // 4 个接收站：围绕目标的经纬度 + z 高度 + 到达时间(稍后计算)
    // 站点分布在目标周围约 20km 量级
    let station_coords: [(f64, f64, f64); 4] = [
        (44.65, 48.40, 10.0),
        (44.60, 48.70, 15.0),
        (44.38, 48.65, 12.0),
        (44.40, 48.42, 8.0),
    ];

    // 用真实位置计算各站到目标的 slant range，进而得到到达时间
    let mut bases: Vec<(f64, f64, f64, f64)> = Vec::new();
    for (lat, lon, z) in station_coords.iter() {
        let d = haversine_inverse(
            lat.to_radians(),
            lon.to_radians(),
            true_lat.to_radians(),
            true_lon.to_radians(),
            6_371_000.0,
        );
        let slant = (d * d + (z - true_z) * (z - true_z)).sqrt();
        let toa = slant / velocity; // 到达时间（秒）
        bases.push((*lat, *lon, *z, toa));
    }

    println!("=== 多站无源 TDOA 交叉定位示例 ===");
    println!("信号传播速度: {:.3e} m/s", velocity);
    println!("接收站数量: {}", bases.len());
    println!("真实目标: 纬度 {:.6}, 经度 {:.6}, 高度 {:.1} m\n", true_lat, true_lon, true_z);

    // 用 TDOA 反解目标位置
    // 参数: bases, 初始猜测(NaN 表示用站点质心), z, 最大迭代, 精度阈值, 单纯形初值, 椭球, 速度
    let (lat, lon, z, iterations) = tdoa_locate_2d(
        &bases,
        f64::NAN,
        f64::NAN,
        true_z,
        1200,
        1e-12,
        100.0,
        &ellipsoid,
        velocity,
    );

    // 计算定位误差（用 haversine 距离近似水平误差）
    let err_m = haversine_inverse(
        lat.to_radians(),
        lon.to_radians(),
        true_lat.to_radians(),
        true_lon.to_radians(),
        6_371_000.0,
    );

    println!("解算目标: 纬度 {:.6}, 经度 {:.6}, 高度 {:.1} m", lat, lon, z);
    println!("迭代次数: {}", iterations);
    println!("水平定位误差: {:.2} m", err_m);
    println!("纬度误差: {:.8} 度, 经度误差: {:.8} 度", (lat - true_lat).abs(), (lon - true_lon).abs());
}
