from __future__ import annotations

import base64
import json
import re
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Dict, List, Optional, Tuple

import httpx

from src.models import MirrorSource, SpeedResult, TargetHost
from src.ssh_client import SSHClientWrapper

DEFAULT_TIMEOUT = 8.0
MAX_DOWNLOAD_BYTES = 1_500_000  # 最多拉取 1.5MB 用于测速，兼顾准确度与响应速度
USER_AGENT = "MirrorPilot/1.0 (+https://github.com)"

# GitHub 测速用的稳定公开小文件（~200KB - 1MB 级别，且流式截断）
GITHUB_PROBE_TARGET = "https://raw.githubusercontent.com/github/gitignore/main/Python.gitignore"
GITHUB_DOWNLOAD_TARGET = "https://github.com/cli/cli/releases/download/v2.58.0/gh_2.58.0_linux_amd64.tar.gz"


def resolve_urls(source: MirrorSource, sub_option: str = "") -> Tuple[str, str, str]:
    """根据工具类型与子选项推导 (probe_url, download_url, mode).

    mode:
      - 'registry_v2': Docker Registry v2 协议（自动处理 Bearer token + manifest + blob）
      - 'http': 标准 HTTP GET 测速
      - 'unsupported': 当前子选项不支持此源
    """
    tool = source.tool
    base = source.url.rstrip("/")

    if tool == "docker":
        return f"{base}/v2/", "library/alpine:latest", "registry_v2"

    if tool == "k8s":
        upstream = sub_option or "registry.k8s.io"
        reg_map = source.extra.get("registry_map", {})
        mapped = reg_map.get(upstream)
        if not mapped:
            return "", "", "unsupported"
        mapped_url = mapped if mapped.startswith("http") else f"https://{mapped}"
        mapped_url = mapped_url.rstrip("/")
        # 拆分 host 与可能的子路径（如 registry.aliyuncs.com/google_containers）
        if upstream == "registry.k8s.io":
            image_ref = "pause:3.9"
        elif upstream == "gcr.io":
            image_ref = "pause:3.9" if source.extra.get("flat_mode") else "google-containers/pause:3.2"
        elif upstream == "ghcr.io":
            image_ref = "linuxserver/alpine:latest"
        else:  # quay.io
            image_ref = "coreos/etcd:v3.5.15"
        return mapped_url, image_ref, "registry_v2"

    if tool == "rpm":
        only_distros = source.extra.get("only_distros")
        opt = sub_option or "Rocky Linux 9"
        if only_distros and not any(k in opt for k in only_distros):
            return "", "", "unsupported"
        prefixes = source.extra.get("rpm_prefix", {})
        if "Rocky Linux 9" in opt:
            p = prefixes.get("rocky", "rocky")
            u = f"{base}/{p}/9/BaseOS/x86_64/os/repodata/repomd.xml"
        elif "Rocky Linux 8" in opt:
            p = prefixes.get("rocky", "rocky")
            u = f"{base}/{p}/8/BaseOS/x86_64/os/repodata/repomd.xml"
        elif "AlmaLinux 9" in opt:
            p = prefixes.get("almalinux", "almalinux")
            u = f"{base}/{p}/9/BaseOS/x86_64/os/repodata/repomd.xml"
        elif "CentOS 7" in opt:
            p = prefixes.get("centos", "centos-vault")
            u = f"{base}/{p}/7.9.2009/os/x86_64/repodata/repomd.xml"
        elif "EPEL 9" in opt:
            u = f"{base}/epel/9/Everything/x86_64/repodata/repomd.xml"
        elif "EPEL 8" in opt:
            u = f"{base}/epel/8/Everything/x86_64/repodata/repomd.xml"
        elif "EPEL 7" in opt:
            u = f"{base}/epel/7/x86_64/repodata/repomd.xml"
        elif "openEuler 24.03" in opt:
            p = prefixes.get("openeuler", "openeuler")
            sub = f"{p}/" if p else ""
            u = f"{base}/{sub}openEuler-24.03-LTS/OS/x86_64/repodata/repomd.xml"
        elif "openEuler" in opt:
            p = prefixes.get("openeuler", "openeuler")
            sub = f"{p}/" if p else ""
            u = f"{base}/{sub}openEuler-22.03-LTS-SP3/OS/x86_64/repodata/repomd.xml"
        elif "银河麒麟" in opt or "Kylin" in opt:
            if "cs2c.com.cn" in base:
                u = f"{base}/NS/V10/V10SP3/os/adv/lic/base/x86_64/repodata/repomd.xml"
            else:
                return "", "", "unsupported"
        elif "龙蜥" in opt or "Anolis" in opt:
            p = prefixes.get("anolis", "anolis")
            u = f"{base}/{p}/8/BaseOS/x86_64/os/repodata/repomd.xml"
        elif "Docker CE" in opt:
            u = f"{base}/docker-ce/linux/centos/9/x86_64/stable/repodata/repomd.xml"
        elif "Kubernetes" in opt:
            kp = source.extra.get("k8s_rpm_path", "kubernetes/repos/core:/stable:/v1.31/rpm")
            u = f"{base}/{kp}/repodata/repomd.xml"
        else:  # OpenCloudOS 9
            p = prefixes.get("opencloudos", "opencloudos")
            u = f"{base}/{p}/9/BaseOS/x86_64/os/repodata/repomd.xml"
        return u, u, "http"

    if tool == "apt":
        only_distros = source.extra.get("only_distros")
        opt = sub_option or "Ubuntu 24.04 (noble)"
        if only_distros and not any(k in opt for k in only_distros):
            return "", "", "unsupported"
        if "Docker CE" in opt:
            u = f"{base}/docker-ce/linux/ubuntu/dists/noble/InRelease"
            return u, u, "http"
        if "Kubernetes" in opt:
            kp = source.extra.get("k8s_deb_path", "kubernetes/repos/core:/stable:/v1.31/deb")
            u = f"{base}/{kp}/InRelease"
            return u, u, "http"
        codename = opt.split("(")[1].rstrip(")") if "(" in opt else "noble"
        if "Ubuntu" in opt:
            u = f"{base}/ubuntu/dists/{codename}/InRelease"
        elif "openKylin" in opt:
            ok_base = source.extra.get("openkylin_url", base).rstrip("/")
            u = f"{ok_base}/openkylin/dists/{codename}/Release"
        else:
            deb_base = source.extra.get("debian_url", base).rstrip("/")
            u = f"{deb_base}/debian/dists/{codename}/InRelease"
        return u, u, "http"

    if tool == "alpine":
        opt = sub_option or "Alpine 3.20"
        ver = "edge" if "edge" in opt else ("v3.19" if "3.19" in opt else "v3.20")
        u = f"{base}/{ver}/main/x86_64/APKINDEX.tar.gz"
        return u, u, "http"

    if tool == "arch":
        u = f"{base}/core/os/x86_64/core.db"
        return u, u, "http"

    if tool == "github":
        prefix = source.url.strip()
        if prefix and not prefix.endswith("/"):
            prefix += "/"
        probe = f"{prefix}{GITHUB_PROBE_TARGET}"
        dl = f"{prefix}{GITHUB_DOWNLOAD_TARGET}"
        return probe, dl, "http"

    if tool in ("pip", "uv"):
        probe = f"{base}/pip/"
        # 用 pip simple 页面测速并在解析中提取最新 wheel 下载测速
        return probe, probe, "http"

    if tool == "conda":
        u = f"{base}/pkgs/main/linux-64/current_repodata.json"
        return u, u, "http"

    if tool == "huggingface":
        probe = f"{base}/gpt2/raw/main/config.json"
        dl = f"{base}/gpt2/resolve/main/vocab.json"
        return probe, dl, "http"

    if tool in ("npm", "pnpm", "yarn"):
        probe = f"{base}/npm/latest"
        dl = f"{base}/webpack/-/webpack-5.95.0.tgz"
        return probe, dl, "http"

    if tool == "cargo":
        u = f"{base}/config.json"
        return u, u, "http"

    if tool == "homebrew":
        api = source.extra.get("api_domain", f"{base}/api").rstrip("/")
        u = source.probe_url or f"{api}/formula.jws.json"
        return u, source.download_url or u, "http"

    probe = source.probe_url or base
    dl = source.download_url or probe
    return probe, dl, "http"


