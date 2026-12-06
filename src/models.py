from __future__ import annotations

import platform
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


def local_os_label() -> str:
    sys_name = platform.system()
    if sys_name == "Darwin":
        arch = platform.machine().lower()
        chip = "Apple Silicon" if arch in ("arm64", "aarch64") else "Intel"
        return f"本机 (macOS {chip})"
    if sys_name == "Linux":
        return "本机 (Linux)"
    return "本机 (Windows)"


ECOSYSTEMS: List[Dict[str, Any]] = [
    {
        "id": "container",
        "name": "容器与 K8s",
        "tools": [
            {"id": "docker", "name": "Docker Hub", "desc": "Docker 镜像加速源 · 探测 /v2/ 与真实拉取速率"},
            {"id": "k8s", "name": "K8s 镜像", "desc": "registry.k8s.io / gcr / ghcr / quay 加速与 retag 拉取"},
            {"id": "helm", "name": "Helm", "desc": "Helm Chart 仓库镜像测速与 repo 添加"},
        ],
    },
    {
        "id": "python_ai",
        "name": "Python / AI",
        "tools": [
            {"id": "pip", "name": "pip", "desc": "PyPI 镜像源测速、版本同步检测与 pip.ini 一键切换"},
            {"id": "uv", "name": "uv", "desc": "uv 极速包管理器 PyPI 镜像源测速与 uv.toml 配置"},
            {"id": "conda", "name": "Conda", "desc": "Anaconda / Miniconda 镜像测速与 .condarc 一键生成"},
            {"id": "huggingface", "name": "HuggingFace", "desc": "HF 模型站加速测速与 HF_ENDPOINT 一键配置"},
        ],
    },
    {
        "id": "frontend",
        "name": "前端 Node",
        "tools": [
            {"id": "npm", "name": "npm", "desc": "npm 镜像源测速、同步检测与 registry 一键切换"},
            {"id": "pnpm", "name": "pnpm", "desc": "pnpm 镜像源测速与 registry 一键切换"},
            {"id": "yarn", "name": "yarn", "desc": "yarn 镜像源测速与 registry 一键切换"},
        ],
    },
    {
        "id": "backend",
        "name": "后端构建",
        "tools": [
            {"id": "maven", "name": "Maven", "desc": "Maven 中央仓库镜像测速与 settings.xml 一键切换"},
            {"id": "gradle", "name": "Gradle", "desc": "Gradle 仓库镜像测速与 init.d 全局镜像配置"},
            {"id": "go", "name": "Go", "desc": "GOPROXY 模块代理测速与 go env 一键切换"},
            {"id": "cargo", "name": "Cargo (Rust)", "desc": "crates.io Sparse 镜像测速与 config.toml 一键配置"},
        ],
    },
    {
        "id": "linux",
        "name": "系统源",
        "tools": [
            {"id": "rpm", "name": "RPM / YUM", "desc": "YUM / DNF 镜像源（含 EPEL / EPOL / Docker CE / K8s）"},
            {"id": "apt", "name": "APT", "desc": "Ubuntu / Debian / openKylin / Docker CE / K8s APT 源"},
            {"id": "alpine", "name": "Alpine (apk)", "desc": "Alpine Linux & Dockerfile apk 镜像测速与切换"},
            {"id": "arch", "name": "Arch (pacman)", "desc": "Arch Linux mirrorlist 测速与一键切换"},
            {"id": "homebrew", "name": "Homebrew", "desc": "macOS / Linux Homebrew Bottles 镜像测速与配置"},
        ],
    },
    {
        "id": "download",
        "name": "GitHub",
        "tools": [
            {"id": "github", "name": "GitHub 加速", "desc": "GitHub Release / Raw 代理站存活测速与极速下载"},
        ],
    },
]

