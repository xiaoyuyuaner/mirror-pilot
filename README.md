# MirrorPilot — 全能镜像源测速、切换与加速工具

<p align="center">
  <strong>面向云原生、后端与 Linux 运维的一站式镜像源测速、在线发现与一键配置桌面工具</strong>
</p>

<p align="center">
  <img alt="Platform" src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20(M%2FIntel)%20%7C%20Linux-2563EB">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB">
  <img alt="GUI" src="https://img.shields.io/badge/UI-PySide6-41CD52">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green">
</p>

---

## 为什么做 MirrorPilot？

在国内开发和运维过程中，拉取 **Docker 镜像、K8s 镜像（`registry.k8s.io` / `gcr.io` / `ghcr.io` / `quay.io`）、Maven/Gradle/Go 依赖、Linux RPM/APT 软件包、GitHub Release** 经常超时或极慢；更麻烦的是：
- 公共 Docker / GitHub 加速站极易失效，光靠网上搜列表一个个试非常浪费时间；
- 本机测出来快的源，放到**远程 Linux 服务器机房**未必快；
- 改完源还要手动备份 `/etc/docker/daemon.json`、`/etc/yum.repos.d/`、`~/.m2/settings.xml` 等配置。

**MirrorPilot** 把这些痛点整合进一个轻量、清爽的跨平台桌面工具里：**真实拉通测速 + 在线自动更新存活源 + 本机/SSH 远程双模式一键配置**。

---

## 核心特性

### 1. 六大生态全覆盖（内置 160+ 精选镜像源，覆盖 20 个开发与运维工具）

| 生态分组 | 支持工具 | 真实测速与校验方式 | 一键应用 / 加速能力 |
| :--- | :--- | :--- | :--- |
| **容器与 K8s** | **Docker Hub** | 走 Registry v2 协议换取匿名 Token，真实拉取 manifest & blob 测速 | 自动备份并合并写入 `daemon.json` 或 `containerd hosts.toml` |
| | **K8s 镜像** | 针对 `registry.k8s.io` / `gcr.io` / `ghcr.io` / `quay.io` 分别校验可拉取性 | ① 生成/应用 `containerd hosts.toml`<br>② **内置镜像加速拉取器**：批量输入镜像名，自动生成/SSH 执行 `pull → tag 回原名 → rmi 临时名` + 可选导出离线 `.tar` |
| | **Helm** | 探测 Chart 仓库 `index.yaml` 延迟与下载速率 | 一键执行/复制 `helm repo add && helm repo update` |
| **Python / AI** | **pip / uv** | 探测 PyPI 索引、校验最新同步版本并真实下载 `pip wheel` 测速 | 自动备份并写入 `pip.ini`/`pip.conf` 或 `uv.toml` |
| | **Conda** | 探测 `current_repodata.json` 延迟与下载速率 | 自动备份并生成 `~/.condarc` |
| | **HuggingFace** | 探测模型 `config.json` / `vocab.json` 真实拉取速率 | 一键设置 `HF_ENDPOINT` 环境变量 + 模型下载命令 |
| **前端 Node** | **npm / pnpm / yarn** | 探测最新版本同步并真实下载 `webpack` tarball 测速 | 自动备份并写入 `~/.npmrc` 或执行 `yarn config set registry` |
| **后端构建** | **Maven / Gradle** | 3 次延迟 + 真实下载 jar + 同步版本号校验 | 自动备份并写入 `~/.m2/settings.xml` / `~/.gradle/init.d/` |
| | **Go** | 测试 `GOPROXY` 模块 zip 拉取速度与最新版本 | 一键执行 `go env -w GOPROXY=...` |
| | **Cargo (Rust)** | 探测 crates.io Sparse Index `config.json` | 自动备份并写入 `~/.cargo/config.toml`（Sparse 极速协议） |
| **系统源** | **RPM / YUM / DNF** | 支持 Rocky 8/9、AlmaLinux 9、CentOS 7、**EPEL 7/8/9**、**openEuler 24.03/22.03 (含 EPOL)、银河麒麟 V10 SP3、龙蜥 Anolis、OpenCloudOS**、**Docker CE & K8s v1.31 软件包源** | 自动备份 `.repo`（支持 `x86_64` / `aarch64`）并更新源 + `makecache` |
| | **APT** | 支持 Ubuntu 20.04/22.04/24.04、Debian 11/12、**开放麒麟 openKylin 2.0/1.0**、**Docker CE & K8s v1.31 APT 源** | 自动备份并写入 `sources.list` / `ubuntu.sources` + `apt-get update` |
| | **Alpine (apk)** | 探测 `APKINDEX.tar.gz`（支持 3.20 / 3.19 / edge） | 一键切换 `/etc/apk/repositories` + 附带 **Dockerfile 一行加速指令** |
| | **Arch (pacman)** | 探测 `core.db` 索引延迟与下载速率 | 自动备份并写入 `/etc/pacman.d/mirrorlist` + `pacman -Syy` |
| | **Homebrew** | 探测 macOS / Linux Bottles API `formula.jws.json` | 自动写入 `~/.zshrc` / `~/.bashrc` 加速环境变量 |
| **通用下载** | **GitHub 加速** | 探测 Release / Raw 代理站存活与真实下载速率 | **内置 GitHub 极速下载器**：粘贴链接自动转换最快代理，支持本机带进度条下载、复制 `curl` 或 SSH 远程下载 |

