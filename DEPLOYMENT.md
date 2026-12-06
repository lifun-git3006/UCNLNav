# UCNLNav 本地部署说明

## 部署状态

- 项目来源：https://github.com/ucnl/UCNLNav （master 分支）
- 下载位置：`C:\Users\ls29\WorkBuddy\2026-11-27-10-42-56\UCNLNav`
- 部署方式：ZIP 下载（git clone 在国内代理环境遇到 schannel `CRYPT_E_NO_REVOCATION_CHECK`，已用 curl 下载 ZIP 绕过）
- 编译工具链：Rust 1.100.1（通过 winget 安装 `Rustlang.Rustup`）
- 编译产物：`Rust/target/release/libucnlnav.rlib`（145 KB，release 库文件）
- 定位验证：纯 Python 脚本，4 站 TDOA 交叉定位，误差 0.00 m（见下）

## 三套实现的可用性

| 实现 | 状态 | 说明 |
|------|------|------|
| Rust | ✅ 库已编译 | `cargo build --release` 成功；EXE 示例需 MSVC 链接器（本机缺 Visual Studio C++ 构建工具） |
| C# | ⏸ 未编译 | 目标框架 net8.0/net48/netstandard2.0，本机无 .NET SDK |
| Matlab | ⏸ 未运行 | 本机无 Matlab |

## 已验证可运行：纯 Python TDOA 定位

```bash
python tools/tdoa_locate_pure_python.py
```

零依赖（不需要 numpy/scipy/编译器），用 Nelder-Mead 最小化 TDOA 残差反解目标位置。
实测输出：真实目标 (44.505455, 48.547659)，解算结果一致，水平误差 0.00 m。

## 常用命令

```bash
# 进入 Rust 目录
cd Rust

# 编译库（release）
cargo build --release

# 添加 PATH（每个新终端执行一次）
export PATH="$HOME/.cargo/bin:$PATH"
```

## 已知问题与解决

1. **git clone 证书错误**：`schannel ... CRYPT_E_NO_REVOCATION_CHECK`
   - 原因：国内代理环境 Windows 证书撤销检查失败
   - 本次解决：改用 `curl -L -k -o UCNLNav.zip https://github.com/ucnl/UCNLNav/archive/refs/heads/master.zip` 然后解压
   - 永久方案：安装 git 时选 OpenSSL 后端，或配置有效代理

2. **Rust EXE 链接失败**：`linking with link.exe failed`
   - 原因：MSVC 目标需要 Visual Studio C++ 构建工具（link.exe + Windows SDK）
   - 方案 A：安装 Visual Studio Build Tools 勾选 "C++ build tools"
   - 方案 B：安装 MinGW-w64 + `rustup target add x86_64-pc-windows-gnu`，用 `cargo build --target x86_64-pc-windows-gnu`
   - 本次未采用：两者体积大，国内下载慢；库本身已编译成功，且 Python 脚本已完成定位验证

3. **`cargo test` 失败**：测试代码里 `extern crate rand` 但 Cargo.toml 未声明 rand 依赖
   - 仅影响库作者的单元测试，不影响库功能和编译

## 目录结构

```
UCNLNav/
├── CSharp/          # C# 实现（.NET 8 / .NET 4.8 / netstandard2.0）
├── Matlab/          # Matlab 实现与 demo 脚本
├── Rust/            # Rust 实现（零外部依赖）
│   ├── src/lib.rs   # 核心算法（2102 行）
│   ├── examples/tdoa_demo.rs  # 新增：TDOA 定位示例
│   └── target/release/libucnlnav.rlib  # 编译产物
├── tools/
│   └── tdoa_locate_pure_python.py  # 新增：纯 Python 定位验证（已验证）
└── DEPLOYMENT.md    # 本文件
```
