from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from src.catalog import get_builtin_sources
from src.models import LOCAL_HOST, MirrorSource, SpeedResult, SubscriptionFeed, TargetHost
from src.updater import get_builtin_subscriptions


class ConfigStorage:
    """管理用户自定义源、SSH 主机列表及测速结果缓存."""

    def __init__(self, base_dir: Optional[Path] = None) -> None:
        if base_dir is None:
            base_dir = Path.home() / ".mirror-pilot"
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.sources_file = self.base_dir / "sources.json"
        self.hosts_file = self.base_dir / "hosts.json"
        self.cache_file = self.base_dir / "speed_cache.json"
        self.subs_file = self.base_dir / "subscriptions.json"

        self.sources: List[MirrorSource] = []
        self.hosts: List[TargetHost] = [LOCAL_HOST]
        self.subscriptions: List[SubscriptionFeed] = []
        # key: f"{host_id}:{tool}:{sub_option}" -> {source_id: SpeedResult}
        self.speed_cache: Dict[str, Dict[str, SpeedResult]] = {}

        self.load_all()

    def load_all(self) -> None:
        self._load_sources()
        self._load_hosts()
        self._load_subscriptions()
        self._load_cache()

    def _load_sources(self) -> None:
        builtins = get_builtin_sources()
        if not self.sources_file.exists():
            self.sources = builtins
            self.save_sources()
            return
        try:
            raw = json.loads(self.sources_file.read_text(encoding="utf-8"))
            loaded = [MirrorSource.from_dict(item) for item in raw]
            # 合并新增的内置源（按 id 与 url 去重，不覆盖用户已自定义源）
            existing_ids = {s.id for s in loaded}
            existing_urls = {(s.tool, s.url.rstrip("/").lower()) for s in loaded}
            added_builtin = False
            for b in builtins:
                norm_key = (b.tool, b.url.rstrip("/").lower())
                if b.id not in existing_ids and norm_key not in existing_urls:
                    loaded.append(b)
                    existing_ids.add(b.id)
                    existing_urls.add(norm_key)
                    added_builtin = True
            self.sources = loaded
            if added_builtin:
                self.save_sources()
        except Exception:
            self.sources = builtins

    def save_sources(self) -> None:
        data = [s.to_dict() for s in self.sources]
        self.sources_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def reset_builtin_sources(self, tool: Optional[str] = None) -> None:
        builtins = get_builtin_sources()
        if tool is None:
            self.sources = builtins
        else:
            keep = [s for s in self.sources if s.tool != tool]
            keep.extend([b for b in builtins if b.tool == tool])
            self.sources = keep
        self.save_sources()

    def get_sources(self, tool: str) -> List[MirrorSource]:
        return [s for s in self.sources if s.tool == tool and s.enabled]

    def get_all_sources(self, tool: str) -> List[MirrorSource]:
        return [s for s in self.sources if s.tool == tool]

    def upsert_source(self, source: MirrorSource) -> None:
        for i, s in enumerate(self.sources):
            if s.id == source.id:
                self.sources[i] = source
                self.save_sources()
                return
        self.sources.append(source)
        self.save_sources()

    def delete_source(self, source_id: str) -> None:
        self.sources = [s for s in self.sources if s.id != source_id]
        self.save_sources()

    def disable_sources(self, source_ids: List[str]) -> int:
        id_set = set(source_ids)
        count = 0
        for s in self.sources:
            if s.id in id_set and s.enabled:
                s.enabled = False
                count += 1
        if count:
            self.save_sources()
        return count

    def enable_all_sources(self, tool: str) -> int:
        count = 0
        for s in self.sources:
            if s.tool == tool and not s.enabled:
                s.enabled = True
                count += 1
        if count:
            self.save_sources()
        return count

    def merge_discovered_sources(self, new_sources: List[MirrorSource]) -> tuple[int, int]:
        """按 (tool, normalized_url) 增量合并在线发现的镜像源，返回 (added, updated)."""
        by_key = {(s.tool, s.url.rstrip("/").lower()): s for s in self.sources}
        added = 0
        updated = 0
        for ns in new_sources:
            key = (ns.tool, ns.url.rstrip("/").lower())
            if key in by_key:
                existing = by_key[key]
                # 如果原本被停用了，社区清单重新验证存活后自动重新启用
                if not existing.enabled:
                    existing.enabled = True
                    updated += 1
            else:
                self.sources.append(ns)
                by_key[key] = ns
                added += 1
        if added or updated:
            self.save_sources()
        return added, updated

    # ================= Subscriptions =================
    def _load_subscriptions(self) -> None:
        builtins = get_builtin_subscriptions()
        if not self.subs_file.exists():
            self.subscriptions = builtins
            self.save_subscriptions()
            return
        try:
            raw = json.loads(self.subs_file.read_text(encoding="utf-8"))
            loaded = [SubscriptionFeed.from_dict(item) for item in raw]
            existing_ids = {f.id for f in loaded}
            for b in builtins:
                if b.id not in existing_ids:
                    loaded.append(b)
            self.subscriptions = loaded
        except Exception:
            self.subscriptions = builtins

    def save_subscriptions(self) -> None:
        data = [f.to_dict() for f in self.subscriptions]
        self.subs_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def upsert_subscription(self, feed: SubscriptionFeed) -> None:
        for i, f in enumerate(self.subscriptions):
            if f.id == feed.id:
                self.subscriptions[i] = feed
                self.save_subscriptions()
                return
        self.subscriptions.append(feed)
        self.save_subscriptions()

    def delete_subscription(self, feed_id: str) -> None:
        self.subscriptions = [f for f in self.subscriptions if f.id != feed_id]
        self.save_subscriptions()

    def export_sources_json(self, path: Path, tool: Optional[str] = None) -> None:
        items = self.sources if tool is None else [s for s in self.sources if s.tool == tool]
        path.write_text(
            json.dumps([s.to_dict() for s in items], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def import_sources_json(self, path: Path) -> int:
        raw = json.loads(path.read_text(encoding="utf-8"))
        count = 0
        for item in raw:
            src = MirrorSource.from_dict(item)
            src.builtin = False
            self.upsert_source(src)
            count += 1
        return count

    # ================= SSH Hosts =================
    def _load_hosts(self) -> None:
        self.hosts = [LOCAL_HOST]
        if not self.hosts_file.exists():
            return
        try:
            raw = json.loads(self.hosts_file.read_text(encoding="utf-8"))
            for item in raw:
                h = TargetHost.from_dict(item)
                if not h.is_local:
                    self.hosts.append(h)
        except Exception:
            pass

    def save_hosts(self) -> None:
        remote = [h.to_dict() for h in self.hosts if not h.is_local]
        self.hosts_file.write_text(json.dumps(remote, ensure_ascii=False, indent=2), encoding="utf-8")

    def get_host(self, host_id: str) -> TargetHost:
        for h in self.hosts:
            if h.id == host_id:
                return h
        return LOCAL_HOST

    def upsert_host(self, host: TargetHost) -> None:
        if host.is_local:
            return
        for i, h in enumerate(self.hosts):
            if h.id == host.id:
                self.hosts[i] = host
                self.save_hosts()
                return
        self.hosts.append(host)
        self.save_hosts()

    def delete_host(self, host_id: str) -> None:
        self.hosts = [h for h in self.hosts if h.is_local or h.id != host_id]
        self.save_hosts()

    # ================= Speed Cache =================
    def _load_cache(self) -> None:
        if not self.cache_file.exists():
            return
        try:
            raw = json.loads(self.cache_file.read_text(encoding="utf-8"))
            self.speed_cache = {
                k: {sid: SpeedResult.from_dict(v) for sid, v in bucket.items()}
                for k, bucket in raw.items()
            }
        except Exception:
            self.speed_cache = {}

    def save_cache(self) -> None:
        raw = {
            k: {sid: res.to_dict() for sid, res in bucket.items()}
            for k, bucket in self.speed_cache.items()
        }
        self.cache_file.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    def cache_key(self, host_id: str, tool: str, sub_option: str = "") -> str:
        return f"{host_id}:{tool}:{sub_option}"

    def get_cached_results(self, host_id: str, tool: str, sub_option: str = "") -> Dict[str, SpeedResult]:
        return dict(self.speed_cache.get(self.cache_key(host_id, tool, sub_option), {}))

    def set_cached_results(
        self, host_id: str, tool: str, sub_option: str, results: Dict[str, SpeedResult]
    ) -> None:
        self.speed_cache[self.cache_key(host_id, tool, sub_option)] = dict(results)
        self.save_cache()