TOOL_META: Dict[str, Dict[str, Any]] = {
    "docker": {
        "name": "Docker Hub",
        "probe_label": "拉取 library/alpine manifest",
        "sub_option_label": "运行时",
        "sub_options": ["Docker (daemon.json)", "containerd (hosts.toml)"],
    },
    "k8s": {
        "name": "K8s 镜像",
        "probe_label": "探测 pause 镜像 manifest",
        "sub_option_label": "上游仓库",
        "sub_options": ["registry.k8s.io", "gcr.io", "ghcr.io", "quay.io"],
    },
    "helm": {
        "name": "Helm",
        "probe_label": "下载 Chart index.yaml",
        "sub_option_label": "仓库名",
        "sub_options": ["stable / bitnami", "自定义 repo"],
    },
    "pip": {
        "name": "pip",
        "probe_label": "探测 pip 索引并下载 wheel",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (pip.ini / pip.conf)"],
    },
    "uv": {
        "name": "uv",
        "probe_label": "探测 PyPI 索引并下载 wheel",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (uv.toml)"],
    },
    "conda": {
        "name": "Conda",
        "probe_label": "下载 current_repodata.json",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (~/.condarc)"],
    },
    "huggingface": {
        "name": "HuggingFace",
        "probe_label": "下载模型 config / vocab",
        "sub_option_label": "方式",
        "sub_options": ["环境变量 (HF_ENDPOINT)"],
    },
    "npm": {
        "name": "npm",
        "probe_label": "探测 npm 版本并下载 tarball",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (~/.npmrc)"],
    },
    "pnpm": {
        "name": "pnpm",
        "probe_label": "探测 npm 版本并下载 tarball",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (~/.npmrc)"],
    },
    "yarn": {
        "name": "yarn",
        "probe_label": "探测 npm 版本并下载 tarball",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (yarn config)"],
    },
    "maven": {
        "name": "Maven",
        "probe_label": "下载 spring-core / slf4j jar",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (~/.m2/settings.xml)"],
    },
    "gradle": {
        "name": "Gradle",
        "probe_label": "下载 maven-metadata / jar",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (~/.gradle/init.d/)"],
    },
    "go": {
        "name": "Go",
        "probe_label": "下载标准模块 zip",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (go env -w)"],
    },
    "cargo": {
        "name": "Cargo (Rust)",
        "probe_label": "探测 sparse index 配置",
        "sub_option_label": "范围",
        "sub_options": ["用户级 (~/.cargo/config.toml)"],
    },
    "rpm": {
        "name": "RPM / YUM",
        "probe_label": "下载 repomd.xml",
        "sub_option_label": "发行版",
        "sub_options": [
            "Rocky Linux 9",
            "Rocky Linux 8",
            "AlmaLinux 9",
            "CentOS 7",
            "EPEL 9 (RHEL/Rocky/Alma 9)",
            "EPEL 8 (RHEL/Rocky/Alma 8)",
            "EPEL 7 (CentOS 7)",
            "openEuler 24.03 LTS (含 EPOL)",
            "openEuler 22.03 LTS (含 EPOL)",
            "银河麒麟 V10 SP3 (Kylin)",
            "龙蜥 Anolis OS 8",
            "OpenCloudOS 9",
            "Docker CE (YUM/DNF 软件包源)",
            "Kubernetes v1.31 (YUM 软件包源)",
        ],
    },
    "apt": {
        "name": "APT",
        "probe_label": "下载 InRelease 索引",
        "sub_option_label": "发行版",
        "sub_options": [
            "Ubuntu 24.04 (noble)",
            "Ubuntu 22.04 (jammy)",
            "Ubuntu 20.04 (focal)",
            "Debian 12 (bookworm)",
            "Debian 11 (bullseye)",
            "openKylin 2.0 (nile)",
            "openKylin 1.0 (yangtze)",
            "Docker CE (APT 软件包源)",
            "Kubernetes v1.31 (APT 软件包源)",
        ],
    },
    "alpine": {
        "name": "Alpine (apk)",
        "probe_label": "下载 APKINDEX.tar.gz",
        "sub_option_label": "版本",
        "sub_options": ["Alpine 3.20", "Alpine 3.19", "Alpine edge"],
    },
    "arch": {
        "name": "Arch (pacman)",
        "probe_label": "下载 core.db 索引",
        "sub_option_label": "范围",
        "sub_options": ["Arch Linux (/etc/pacman.d/mirrorlist)"],
    },
    "homebrew": {
        "name": "Homebrew",
        "probe_label": "下载 formula.jws.json API",
        "sub_option_label": "Shell",
        "sub_options": ["zsh (~/.zshrc)", "bash (~/.bashrc)"],
    },
    "github": {
        "name": "GitHub 加速",
        "probe_label": "下载 Release / Raw 测试文件",
        "sub_option_label": "模式",
        "sub_options": ["代理前缀模式"],
    },
}


