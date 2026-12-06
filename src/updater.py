from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from src.models import MirrorSource, SubscriptionFeed

DEFAULT_FETCH_TIMEOUT = 10.0
USER_AGENT = "MirrorPilot/1.1 (+https://github.com)"

FALLBACK_GH_PROXIES = [
    "https://ghfast.top/",
    "https://ghproxy.net/",
    "https://cdn.gh-proxy.org/",
    "https://gh-proxy.com/",
]


def get_builtin_subscriptions() -> List[SubscriptionFeed]:
    """内置高活跃度公开社区镜像源巡检清单（免用户手动查找）."""
    return [
        SubscriptionFeed(
            id="sub-goodrain-docker",
            name="Goodrain Docker 镜像精选 (社区 JSON)",
            tool="docker",
            url="https://cdn.jsdelivr.net/gh/goodrain/docker-mirrors@main/mirrors.json",
            parser="goodrain_docker",
        ),
        SubscriptionFeed(
            id="sub-dongyubin-docker",
            name="dongyubin/DockerHub 自动巡检清单",
            tool="docker",
            url="https://cdn.jsdelivr.net/gh/dongyubin/DockerHub@main/README.md",
            parser="dockerhub_md",
        ),
        SubscriptionFeed(
            id="sub-mirrorhub-github",
            name="MirrorHub 实时可用 GitHub 节点 (MIT)",
            tool="github",
            url="https://cdn.jsdelivr.net/gh/mihsian77/MirrorHub@main/active-nodes.json",
            parser="mirrorhub_github",
        ),
    ]


@dataclass
class FeedUpdateReport:
    feed_id: str
    feed_name: str
    ok: bool
    fetched_count: int = 0
    added_count: int = 0
    updated_count: int = 0
    via_url: str = ""
    error: str = ""


def _build_candidate_urls(url: str, extra_gh_proxies: Optional[List[str]] = None) -> List[str]:
    """为 GitHub / jsDelivr 订阅链接构造多通道回退地址列表，防止国内拉取失败."""
    candidates = [url]
    # cdn.jsdelivr.net/gh/owner/repo@branch/path -> fastly.jsdelivr.net + raw.githubusercontent.com + ghproxy
    m_jsd = re.match(r"^https?://cdn\.jsdelivr\.net/gh/([^/]+)/([^/@]+)@([^/]+)/(.+)$", url)
    raw_url: Optional[str] = None
    if m_jsd:
        owner, repo, branch, path = m_jsd.groups()
        candidates.append(f"https://fastly.jsdelivr.net/gh/{owner}/{repo}@{branch}/{path}")
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
    elif "raw.githubusercontent.com/" in url or "github.com/" in url:
        raw_url = url

    if raw_url:
        proxies = list(extra_gh_proxies or []) + FALLBACK_GH_PROXIES
        seen = set(candidates)
        for p in proxies:
            p = p.strip()
            if not p:
                continue
            if not p.endswith("/"):
                p += "/"
            u = f"{p}{raw_url}"
            if u not in seen:
                candidates.append(u)
                seen.add(u)
        if raw_url not in seen:
            candidates.append(raw_url)

    return candidates