### 2. 执行目标切换：本机 & 远程 Linux (SSH)
- **本机模式**：直接用本机网络测速，应用到本机环境或一键复制 Shell 脚本。
- **远程 Linux 模式（SSH）**：管理常用服务器（支持密码 / SSH 私钥 / `sudo`），**直接从目标 Linux 服务器内部发起测速**，测完后先预览脚本再一键远程备份并应用。

### 3. 在线自动发现最新源（免手动找源）
- 点击底部 **「检查最新源」**，自动从内置的高活跃度开源社区巡检清单（`Goodrain Docker`、`dongyubin/DockerHub`、`MirrorHub GitHub`）拉取最新存活节点，并支持添加自定义订阅 URL（JSON / Markdown / 纯文本）。
- 拉取时自动走 **jsDelivr CDN + Fastly + 本地最快 GitHub 加速节点 + 直连** 多通道回退；按 URL 智能去重增量合并，绝不覆盖用户私有源。
- 配合表格上方的 **「仅看可用源」** 过滤与 **「停用失效源」** 按钮，彻底告别满屏红叉。

### 4. 安全透明
- 所有修改配置前都会弹出 **「配置与一键 Shell 脚本预览」**，支持只复制脚本手动执行，或确认后自动带时间戳备份原文件再应用。
- 所有用户数据与配置保存在 `~/.mirror-pilot/` 目录（`sources.json`、`hosts.json`、`subscriptions.json`、`speed_cache.json`）。

---

## 开箱即用（无需安装 Python）

前往本仓库的 **[Releases](../../releases)** 页面，按你的操作系统下载对应安装包：

| 操作系统 | 下载文件 | 使用方式 |
| :--- | :--- | :--- |
| **Windows (x64)** | `MirrorPilot-win64-portable.zip`（推荐）<br>`MirrorPilot-win64-single.exe`（单文件版） | 解压后双击 `MirrorPilot.exe` 即可运行 |
| **macOS (M1/M2/M3/M4 芯片)** | `MirrorPilot-macos-arm64.zip` | 解压后将 `MirrorPilot.app` 拖入「应用程序」 |
| **macOS (Intel 芯片)** | `MirrorPilot-macos-x86_64.zip` | 解压后将 `MirrorPilot.app` 拖入「应用程序」 |
| **Linux (x86_64)** | `MirrorPilot-linux-x86_64.tar.gz` | `tar -xzf MirrorPilot-linux-x86_64.tar.gz && ./MirrorPilot/MirrorPilot` |
| **Linux (ARM64 / aarch64)** | `MirrorPilot-linux-arm64.tar.gz` | `tar -xzf MirrorPilot-linux-arm64.tar.gz && ./MirrorPilot/MirrorPilot` |