def _parse_www_authenticate(header: str) -> Dict[str, str]:
    params: Dict[str, str] = {}
    for match in re.finditer(r'(\w+)="([^"]*)"', header):
        params[match.group(1)] = match.group(2)
    return params


def _extract_sync_info(tool: str, body: str) -> str:
    if tool in ("maven", "gradle"):
        m = re.search(r"<release>([^<]+)</release>", body) or re.search(r"<latest>([^<]+)</latest>", body)
        if m:
            return f"✓ {m.group(1)}"
    elif tool == "go":
        try:
            data = json.loads(body)
            if "Version" in data:
                return f"✓ {data['Version']}"
        except Exception:
            pass
    elif tool == "rpm":
        m = re.search(r"<revision>([^<]+)</revision>", body)
        if m:
            return f"✓ rev {m.group(1)[:10]}"
        return "✓ 索引正常"
    elif tool == "apt":
        m = re.search(r"Date:\s*(.+)", body)
        if m:
            return f"✓ {m.group(1).strip()[:16]}"
        return "✓ 索引正常"
    elif tool == "helm":
        if "entries:" in body or "apiVersion:" in body:
            return "✓ 索引正常"
    elif tool in ("pip", "uv"):
        vers = re.findall(r"pip-([0-9]+\.[0-9]+(?:\.[0-9]+)?)-py3-none-any\.whl", body)
        if vers:
            return f"✓ {vers[-1]}"
        return "✓ 索引正常"
    elif tool in ("npm", "pnpm", "yarn"):
        try:
            data = json.loads(body)
            if "version" in data:
                return f"✓ {data['version']}"
        except Exception:
            pass
    elif tool == "cargo":
        if '"dl"' in body:
            return "✓ Sparse 正常"
    elif tool == "conda":
        if '"packages"' in body or '"info"' in body:
            return "✓ 索引正常"
    elif tool == "huggingface":
        if '"model_type"' in body or '"vocab_size"' in body:
            return "✓ 可拉取"
    elif tool == "homebrew":
        if '"payload"' in body or '"signatures"' in body:
            return "✓ API 正常"
    return "✓ 正常"


