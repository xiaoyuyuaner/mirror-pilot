from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import httpx
from PySide6.QtCore import QThread, Signal

from src.applier import ApplyPlan, execute_apply_plan
from src.models import MirrorSource, SpeedResult, SubscriptionFeed, TargetHost
from src.speedtest import run_speedtest
from src.ssh_client import SSHClientWrapper
from src.storage import ConfigStorage
from src.updater import FeedUpdateReport, check_latest_release, sync_subscriptions


class SpeedTestWorker(QThread):
    progress = Signal(object)  # SpeedResult
    finished_all = Signal(dict)  # Dict[str, SpeedResult]
    failed = Signal(str)

    def __init__(
        self,
        sources: List[MirrorSource],
        host: TargetHost,
        sub_option: str = "",
        bypass_proxy: bool = True,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.sources = sources
        self.host = host
        self.sub_option = sub_option
        self.bypass_proxy = bypass_proxy

    def run(self) -> None:
        try:
            results = run_speedtest(
                sources=self.sources,
                host=self.host,
                sub_option=self.sub_option,
                on_progress=lambda r: self.progress.emit(r),
                bypass_proxy=self.bypass_proxy,
            )
            self.finished_all.emit(results)
        except Exception as exc:
            self.failed.emit(str(exc))


class ApplyWorker(QThread):
    completed = Signal(bool, str)

    def __init__(self, plan: ApplyPlan, host: TargetHost, parent=None) -> None:
        super().__init__(parent)
        self.plan = plan
        self.host = host

    def run(self) -> None:
        ok, msg = execute_apply_plan(self.plan, self.host)
        self.completed.emit(ok, msg)


class SSHCommandWorker(QThread):
    completed = Signal(bool, str)

    def __init__(self, host: TargetHost, script: str, sudo: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.host = host
        self.script = script
        self.sudo = sudo

    def run(self) -> None:
        try:
            with SSHClientWrapper(self.host) as ssh:
                out = ssh.exec(self.script, sudo=self.sudo, timeout=600.0)
                if out.ok:
                    self.completed.emit(True, out.stdout.strip() or "执行成功")
                else:
                    self.completed.emit(False, out.stderr.strip() or out.stdout.strip() or f"exit={out.exit_code}")
        except Exception as exc:
            self.completed.emit(False, str(exc))


class SSHTestWorker(QThread):
    completed = Signal(bool, str)

    def __init__(self, host: TargetHost, parent=None) -> None:
        super().__init__(parent)
        self.host = host

    def run(self) -> None:
        ok, msg = SSHClientWrapper(self.host).test_connection()
        self.completed.emit(ok, msg)


class FileDownloadWorker(QThread):
    progress = Signal(int, int)  # downloaded_bytes, total_bytes
    completed = Signal(bool, str)

    def __init__(self, url: str, save_path: Path, parent=None) -> None:
        super().__init__(parent)
        self.url = url
        self.save_path = save_path

    def run(self) -> None:
        try:
            self.save_path.parent.mkdir(parents=True, exist_ok=True)
            with httpx.Client(timeout=30.0, follow_redirects=True) as client:
                with client.stream("GET", self.url) as resp:
                    if resp.status_code >= 400:
                        self.completed.emit(False, f"下载失败: HTTP {resp.status_code}")
                        return
                    total = int(resp.headers.get("content-length", 0) or 0)
                    got = 0
                    with open(self.save_path, "wb") as f:
                        for chunk in resp.iter_bytes(chunk_size=65536):
                            if self.isInterruptionRequested():
                                self.completed.emit(False, "已取消下载")
                                return
                            f.write(chunk)
                            got += len(chunk)
                            self.progress.emit(got, total)
            self.completed.emit(True, f"已保存至 {self.save_path}")
        except Exception as exc:
            self.completed.emit(False, f"下载异常: {exc}")


class SubscriptionUpdateWorker(QThread):
    finished_reports = Signal(list)  # List[FeedUpdateReport]
    failed = Signal(str)

    def __init__(
        self,
        storage: ConfigStorage,
        feeds: List[SubscriptionFeed],
        extra_gh_proxies: List[str] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.feeds = feeds
        self.extra_gh_proxies = extra_gh_proxies or []

    def run(self) -> None:
        try:
            reports = sync_subscriptions(
                feeds=self.feeds,
                merge_fn=self.storage.merge_discovered_sources,
                extra_gh_proxies=self.extra_gh_proxies,
            )
            self.storage.save_subscriptions()
            self.finished_reports.emit(reports)
        except Exception as exc:
            self.failed.emit(str(exc))


class AppVersionCheckWorker(QThread):
    update_available = Signal(str, str)  # latest_tag, html_url

    def __init__(self, current_version: str, parent=None) -> None:
        super().__init__(parent)
        self.current_version = current_version

    def run(self) -> None:
        info = check_latest_release(self.current_version)
        if info:
            self.update_available.emit(info[0], info[1])