def fetch_text_with_fallback(url: str, extra_gh_proxies: Optional[List[str]] = None) -> Tuple[str, str]:
    """按多通道顺序尝试拉取文本，返回 (text, succeeded_url)."""
    candidates = _build_candidate_urls(url, extra_gh_proxies)
    last_err = ""
    with httpx.Client(timeout=DEFAULT_FETCH_TIMEOUT, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as client:
        for cand in candidates:
            try:
                resp = client.get(cand)
                if resp.status_code == 200 and resp.text.strip():
                    return resp.text, cand
                last_err = f"HTTP {resp.status_code} ({cand})"
            except Exception as exc:
                last_err = f"{exc} ({cand})"
    raise RuntimeError(f"所有通道拉取失败: {last_err}")


def _make_id(tool: str, url: str) -> str:
    h = hashlib.md5(f"{tool}:{url.rstrip('/').lower()}".encode("utf-8")).hexdigest()[:8]
    return f"sub-{tool}-{h}"


def _domain_name(url: str) -> str:
    parsed = urlparse(url)
    return parsed.netloc or url.replace("https://", "").replace("http://", "").strip("/")


def parse_feed_content(feed: SubscriptionFeed, text: str) -> List[MirrorSource]:
    """将订阅内容解析为 MirrorSource 列表."""
    parser = feed.parser
    if parser == "auto":
        stripped = text.lstrip()
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                obj = json.loads(text)
                if isinstance(obj, list):
                    parser = "mirrorpilot_json"
                elif isinstance(obj, dict):
                    if "nodes" in obj and obj.get("source") == "MirrorHub":
                        parser = "mirrorhub_github"
                    elif "mirrors" in obj:
                        parser = "goodrain_docker"
                    elif "sources" in obj:
                        parser = "mirrorpilot_json"
                    else:
                        parser = "plain_urls"
            except Exception:
                parser = "plain_urls"
        else:
            parser = "dockerhub_md" if feed.tool == "docker" else "plain_urls"

    results: List[MirrorSource] = []
    seen_urls: set[str] = set()

    def add_source(tool: str, name: str, url: str, note: str = "", extra: Optional[dict] = None) -> None:
        clean = url.strip()
        if not clean.startswith(("http://", "https://")):
            return
        if tool == "github":
            clean = clean.rstrip("/") + "/"
        else:
            clean = clean.rstrip("/")
        norm = clean.lower()
        if norm in seen_urls:
            return
        seen_urls.add(norm)
        results.append(
            MirrorSource(
                id=_make_id(tool, clean),
                tool=tool,
                name=name.strip() or _domain_name(clean),
                url=clean,
                extra=extra or {},
                builtin=False,
                enabled=True,
                note=note or f"来自订阅: {feed.name}",
            )
        )

    if parser == "goodrain_docker":
        data = json.loads(text)
        for item in data.get("mirrors", []):
            if isinstance(item, str):
                add_source("docker", _domain_name(item), item, "来自 Goodrain 社区清单")
            elif isinstance(item, dict) and item.get("url"):
                u = item["url"]
                note = item.get("note", "")
                name = f"{note} ({_domain_name(u)})" if note else _domain_name(u)
                add_source("docker", name, u, f"来自订阅: {feed.name}")
        return results

    if parser == "mirrorhub_github":
        data = json.loads(text)
        for node in data.get("nodes", []):
            if not isinstance(node, dict):
                continue
            caps = node.get("capabilities") or []
            # 只保留支持 release 或 raw 下载的通用代理节点
            if caps and not ("release" in caps or "raw" in caps):
                continue
            domain = (node.get("domain") or "").strip()
            url = (node.get("url") or (f"https://{domain}" if domain else "")).strip()
            if not url:
                continue
            name = domain or node.get("name") or _domain_name(url)
            add_source("github", name, url, "节点由 MirrorHub 提供 (自动巡检)")
        return results

    if parser == "dockerhub_md":
        # 1. 优先提取 "registry-mirrors": [ ... ] 中的所有 URL
        for m in re.finditer(r'"registry-mirrors"\s*:\s*\[(.*?)\]', text, flags=re.DOTALL):
            for u in re.findall(r'https?://[a-zA-Z0-9._:-]+', m.group(1)):
                if "example" not in u and "your-" not in u:
                    add_source("docker", _domain_name(u), u, "来自 dongyubin/DockerHub 推荐")
        # 2. 补充提取 Markdown 表格中的反引号域名（如 `docker.1ms.run` / `https://...`）
        for line in text.splitlines():
            if "|" not in line:
                continue
            if any(bad in line for bad in ("失效", "停服", "不可用", "❌", "需登录")):
                continue
            for m in re.finditer(r'`((?:https?://)?[a-zA-Z0-9-]+\.[a-zA-Z0-9.-]+)`', line):
                raw_d = m.group(1)
                if any(skip in raw_d for skip in ("github.com", "wangdu.site", "docker.com", "aliyun.com", "daocloud.io/docs")):
                    continue
                if any(k in raw_d for k in ("docker", "hub.", "mirror", "proxy", "registry", "1ms", "1panel", "xuanyuan", "rat.dev", "unsee", "vvvv", "cr.")):
                    u = raw_d if raw_d.startswith("http") else f"https://{raw_d}"
                    add_source("docker", _domain_name(u), u, "来自 dongyubin/DockerHub 表格")
        return results

    if parser == "mirrorpilot_json":
        data = json.loads(text)
        items = data if isinstance(data, list) else data.get("sources", [])
        for item in items:
            if isinstance(item, dict) and item.get("url"):
                tool = item.get("tool") or (feed.tool if feed.tool != "all" else "docker")
                add_source(
                    tool,
                    item.get("name") or _domain_name(item["url"]),
                    item["url"],
                    item.get("note", f"来自订阅: {feed.name}"),
                    extra=item.get("extra", {}),
                )
        return results

    # plain_urls 兜底：每行一个 URL 或任意文本提取 https://...
    target_tool = feed.tool if feed.tool != "all" else "docker"
    for u in re.findall(r'https?://[a-zA-Z0-9._:/-]+', text):
        if any(skip in u for skip in ("github.com/", "jsdelivr.net/", "example.com")):
            continue
        add_source(target_tool, _domain_name(u), u, f"来自订阅: {feed.name}")
    return results


def sync_subscriptions(
    feeds: List[SubscriptionFeed],
    merge_fn,
    extra_gh_proxies: Optional[List[str]] = None,
) -> List[FeedUpdateReport]:
    """顺序/并发拉取启用的订阅清单并增量合并到本地源库."""
    reports: List[FeedUpdateReport] = []
    for feed in feeds:
        if not feed.enabled:
            continue
        try:
            text, via = fetch_text_with_fallback(feed.url, extra_gh_proxies=extra_gh_proxies)
            parsed = parse_feed_content(feed, text)
            added, updated = merge_fn(parsed)
            feed.last_updated = time.time()
            feed.last_status = f"成功 · 发现 {len(parsed)} 个，新增 {added} 个"
            reports.append(
                FeedUpdateReport(
                    feed_id=feed.id,
                    feed_name=feed.name,
                    ok=True,
                    fetched_count=len(parsed),
                    added_count=added,
                    updated_count=updated,
                    via_url=via,
                )
            )
        except Exception as exc:
            feed.last_status = f"失败 · {str(exc)[:60]}"
            reports.append(
                FeedUpdateReport(
                    feed_id=feed.id,
                    feed_name=feed.name,
                    ok=False,
                    error=str(exc),
                )
            )
    return reports


def _parse_semver(tag: str) -> Tuple[int, ...]:
    nums = re.findall(r"\d+", tag)
    return tuple(int(n) for n in nums[:3]) if nums else (0,)


def check_latest_release(current_version: str, repo: str = "xiaoyuyuaner/mirror-pilot") -> Optional[Tuple[str, str]]:
    """检查 GitHub Releases 最新版本；若有新版本返回 (latest_tag, html_url)，否则返回 None."""
    api_url = f"https://api.github.com/repos/{repo}/releases/latest"
    try:
        with httpx.Client(timeout=5.0, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as client:
            resp = client.get(api_url)
            if resp.status_code != 200:
                return None
            data = resp.json()
            tag = (data.get("tag_name") or "").strip()
            html_url = (data.get("html_url") or f"https://github.com/{repo}/releases").strip()
            if tag and _parse_semver(tag) > _parse_semver(current_version):
                return tag, html_url
    except Exception:
        return None
    return None