def _test_registry_v2_local(
    source: MirrorSource, base_with_path: str, image_ref: str, bypass_proxy: bool = True
) -> SpeedResult:
    """真实测试 Docker/K8s Registry v2 连通性、延迟与 blob 下载速率."""
    # 分离 scheme+host 和 repository prefix
    m = re.match(r"^(https?://[^/]+)(/.*)?$", base_with_path.rstrip("/"))
    if not m:
        return SpeedResult(source_id=source.id, ok=False, error="地址格式错误", tested_at=time.time())
    host_url = m.group(1)
    path_prefix = (m.group(2) or "").strip("/")

    repo, tag = image_ref.split(":", 1) if ":" in image_ref else (image_ref, "latest")
    if path_prefix and path_prefix != "v2":
        full_repo = f"{path_prefix}/{repo}"
    else:
        full_repo = repo

    v2_url = f"{host_url}/v2/"
    latencies: List[float] = []
    auth_header = ""

    with httpx.Client(
        timeout=DEFAULT_TIMEOUT,
        follow_redirects=True,
        trust_env=not bypass_proxy,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        for _ in range(3):
            t0 = time.perf_counter()
            try:
                resp = client.get(v2_url)
                elapsed = (time.perf_counter() - t0) * 1000.0
                if resp.status_code in (200, 401):
                    latencies.append(elapsed)
                    if resp.status_code == 401 and "www-authenticate" in resp.headers:
                        auth_header = resp.headers["www-authenticate"]
            except Exception as exc:
                if not latencies:
                    last_err = str(exc)

        if not latencies:
            return SpeedResult(
                source_id=source.id,
                ok=False,
                sync_info="不可达",
                error="连接超时或被拒绝",
                tested_at=time.time(),
            )

        # 获取 Bearer Token（如果需要）
        headers = {
            "Accept": (
                "application/vnd.oci.image.index.v1+json, "
                "application/vnd.docker.distribution.manifest.list.v2+json, "
                "application/vnd.docker.distribution.manifest.v2+json, "
                "application/vnd.oci.image.manifest.v1+json"
            )
        }
        if auth_header.lower().startswith("bearer"):
            params = _parse_www_authenticate(auth_header)
            realm = params.get("realm")
            if realm:
                token_params = {}
                if params.get("service"):
                    token_params["service"] = params["service"]
                token_params["scope"] = f"repository:{full_repo}:pull"
                try:
                    t_resp = client.get(realm, params=token_params)
                    if t_resp.status_code == 200:
                        tdata = t_resp.json()
                        token = tdata.get("token") or tdata.get("access_token")
                        if token:
                            headers["Authorization"] = f"Bearer {token}"
                except Exception:
                    pass

        # 拉取 manifest 验证真实可用性
        manifest_url = f"{host_url}/v2/{full_repo}/manifests/{tag}"
        dl_mbs: Optional[float] = None
        sync_info = "✓ /v2/ 可达"
        try:
            t_m0 = time.perf_counter()
            m_resp = client.get(manifest_url, headers=headers)
            if m_resp.status_code == 200:
                sync_info = "✓ 可拉取"
                mdata = m_resp.json()
                # 如果是 manifest list，取第一个子 manifest
                if "manifests" in mdata and mdata["manifests"]:
                    sub_digest = mdata["manifests"][0].get("digest")
                    if sub_digest:
                        sub_resp = client.get(f"{host_url}/v2/{full_repo}/manifests/{sub_digest}", headers=headers)
                        if sub_resp.status_code == 200:
                            mdata = sub_resp.json()
                # 找一个 layer blob 测下载速率
                layers = mdata.get("layers") or []
                blob_digest = layers[0].get("digest") if layers else (mdata.get("config") or {}).get("digest")
                if blob_digest:
                    blob_url = f"{host_url}/v2/{full_repo}/blobs/{blob_digest}"
                    t_dl0 = time.perf_counter()
                    total_bytes = 0
                    with client.stream("GET", blob_url, headers=headers) as b_resp:
                        if b_resp.status_code == 200:
                            for chunk in b_resp.iter_bytes(chunk_size=65536):
                                total_bytes += len(chunk)
                                if total_bytes >= MAX_DOWNLOAD_BYTES:
                                    break
                    dt = max(time.perf_counter() - t_dl0, 0.001)
                    if total_bytes > 0:
                        dl_mbs = round((total_bytes / (1024 * 1024)) / dt, 2)
                else:
                    dt = max(time.perf_counter() - t_m0, 0.001)
                    dl_mbs = round((len(m_resp.content) / (1024 * 1024)) / dt, 2)
            elif m_resp.status_code in (401, 403):
                sync_info = "需认证/限流"
                return SpeedResult(
                    source_id=source.id,
                    latency_best_ms=round(min(latencies), 1),
                    latency_median_ms=round(statistics.median(latencies), 1),
                    ok=False,
                    sync_info=sync_info,
                    error=f"Manifest HTTP {m_resp.status_code}",
                    tested_at=time.time(),
                )
            else:
                sync_info = f"HTTP {m_resp.status_code}"
                return SpeedResult(
                    source_id=source.id,
                    latency_best_ms=round(min(latencies), 1),
                    latency_median_ms=round(statistics.median(latencies), 1),
                    ok=False,
                    sync_info=sync_info,
                    error=f"Manifest HTTP {m_resp.status_code}",
                    tested_at=time.time(),
                )
        except Exception as exc:
            return SpeedResult(
                source_id=source.id,
                latency_best_ms=round(min(latencies), 1),
                latency_median_ms=round(statistics.median(latencies), 1),
                ok=False,
                sync_info="拉取失败",
                error=str(exc),
                tested_at=time.time(),
            )

        return SpeedResult(
            source_id=source.id,
            latency_best_ms=round(min(latencies), 1),
            latency_median_ms=round(statistics.median(latencies), 1),
            download_mbs=dl_mbs,
            sync_info=sync_info,
            ok=True,
            tested_at=time.time(),
        )


def _test_http_local(
    source: MirrorSource, probe_url: str, download_url: str, bypass_proxy: bool = True
) -> SpeedResult:
    """标准 HTTP 镜像源 3 次延迟探测 + 真实流式下载测速."""
    latencies: List[float] = []
    sync_body = ""
    last_err = ""

    with httpx.Client(
        timeout=DEFAULT_TIMEOUT,
        follow_redirects=True,
        trust_env=not bypass_proxy,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        for i in range(3):
            t0 = time.perf_counter()
            try:
                resp = client.get(probe_url)
                elapsed = (time.perf_counter() - t0) * 1000.0
                if 200 <= resp.status_code < 400:
                    latencies.append(elapsed)
                    if i == 0:
                        if source.tool in ("pip", "uv"):
                            sync_body = resp.text[-16384:]
                            # 解析最新 pip wheel 下载链接用于真实吞吐测速
                            whls = re.findall(r'href="([^"]*pip-[0-9]+\.[0-9]+(?:\.[0-9]+)?-py3-none-any\.whl[^"]*)"', sync_body)
                            if whls:
                                href = whls[-1].split("#")[0]
                                download_url = str(resp.url.join(href))
                        else:
                            sync_body = resp.text[:4096]
                else:
                    last_err = f"HTTP {resp.status_code}"
            except Exception as exc:
                last_err = str(exc)

        if not latencies:
            return SpeedResult(
                source_id=source.id,
                ok=False,
                sync_info="失败",
                error=last_err or "请求失败",
                tested_at=time.time(),
            )

        dl_mbs: Optional[float] = None
        try:
            t_dl0 = time.perf_counter()
            total_bytes = 0
            with client.stream("GET", download_url) as resp:
                if 200 <= resp.status_code < 400:
                    for chunk in resp.iter_bytes(chunk_size=65536):
                        total_bytes += len(chunk)
                        if total_bytes >= MAX_DOWNLOAD_BYTES:
                            break
                    dt = max(time.perf_counter() - t_dl0, 0.001)
                    if total_bytes > 0:
                        dl_mbs = round((total_bytes / (1024 * 1024)) / dt, 2)
        except Exception:
            pass

        return SpeedResult(
            source_id=source.id,
            latency_best_ms=round(min(latencies), 1),
            latency_median_ms=round(statistics.median(latencies), 1),
            download_mbs=dl_mbs,
            sync_info=_extract_sync_info(source.tool, sync_body),
            ok=True,
            tested_at=time.time(),
        )


def test_single_source_local(
    source: MirrorSource, sub_option: str = "", bypass_proxy: bool = True
) -> SpeedResult:
    probe_url, download_url, mode = resolve_urls(source, sub_option)
    if mode == "unsupported":
        return SpeedResult(
            source_id=source.id,
            ok=False,
            sync_info="不支持此项",
            error="当前源不包含该发行版/上游映射",
            tested_at=time.time(),
        )
    if mode == "registry_v2":
        return _test_registry_v2_local(source, probe_url, download_url, bypass_proxy=bypass_proxy)
    return _test_http_local(source, probe_url, download_url, bypass_proxy=bypass_proxy)


def compute_rankings(results: Dict[str, SpeedResult]) -> Dict[str, SpeedResult]:
    """按 延迟 70% + 下载 30% 计算综合评分并排名."""
    ok_list = [r for r in results.values() if r.ok and r.latency_best_ms is not None]
    for r in results.values():
        r.score = 0.0
        r.rank = None

    if not ok_list:
        return results

    min_lat = min(r.latency_best_ms for r in ok_list if r.latency_best_ms is not None)
    max_lat = max(r.latency_best_ms for r in ok_list if r.latency_best_ms is not None)
    dls = [r.download_mbs or 0.0 for r in ok_list]
    min_dl = min(dls)
    max_dl = max(dls)

    for r in ok_list:
        lat = r.latency_best_ms or max_lat
        dl = r.download_mbs or 0.0

        if max_lat > min_lat:
            lat_score = (max_lat - lat) / (max_lat - min_lat)
        else:
            lat_score = 1.0

        if max_dl > min_dl:
            dl_score = (dl - min_dl) / (max_dl - min_dl)
        else:
            dl_score = 1.0 if dl > 0 else 0.5

        r.score = round((lat_score * 0.70 + dl_score * 0.30) * 100.0, 2)

    ok_list.sort(key=lambda x: (-x.score, x.latency_best_ms or 999999.0))
    for idx, r in enumerate(ok_list, start=1):
        r.rank = idx

    return results


# ================= SSH 远程测速脚本 =================
_REMOTE_PY_PROBE = r"""
import concurrent.futures, json, re, statistics, sys, time, urllib.request, urllib.error, ssl

ctx = ssl.create_default_context()
MAX_BYTES = 1048576
TIMEOUT = 7

def test_one(item):
    sid = item["id"]
    mode = item["mode"]
    probe = item["probe"]
    dl = item["dl"]
    if mode == "unsupported":
        return {"source_id": sid, "ok": False, "sync_info": "不支持此上游", "error": "不支持"}
    if mode == "registry_v2":
        m = re.match(r"^(https?://[^/]+)(/.*)?$", probe.rstrip("/"))
        if not m:
            return {"source_id": sid, "ok": False, "sync_info": "格式错误", "error": "URL invalid"}
        host = m.group(1)
        prefix = (m.group(2) or "").strip("/")
        v2 = host + "/v2/"
        lats = []
        auth_h = ""
        for _ in range(3):
            t0 = time.perf_counter()
            try:
                req = urllib.request.Request(v2, headers={"User-Agent": "MirrorPilot/1.0"})
                with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
                    lats.append((time.perf_counter() - t0) * 1000)
            except urllib.error.HTTPError as e:
                if e.code == 401:
                    lats.append((time.perf_counter() - t0) * 1000)
                    auth_h = e.headers.get("Www-Authenticate", "")
            except Exception:
                pass
        if not lats:
            return {"source_id": sid, "ok": False, "sync_info": "不可达", "error": "timeout"}
        repo, tag = dl.split(":", 1) if ":" in dl else (dl, "latest")
        full_repo = (prefix + "/" + repo) if (prefix and prefix != "v2") else repo
        headers = {
            "User-Agent": "MirrorPilot/1.0",
            "Accept": "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json"
        }
        if auth_h.lower().startswith("bearer"):
            params = dict(re.findall(r'(\w+)="([^"]*)"', auth_h))
            realm = params.get("realm")
            if realm:
                qs = "scope=repository:" + full_repo + ":pull"
                if params.get("service"):
                    qs = "service=" + params["service"] + "&" + qs
                try:
                    with urllib.request.urlopen(realm + "?" + qs, timeout=TIMEOUT, context=ctx) as tr:
                        td = json.loads(tr.read().decode("utf-8", "ignore"))
                        tok = td.get("token") or td.get("access_token")
                        if tok:
                            headers["Authorization"] = "Bearer " + tok
                except Exception:
                    pass
        try:
            mreq = urllib.request.Request(f"{host}/v2/{full_repo}/manifests/{tag}", headers=headers)
            t_d0 = time.perf_counter()
            with urllib.request.urlopen(mreq, timeout=TIMEOUT, context=ctx) as mr:
                raw = mr.read()
                dt = max(time.perf_counter() - t_d0, 0.001)
                mdata = json.loads(raw.decode("utf-8", "ignore"))
                dl_mbs = round((len(raw) / 1048576.0) / dt, 2)
                if "manifests" in mdata and mdata["manifests"]:
                    sd = mdata["manifests"][0].get("digest")
                    if sd:
                        sreq = urllib.request.Request(f"{host}/v2/{full_repo}/manifests/{sd}", headers=headers)
                        with urllib.request.urlopen(sreq, timeout=TIMEOUT, context=ctx) as sr:
                            mdata = json.loads(sr.read().decode("utf-8", "ignore"))
                layers = mdata.get("layers") or []
                bd = layers[0].get("digest") if layers else (mdata.get("config") or {}).get("digest")
                if bd:
                    breq = urllib.request.Request(f"{host}/v2/{full_repo}/blobs/{bd}", headers=headers)
                    t_b0 = time.perf_counter()
                    got = 0
                    with urllib.request.urlopen(breq, timeout=TIMEOUT, context=ctx) as br:
                        while got < MAX_BYTES:
                            chunk = br.read(65536)
                            if not chunk:
                                break
                            got += len(chunk)
                    bdt = max(time.perf_counter() - t_b0, 0.001)
                    if got > 0:
                        dl_mbs = round((got / 1048576.0) / bdt, 2)
                return {
                    "source_id": sid, "ok": True,
                    "latency_best_ms": round(min(lats), 1),
                    "latency_median_ms": round(statistics.median(lats), 1),
                    "download_mbs": dl_mbs, "sync_info": "✓ 可拉取"
                }
        except Exception as e:
            return {
                "source_id": sid, "ok": False,
                "latency_best_ms": round(min(lats), 1),
                "latency_median_ms": round(statistics.median(lats), 1),
                "sync_info": "拉取失败", "error": str(e)
            }
    # HTTP mode
    lats = []
    for _ in range(3):
        t0 = time.perf_counter()
        try:
            req = urllib.request.Request(probe, headers={"User-Agent": "MirrorPilot/1.0"})
            with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
                if 200 <= r.status < 400:
                    r.read(2048)
                    lats.append((time.perf_counter() - t0) * 1000)
        except Exception:
            pass
    if not lats:
        return {"source_id": sid, "ok": False, "sync_info": "失败", "error": "timeout"}
    dl_mbs = None
    try:
        t0 = time.perf_counter()
        req = urllib.request.Request(dl, headers={"User-Agent": "MirrorPilot/1.0"})
        got = 0
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
            while got < MAX_BYTES:
                chunk = r.read(65536)
                if not chunk:
                    break
                got += len(chunk)
        dt = max(time.perf_counter() - t0, 0.001)
        if got > 0:
            dl_mbs = round((got / 1048576.0) / dt, 2)
    except Exception:
        pass
    return {
        "source_id": sid, "ok": True,
        "latency_best_ms": round(min(lats), 1),
        "latency_median_ms": round(statistics.median(lats), 1),
        "download_mbs": dl_mbs, "sync_info": "✓ 正常"
    }

tasks = json.loads(sys.stdin.read())
out = []
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    for res in ex.map(test_one, tasks):
        out.append(res)
print(json.dumps(out, ensure_ascii=False))
"""


def run_speedtest(
    sources: List[MirrorSource],
    host: TargetHost,
    sub_option: str = "",
    on_progress: Optional[Callable[[SpeedResult], None]] = None,
    bypass_proxy: bool = True,
) -> Dict[str, SpeedResult]:
    """根据执行目标（本机或 SSH 远程 Linux）并发执行测速并计算综合排名."""
    results: Dict[str, SpeedResult] = {}

    if host.is_local:
        with ThreadPoolExecutor(max_workers=6) as pool:
            future_map = {
                pool.submit(test_single_source_local, src, sub_option, bypass_proxy): src
                for src in sources
            }
            for fut in as_completed(future_map):
                src = future_map[fut]
                try:
                    res = fut.result()
                except Exception as exc:
                    res = SpeedResult(source_id=src.id, ok=False, error=str(exc), tested_at=time.time())
                results[src.id] = res
                if on_progress:
                    on_progress(res)
        return compute_rankings(results)

    # 远程 Linux SSH 测速
    payload = []
    for src in sources:
        probe, dl, mode = resolve_urls(src, sub_option)
        payload.append({"id": src.id, "mode": mode, "probe": probe, "dl": dl})

    script_b64 = base64.b64encode(_REMOTE_PY_PROBE.encode("utf-8")).decode("ascii")
    payload_b64 = base64.b64encode(json.dumps(payload, ensure_ascii=False).encode("utf-8")).decode("ascii")
    cmd = (
        f"echo {payload_b64} | base64 -d | "
        f"python3 -c \"import base64; exec(base64.b64decode('{script_b64}').decode())\""
    )

    with SSHClientWrapper(host) as ssh:
        out = ssh.exec(cmd, sudo=False, timeout=90.0)
        if not out.ok:
            raise RuntimeError(f"远程测速失败 (需远端存在 python3): {out.stderr.strip() or out.stdout.strip()}")
        raw_list = json.loads(out.stdout.strip())
        now = time.time()
        for item in raw_list:
            res = SpeedResult(
                source_id=item["source_id"],
                latency_best_ms=item.get("latency_best_ms"),
                latency_median_ms=item.get("latency_median_ms"),
                download_mbs=item.get("download_mbs"),
                sync_info=item.get("sync_info", ""),
                ok=item.get("ok", False),
                error=item.get("error", ""),
                tested_at=now,
            )
            results[res.source_id] = res
            if on_progress:
                on_progress(res)

    return compute_rankings(results)
