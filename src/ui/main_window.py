from __future__ import annotations

import time
from typing import Dict, List, Optional

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src import __version__
from src.applier import build_apply_plan, detect_current_source
from src.models import ECOSYSTEMS, LOCAL_HOST, TOOL_META, MirrorSource, SpeedResult, TargetHost
from src.speedtest import resolve_urls
from src.storage import ConfigStorage
from src.ui.dialogs import (
    ApplyPreviewDialog,
    GitHubDownloadDialog,
    ImagePullerDialog,
    SSHHostManagerDialog,
    SourceManagerDialog,
    SubscriptionUpdateDialog,
)
from src.ui.icons import get_app_icon, get_icon
from src.ui.workers import AppVersionCheckWorker, SpeedTestWorker

CIRCLED_NUMS = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨", "⑩", "⑪", "⑫"]


def _format_relative_time(ts: float) -> str:
    if not ts:
        return "尚未测速"
    diff = max(0, int(time.time() - ts))
    if diff < 60:
        return f"{diff}s 前"
    if diff < 3600:
        return f"{diff // 60}m 前"
    if diff < 86400:
        return f"{diff // 3600}h 前"
    return f"{diff // 86400}d 前"


class MainWindow(QMainWindow):
    def __init__(self, storage: Optional[ConfigStorage] = None) -> None:
        super().__init__()
        self.storage = storage or ConfigStorage()

        self.current_eco_id: str = ECOSYSTEMS[0]["id"]
        self.current_tool_id: str = ECOSYSTEMS[0]["tools"][0]["id"]
        self.current_host: TargetHost = LOCAL_HOST
        self.current_results: Dict[str, SpeedResult] = {}
        self.displayed_sources: List[MirrorSource] = []
        self._speed_worker: Optional[SpeedTestWorker] = None
        self._ver_worker: Optional[AppVersionCheckWorker] = None

        self.eco_buttons: Dict[str, QPushButton] = {}
        self.tool_buttons: Dict[str, QPushButton] = {}

        self.setWindowTitle(f"MirrorPilot v{__version__} — 全能镜像源测速切换器")
        self.setWindowIcon(get_app_icon())
        self.resize(1100, 690)
        self.setMinimumSize(960, 590)

        self._build_ui()
        self._refresh_hosts_combo()
        self._select_ecosystem(self.current_eco_id, self.current_tool_id)
        self._check_app_update_async()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(14, 12, 14, 10)
        main_layout.setSpacing(10)

        # ================= 1. 顶部导航与执行目标栏 =================
        top_card = QWidget()
        top_card.setObjectName("TopBar")
        top_v = QVBoxLayout(top_card)
        top_v.setContentsMargins(12, 10, 12, 10)
        top_v.setSpacing(8)

        # 第一行：生态分段 + 右侧执行目标 SSH 切换
        row1 = QHBoxLayout()
        row1.setSpacing(6)
        row1.addWidget(QLabel("生态:"))
        for eco in ECOSYSTEMS:
            btn = QPushButton(eco["name"])
            btn.setProperty("segment", True)
            btn.setIcon(get_icon(eco["id"], "#4B5563", 15))
            btn.setIconSize(QSize(15, 15))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, eid=eco["id"]: self._select_ecosystem(eid))
            self.eco_buttons[eco["id"]] = btn
            row1.addWidget(btn)

        row1.addStretch()

        row1.addWidget(QLabel("执行目标:"))
        self.host_combo = QComboBox()
        self.host_combo.setMinimumWidth(220)
        self.host_combo.setIconSize(QSize(15, 15))
        self.host_combo.currentIndexChanged.connect(self._on_host_changed)
        row1.addWidget(self.host_combo)

        manage_host_btn = QPushButton("SSH 主机...")
        manage_host_btn.setObjectName("SecondaryBtn")
        manage_host_btn.setIcon(get_icon("server", "#374151", 15))
        manage_host_btn.setIconSize(QSize(15, 15))
        manage_host_btn.clicked.connect(self._open_ssh_manager)
        row1.addWidget(manage_host_btn)
        top_v.addLayout(row1)

        # 第二行：工具切换按钮 + 快捷功能按钮
        row2 = QHBoxLayout()
        row2.setSpacing(6)
        row2.addWidget(QLabel("工具:"))
        self.tools_container = QHBoxLayout()
        self.tools_container.setSpacing(6)
        row2.addLayout(self.tools_container)
        row2.addStretch()

        self.puller_btn = QPushButton("镜像加速拉取器")
        self.puller_btn.setObjectName("AccentBtn")
        self.puller_btn.setIcon(get_icon("puller", "#1D4ED8", 15))
        self.puller_btn.setIconSize(QSize(15, 15))
        self.puller_btn.clicked.connect(self._open_image_puller)
        row2.addWidget(self.puller_btn)

        self.gh_dl_btn = QPushButton("GitHub 极速下载")
        self.gh_dl_btn.setObjectName("AccentBtn")
        self.gh_dl_btn.setIcon(get_icon("github", "#1D4ED8", 15))
        self.gh_dl_btn.setIconSize(QSize(15, 15))
        self.gh_dl_btn.clicked.connect(self._open_github_downloader)
        row2.addWidget(self.gh_dl_btn)

        top_v.addLayout(row2)
        main_layout.addWidget(top_card)

        # ================= 2. 当前源状态栏 + 子选项 =================
        status_card = QWidget()
        status_card.setObjectName("StatusCard")
        s_row = QHBoxLayout(status_card)
        s_row.setContentsMargins(12, 8, 12, 8)
        s_row.setSpacing(10)

        link_icon_lbl = QLabel()
        link_icon_lbl.setPixmap(get_icon("link", "#2563EB", 15).pixmap(15, 15))
        s_row.addWidget(link_icon_lbl)
        s_row.addWidget(QLabel("当前源"))
        self.current_source_lbl = QLabel("检测中...")
        self.current_source_lbl.setObjectName("CurrentUrl")
        self.current_source_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        s_row.addWidget(self.current_source_lbl, 1)

        self.sub_option_lbl = QLabel("选项:")
        self.sub_option_combo = QComboBox()
        self.sub_option_combo.setMinimumWidth(250)
        self.sub_option_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.sub_option_combo.currentIndexChanged.connect(self._on_sub_option_changed)
        s_row.addWidget(self.sub_option_lbl)
        s_row.addWidget(self.sub_option_combo)
        main_layout.addWidget(status_card)

        # ================= 3. 测速主卡片与表格 =================
        table_card = QWidget()
        table_card.setObjectName("TableCard")
        t_v = QVBoxLayout(table_card)
        t_v.setContentsMargins(12, 10, 12, 10)
        t_v.setSpacing(8)

        t_header = QHBoxLayout()
        gauge_icon_lbl = QLabel()
        gauge_icon_lbl.setPixmap(get_icon("speedtest", "#2563EB", 17).pixmap(17, 17))
        t_header.addWidget(gauge_icon_lbl)
        title_lbl = QLabel("镜像源测速")
        title_lbl.setObjectName("SectionTitle")
        self.rule_hint_lbl = QLabel("")
        self.rule_hint_lbl.setObjectName("SubHint")
        t_header.addWidget(title_lbl)
        t_header.addWidget(self.rule_hint_lbl)
        t_header.addStretch()

        self.bypass_proxy_chk = QCheckBox("直连测速(忽略代理)")
        self.bypass_proxy_chk.setChecked(True)
        self.bypass_proxy_chk.setToolTip("本机测速时忽略系统代理/VPN，防止测速结果失真")
        t_header.addWidget(self.bypass_proxy_chk)

        self.only_ok_chk = QCheckBox("仅看可用源")
        self.only_ok_chk.toggled.connect(self._render_table)
        t_header.addWidget(self.only_ok_chk)

        self.hide_failed_btn = QPushButton("停用失效源")
        self.hide_failed_btn.setObjectName("SecondaryBtn")
        self.hide_failed_btn.setIcon(get_icon("clean", "#6B7280", 14))
        self.hide_failed_btn.setIconSize(QSize(14, 14))
        self.hide_failed_btn.setToolTip("停用本次测速失败的源，下次不再参与测速（可在管理源中恢复）")
        self.hide_failed_btn.setEnabled(False)
        self.hide_failed_btn.clicked.connect(self._disable_failed_sources)
        t_header.addWidget(self.hide_failed_btn)
        t_v.addLayout(t_header)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        t_v.addWidget(self.progress_bar)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["排名", "源名称", "地址", "延迟 ms (快/中位)", "下载 MB/s", "同步 / 存活", "状态"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(False)
        self.table.setShowGrid(False)
        self.table.itemSelectionChanged.connect(self._update_action_buttons)
        self.table.cellDoubleClicked.connect(lambda _r, _c: self._apply_selected())

        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)

        t_v.addWidget(self.table, 1)
        main_layout.addWidget(table_card, 1)

        # ================= 4. 底部操作栏 =================
        footer_row = QHBoxLayout()
        footer_row.setSpacing(8)

        self.start_btn = QPushButton("开始测速")
        self.start_btn.setObjectName("PrimaryBtn")
        self.start_btn.setIcon(get_icon("speedtest", "#FFFFFF", 15))
        self.start_btn.setIconSize(QSize(15, 15))
        self.start_btn.clicked.connect(self._start_speedtest)

        self.use_fastest_btn = QPushButton("使用最快源")
        self.use_fastest_btn.setObjectName("SecondaryBtn")
        self.use_fastest_btn.setIcon(get_icon("fastest", "#2563EB", 15))
        self.use_fastest_btn.setIconSize(QSize(15, 15))
        self.use_fastest_btn.setEnabled(False)
        self.use_fastest_btn.clicked.connect(self._apply_fastest)

        self.use_selected_btn = QPushButton("切换到选中源")
        self.use_selected_btn.setObjectName("SecondaryBtn")
        self.use_selected_btn.setIcon(get_icon("switch", "#374151", 15))
        self.use_selected_btn.setIconSize(QSize(15, 15))
        self.use_selected_btn.setEnabled(False)
        self.use_selected_btn.clicked.connect(self._apply_selected)

        self.manage_src_btn = QPushButton("管理源")
        self.manage_src_btn.setObjectName("SecondaryBtn")
        self.manage_src_btn.setIcon(get_icon("manage", "#374151", 15))
        self.manage_src_btn.setIconSize(QSize(15, 15))
        self.manage_src_btn.clicked.connect(self._open_source_manager)

        self.update_src_btn = QPushButton("检查最新源")
        self.update_src_btn.setObjectName("AccentBtn")
        self.update_src_btn.setIcon(get_icon("update", "#1D4ED8", 15))
        self.update_src_btn.setIconSize(QSize(15, 15))
        self.update_src_btn.setToolTip("从内置开源社区巡检清单或自定义订阅自动同步最新可用镜像源")
        self.update_src_btn.clicked.connect(self._open_subscription_updater)

        footer_row.addWidget(self.start_btn)
        footer_row.addWidget(self.use_fastest_btn)
        footer_row.addWidget(self.use_selected_btn)
        footer_row.addWidget(self.manage_src_btn)
        footer_row.addWidget(self.update_src_btn)
        footer_row.addStretch()

        self.last_test_lbl = QLabel("上次测速 · 尚未测速")
        self.last_test_lbl.setObjectName("SubHint")
        footer_row.addWidget(self.last_test_lbl)

        main_layout.addLayout(footer_row)

        self.meta_lbl = QLabel(f"MirrorPilot v{__version__} · 支持本机 & SSH 远程 Linux 测速与一键配置")
        self.meta_lbl.setObjectName("SubHint")
        self.meta_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.meta_lbl.setOpenExternalLinks(True)
        main_layout.addWidget(self.meta_lbl)

    # ================= 状态切换 =================
    def _refresh_hosts_combo(self) -> None:
        prev_id = self.current_host.id
        self.host_combo.blockSignals(True)
        self.host_combo.clear()
        idx_to_select = 0
        for i, h in enumerate(self.storage.hosts):
            h_icon = get_icon("local", "#2563EB", 15) if h.is_local else get_icon("server", "#059669", 15)
            self.host_combo.addItem(h_icon, h.display_name, h.id)
            if h.id == prev_id:
                idx_to_select = i
        self.host_combo.setCurrentIndex(idx_to_select)
        self.current_host = self.storage.get_host(self.host_combo.currentData())
        self.host_combo.blockSignals(False)

    def _on_host_changed(self) -> None:
        hid = self.host_combo.currentData()
        if not hid:
            return
        self.current_host = self.storage.get_host(hid)
        self._load_tool_view()

    def _select_ecosystem(self, eco_id: str, target_tool: Optional[str] = None) -> None:
        self.current_eco_id = eco_id
        for eid, btn in self.eco_buttons.items():
            active = eid == eco_id
            btn.setProperty("active", active)
            btn.setIcon(get_icon(eid, "#FFFFFF" if active else "#4B5563", 15))
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        # 清空并重建子工具按钮
        while self.tools_container.count():
            item = self.tools_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.tool_buttons.clear()

        eco = next(e for e in ECOSYSTEMS if e["id"] == eco_id)
        for tool in eco["tools"]:
            tbtn = QPushButton(tool["name"])
            tbtn.setProperty("segment", True)
            tbtn.setIcon(get_icon(tool["id"], "#4B5563", 15))
            tbtn.setIconSize(QSize(15, 15))
            tbtn.setCursor(Qt.CursorShape.PointingHandCursor)
            tbtn.clicked.connect(lambda _=False, tid=tool["id"]: self._select_tool(tid))
            self.tool_buttons[tool["id"]] = tbtn
            self.tools_container.addWidget(tbtn)

        first_tool = target_tool or eco["tools"][0]["id"]
        self._select_tool(first_tool)

    def _select_tool(self, tool_id: str) -> None:
        self.current_tool_id = tool_id
        for tid, btn in self.tool_buttons.items():
            active = tid == tool_id
            btn.setProperty("active", active)
            btn.setIcon(get_icon(tid, "#FFFFFF" if active else "#4B5563", 15))
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        meta = TOOL_META[tool_id]
        self.sub_option_lbl.setText(f"{meta['sub_option_label']}:")
        self.sub_option_combo.blockSignals(True)
        self.sub_option_combo.clear()
        self.sub_option_combo.addItems(meta["sub_options"])
        self.sub_option_combo.blockSignals(False)

        self._load_tool_view()

    def _on_sub_option_changed(self) -> None:
        self._load_tool_view()

    def _current_sub_option(self) -> str:
        return self.sub_option_combo.currentText()

    def _load_tool_view(self) -> None:
        tool = self.current_tool_id
        meta = TOOL_META[tool]
        sub_opt = self._current_sub_option()

        target_tag = "本机网络" if self.current_host.is_local else f"远端 {self.current_host.name} 网络"
        sub_tag = f"{sub_opt} · " if sub_opt and tool in ("rpm", "apt", "alpine", "k8s", "docker") else ""
        self.rule_hint_lbl.setText(
            f"{sub_tag}排名 = 延迟 70% + 下载 30% · {meta['probe_label']} · [{target_tag}]"
        )
        self.current_source_lbl.setText(detect_current_source(tool, self.current_host))

        self.current_results = self.storage.get_cached_results(self.current_host.id, tool, sub_opt)
        self._render_table()

    # ================= 表格渲染 =================
    def _sorted_sources(self) -> List[MirrorSource]:
        sources = self.storage.get_sources(self.current_tool_id)
        sub_opt = self._current_sub_option()
        # 切换发行版 / 上游仓库时，自动过滤掉明确不支持当前选项的源
        if self.current_tool_id in ("rpm", "apt", "k8s"):
            sources = [s for s in sources if resolve_urls(s, sub_opt)[2] != "unsupported"]

        if not self.current_results:
            return sources

        if self.only_ok_chk.isChecked():
            sources = [
                s for s in sources
                if (s.id not in self.current_results) or self.current_results[s.id].ok
            ]

        def sort_key(s: MirrorSource):
            r = self.current_results.get(s.id)
            if r and r.ok and r.rank is not None:
                return (0, r.rank, s.name)
            if r and not r.ok:
                return (2, 999, s.name)
            return (1, 500, s.name)

        return sorted(sources, key=sort_key)

    def _render_table(self) -> None:
        self.displayed_sources = self._sorted_sources()
        self.table.setRowCount(len(self.displayed_sources))

        latest_ts = 0.0
        fastest_src: Optional[MirrorSource] = None

        for row, src in enumerate(self.displayed_sources):
            res = self.current_results.get(src.id)
            if res and res.tested_at > latest_ts:
                latest_ts = res.tested_at
            if res and res.ok and res.rank == 1:
                fastest_src = src

            # 0. 排名
            if res and res.rank is not None:
                rank_text = CIRCLED_NUMS[res.rank - 1] if res.rank <= len(CIRCLED_NUMS) else str(res.rank)
            else:
                rank_text = "-"
            rank_item = QTableWidgetItem(rank_text)
            rank_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # 1. 源名称
            name_item = QTableWidgetItem(src.name)

            # 2. 地址（按当前所选发行版 / 上游动态展示真实仓库地址）
            display_url = src.url or "官方直连"
            sub_opt = self._current_sub_option()
            if src.tool == "k8s":
                mapped = src.extra.get("registry_map", {}).get(sub_opt)
                display_url = f"https://{mapped}" if mapped and not mapped.startswith("http") else (mapped or "（不支持此上游）")
            elif src.tool in ("rpm", "apt", "alpine"):
                probe_u, _, mode = resolve_urls(src, sub_opt)
                if mode != "unsupported" and probe_u:
                    display_url = (
                        probe_u.replace("/repodata/repomd.xml", "/")
                        .replace("/InRelease", "/")
                        .replace("/Release", "/")
                        .replace("/APKINDEX.tar.gz", "/")
                    )
            url_item = QTableWidgetItem(display_url)

            # 3. 延迟
            if res and res.latency_best_ms is not None and res.latency_median_ms is not None:
                lat_text = f"{int(round(res.latency_best_ms))} / {int(round(res.latency_median_ms))}"
            else:
                lat_text = "-"
            lat_item = QTableWidgetItem(lat_text)
            lat_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # 4. 下载 MB/s
            dl_text = f"{res.download_mbs:.1f}" if (res and res.download_mbs is not None) else "-"
            dl_item = QTableWidgetItem(dl_text)
            dl_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # 5. 同步/存活
            sync_text = res.sync_info if res else "-"
            sync_item = QTableWidgetItem(sync_text)
            sync_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # 6. 状态
            if res is None:
                st_text = "-"
                st_color = QColor("#9CA3AF")
            elif res.ok:
                st_text = "✓"
                st_color = QColor("#059669")
            else:
                st_text = "✗"
                st_color = QColor("#DC2626")
            st_item = QTableWidgetItem(st_text)
            st_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            st_item.setForeground(st_color)
            if res and res.error:
                st_item.setToolTip(res.error)
                sync_item.setToolTip(res.error)

            for col, item in enumerate([rank_item, name_item, url_item, lat_item, dl_item, sync_item, st_item]):
                self.table.setItem(row, col, item)
                if res and res.ok and res.rank == 1:
                    item.setBackground(QColor("#EFF6FF"))

        self.last_test_lbl.setText(f"上次测速 · {_format_relative_time(latest_ts)}")
        if fastest_src:
            self.use_fastest_btn.setText(f"使用最快源 · {fastest_src.name}")
            self.use_fastest_btn.setEnabled(True)
        else:
            self.use_fastest_btn.setText("使用最快源")
            self.use_fastest_btn.setEnabled(False)

        has_failed = any((not r.ok) for r in self.current_results.values())
        self.hide_failed_btn.setEnabled(has_failed)
        self._update_action_buttons()

    def _update_action_buttons(self) -> None:
        has_sel = len(self.table.selectedItems()) > 0
        self.use_selected_btn.setEnabled(has_sel)

    # ================= 测速执行 =================
    def _start_speedtest(self) -> None:
        if self._speed_worker and self._speed_worker.isRunning():
            return
        sources = self._sorted_sources()
        if not sources:
            QMessageBox.information(self, "提示", "当前分类下没有可用的镜像源，请先点击「管理源」添加。")
            return

        self.start_btn.setEnabled(False)
        self.start_btn.setText("测速中...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, len(sources))
        self.progress_bar.setValue(0)
        self.current_results = {}
        self._render_table()

        self._speed_worker = SpeedTestWorker(
            sources=sources,
            host=self.current_host,
            sub_option=self._current_sub_option(),
            bypass_proxy=self.bypass_proxy_chk.isChecked(),
            parent=self,
        )
        self._speed_worker.progress.connect(self._on_speed_progress)
        self._speed_worker.finished_all.connect(self._on_speed_finished)
        self._speed_worker.failed.connect(self._on_speed_failed)
        self._speed_worker.start()

    def _on_speed_progress(self, res: SpeedResult) -> None:
        self.current_results[res.source_id] = res
        self.progress_bar.setValue(len(self.current_results))
        self._render_table()

    def _on_speed_finished(self, results: Dict[str, SpeedResult]) -> None:
        self.current_results = results
        self.storage.set_cached_results(
            self.current_host.id, self.current_tool_id, self._current_sub_option(), results
        )
        self.start_btn.setEnabled(True)
        self.start_btn.setText("开始测速")
        self.progress_bar.setVisible(False)
        self._render_table()

    def _on_speed_failed(self, err: str) -> None:
        self.start_btn.setEnabled(True)
        self.start_btn.setText("开始测速")
        self.progress_bar.setVisible(False)
        QMessageBox.warning(self, "测速失败", err)

    # ================= 切换与弹窗 =================
    def _get_fastest_source(self) -> Optional[MirrorSource]:
        for src in self.displayed_sources:
            r = self.current_results.get(src.id)
            if r and r.ok and r.rank == 1:
                return src
        return self.displayed_sources[0] if self.displayed_sources else None

    def _apply_fastest(self) -> None:
        src = self._get_fastest_source()
        if src:
            self._open_apply_preview(src)

    def _apply_selected(self) -> None:
        row = self.table.currentRow()
        if 0 <= row < len(self.displayed_sources):
            self._open_apply_preview(self.displayed_sources[row])

    def _open_apply_preview(self, src: MirrorSource) -> None:
        # Docker 场景自动附带排名前 3 的可用源作为备选 registry-mirrors
        backup_urls = [
            s.url for s in self.displayed_sources
            if s.id != src.id and (self.current_results.get(s.id) is None or self.current_results[s.id].ok)
        ]
        plan = build_apply_plan(
            source=src,
            host=self.current_host,
            sub_option=self._current_sub_option(),
            backup_mirrors=backup_urls,
        )
        dlg = ApplyPreviewDialog(plan, self.current_host, self)
        if dlg.exec() and dlg.applied_ok:
            self.current_source_lbl.setText(detect_current_source(self.current_tool_id, self.current_host))

    def _open_ssh_manager(self) -> None:
        dlg = SSHHostManagerDialog(self.storage, self)
        dlg.exec()
        self._refresh_hosts_combo()
        self._load_tool_view()

    def _open_source_manager(self) -> None:
        dlg = SourceManagerDialog(self.storage, self.current_tool_id, self)
        dlg.exec()
        self._load_tool_view()

    def _open_image_puller(self) -> None:
        k8s_sources = self.storage.get_sources("k8s") + self.storage.get_sources("docker")
        default_src = None
        if self.current_tool_id in ("k8s", "docker"):
            default_src = self._get_fastest_source()
        elif k8s_sources:
            default_src = k8s_sources[0]
        dlg = ImagePullerDialog(k8s_sources, default_src, self.current_host, self)
        dlg.exec()

    def _open_github_downloader(self) -> None:
        gh_sources = self.storage.get_sources("github")
        default_src = self._get_fastest_source() if self.current_tool_id == "github" else (gh_sources[0] if gh_sources else None)
        dlg = GitHubDownloadDialog(gh_sources, default_src, self.current_host, self)
        dlg.exec()

    def _open_subscription_updater(self) -> None:
        # 优先把本地已测速通过的 GitHub 代理传给更新器做备用通道
        gh_cache = self.storage.get_cached_results("local", "github", "代理前缀模式")
        gh_proxies = [
            s.url for s in self.storage.get_sources("github")
            if s.url and (s.id in gh_cache and gh_cache[s.id].ok)
        ]
        dlg = SubscriptionUpdateDialog(self.storage, extra_gh_proxies=gh_proxies, parent=self)
        dlg.exec()
        self._load_tool_view()

    def _disable_failed_sources(self) -> None:
        failed_ids = [sid for sid, r in self.current_results.items() if not r.ok]
        if not failed_ids:
            return
        reply = QMessageBox.question(
            self,
            "停用失效源",
            f"确定停用本次测速失败的 {len(failed_ids)} 个源吗？\n停用后将不再显示和测速（随时可在「管理源 -> 恢复默认」或「检查最新源」中恢复）。",
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.storage.disable_sources(failed_ids)
            self._load_tool_view()

    def _check_app_update_async(self) -> None:
        self._ver_worker = AppVersionCheckWorker(__version__, self)
        self._ver_worker.update_available.connect(self._on_new_version)
        self._ver_worker.start()

    def _on_new_version(self, tag: str, url: str) -> None:
        self.meta_lbl.setText(
            f"MirrorPilot v{__version__} · "
            f'<a href="{url}" style="color:#2563EB; font-weight:600; text-decoration:none;">'
            f"发现新版本 {tag} · 点击前往下载 →</a>"
        )

    def closeEvent(self, event) -> None:
        for w in (self._ver_worker, self._speed_worker):
            if w is not None and w.isRunning():
                w.requestInterruption()
                w.quit()
                w.wait(500)
        super().closeEvent(event)