> **说明（关于系统首次打开拦截提示）**：
> 本项目为免费开源软件，未购买商业代码签名证书：
> - **Windows**：如遇 SmartScreen 提示“Windows 已保护你的电脑”，点击 **「更多信息」→「仍要运行」** 即可。
> - **macOS**：如提示“无法验证开发者”或“已损坏”，在终端执行一次放行命令即可正常打开：
>   ```bash
>   xattr -cr /Applications/MirrorPilot.app
>   ```
> - **Linux**：构建于 Ubuntu 22.04（glibc 2.35），兼容 Ubuntu 22.04+/24.04、Debian 12+、Rocky/AlmaLinux 9+、Fedora、Arch 等主流桌面发行版。

---

## 30 秒快速上手（详细图文步骤见 [完整使用手册](docs/GUIDE.md)）

1. **本机测速并一键切换源**：顶部选分类（如 `Maven` / `Go` / `Docker Hub`）→ 点底部 **`开始测速`** → 点 **`使用最快源`** → 预览配置无误后点 **`立即应用到本机`**。
2. **给远程 Linux 服务器测速与换源**：点右上角 **`SSH 主机...`** 添加服务器 → 在「执行目标」下拉框切到该服务器 → 点 **`开始测速`**（从服务器机房真实测速）→ 预览脚本后点 **`通过 SSH 应用`** 或复制脚本手动执行。
3. **K8s / Docker 镜像批量拉取**：点顶部 **`镜像加速拉取器`** → 粘贴多个原始镜像名 → 自动生成 `pull → tag 回原名 → rmi 临时名`（可选导出 `.tar` 离线包）→ 一键复制或 SSH 远程直接拉取。
4. **更新最新存活源 & 屏蔽死源**：点底部 **`检查最新源`** 一键同步社区最新可用节点；测速后勾选右上角 **`仅看可用源`** 或点 **`停用失效源`** 保持列表清爽。

👉 更多细节（各模块修改路径、GitHub 极速下载、自定义私有源、备份回滚与 FAQ）请查看 **[📖 完整使用手册 (docs/GUIDE.md)](docs/GUIDE.md)**。

---

## 从源码运行与本地打包

```bash
# 1. 克隆项目并创建虚拟环境
git clone https://github.com/xiaoyuyuaner/mirror-pilot.git
cd mirror-pilot
python -m venv .venv

# 2. 安装依赖
# Windows:
.\.venv\Scripts\pip.exe install -r requirements.txt
# macOS / Linux:
./.venv/bin/pip install -r requirements.txt

# 3. 启动程序
# Windows:
.\.venv\Scripts\python.exe main.py
# macOS / Linux:
./.venv/bin/python main.py

# 4. 运行单元测试
pytest -v
```

### 本地自行打包独立安装包

```bash
pip install pyinstaller
python build.py --mode onedir   # Windows: portable.zip | macOS: .app.zip | Linux: .tar.gz
python build.py --mode onefile  # Windows 单文件 exe
```

### 自动触发 GitHub Actions 四平台发布

仓库已内置 [`.github/workflows/release.yml`](.github/workflows/release.yml)。推送版本标签后会自动在云端同时构建 **Windows x64、macOS M 芯片、macOS Intel、Linux x86_64、Linux ARM64** 五个版本并发布到 GitHub Releases：

```bash
git tag v1.0.0
git push origin v1.0.0
```

---

## 安全提示
- 远程 SSH 主机配置默认保存在本机 `~/.mirror-pilot/hosts.json`，生产环境建议优先使用 **SSH 私钥认证** 而非明文密码。
- 社区巡检清单由开源社区维护，同步新增的镜像源建议点击 **「开始测速」** 确认在你当前网络/机房下的实际可用性与速率后再应用。

## 致谢与 License
- 社区镜像清单数据源参考：[goodrain/docker-mirrors](https://github.com/goodrain/docker-mirrors)、[dongyubin/DockerHub](https://github.com/dongyubin/DockerHub)、[mihsian77/MirrorHub](https://github.com/mihsian77/MirrorHub)。
- 本项目基于 [MIT License](LICENSE) 开源，欢迎提 Issue 和 PR 补充更多优质镜像源！