@dataclass
class MirrorSource:
    id: str
    tool: str
    name: str
    url: str
    probe_url: str = ""
    download_url: str = ""
    sync_url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)
    builtin: bool = True
    enabled: bool = True
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MirrorSource":
        return cls(
            id=data["id"],
            tool=data["tool"],
            name=data["name"],
            url=data["url"],
            probe_url=data.get("probe_url", ""),
            download_url=data.get("download_url", ""),
            sync_url=data.get("sync_url", ""),
            extra=dict(data.get("extra", {})),
            builtin=data.get("builtin", True),
            enabled=data.get("enabled", True),
            note=data.get("note", ""),
        )


@dataclass
class SpeedResult:
    source_id: str
    latency_best_ms: Optional[float] = None
    latency_median_ms: Optional[float] = None
    download_mbs: Optional[float] = None
    sync_info: str = ""
    ok: bool = False
    error: str = ""
    score: float = 0.0
    rank: Optional[int] = None
    tested_at: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SpeedResult":
        return cls(
            source_id=data["source_id"],
            latency_best_ms=data.get("latency_best_ms"),
            latency_median_ms=data.get("latency_median_ms"),
            download_mbs=data.get("download_mbs"),
            sync_info=data.get("sync_info", ""),
            ok=data.get("ok", False),
            error=data.get("error", ""),
            score=data.get("score", 0.0),
            rank=data.get("rank"),
            tested_at=data.get("tested_at", 0.0),
        )


@dataclass
class TargetHost:
    id: str
    name: str
    is_local: bool = False
    host: str = ""
    port: int = 22
    username: str = "root"
    auth_type: str = "password"  # "password" | "key"
    password: str = ""
    key_path: str = ""
    key_passphrase: str = ""
    use_sudo: bool = True
    note: str = ""

    @property
    def display_name(self) -> str:
        if self.is_local:
            return local_os_label()
        return f"{self.name} ({self.username}@{self.host}:{self.port})"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TargetHost":
        return cls(
            id=data["id"],
            name=data["name"],
            is_local=data.get("is_local", False),
            host=data.get("host", ""),
            port=int(data.get("port", 22)),
            username=data.get("username", "root"),
            auth_type=data.get("auth_type", "password"),
            password=data.get("password", ""),
            key_path=data.get("key_path", ""),
            key_passphrase=data.get("key_passphrase", ""),
            use_sudo=data.get("use_sudo", True),
            note=data.get("note", ""),
        )


@dataclass
class SubscriptionFeed:
    id: str
    name: str
    tool: str  # "docker" | "github" | "all" | ...
    url: str
    parser: str = "auto"  # "auto" | "goodrain_docker" | "dockerhub_md" | "mirrorhub_github" | "mirrorpilot_json"
    enabled: bool = True
    builtin: bool = True
    last_updated: float = 0.0
    last_status: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SubscriptionFeed":
        return cls(
            id=data["id"],
            name=data["name"],
            tool=data.get("tool", "all"),
            url=data["url"],
            parser=data.get("parser", "auto"),
            enabled=data.get("enabled", True),
            builtin=data.get("builtin", True),
            last_updated=float(data.get("last_updated", 0.0)),
            last_status=data.get("last_status", ""),
        )


LOCAL_HOST = TargetHost(id="local", name=local_os_label(), is_local=True)
