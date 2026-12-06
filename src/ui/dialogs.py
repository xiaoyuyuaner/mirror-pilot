from __future__ import annotations

import uuid
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.applier import (
    ApplyPlan,
    build_image_pull_script,
    rewrite_github_url,
)
from src.models import MirrorSource, SubscriptionFeed, TargetHost
from src.storage import ConfigStorage
from src.ui.workers import (
    ApplyWorker,
    FileDownloadWorker,
    SSHCommandWorker,
    SSHTestWorker,
    SubscriptionUpdateWorker,
)
from src.updater import FeedUpdateReport


def _mono_font() -> QFont:
    import sys

    family = "Menlo" if sys.platform == "darwin" else ("DejaVu Sans Mono" if sys.platform.startswith("linux") else "Consolas")
    font = QFont(family, 10)
    font.setStyleHint(QFont.StyleHint.Monospace)
    return font


class ApplyPreviewDialog(QDialog):
    """配置与一键脚本预览确认弹窗（支持复制或直接应用到本机/远程 SSH）."""

    def __init__(self, plan: ApplyPlan, host: TargetHost, parent=None) -> None:
        super().__init__(parent)
        self.plan = plan
        self.host = host
        self._worker: Optional[ApplyWorker] = None
        self.applied_ok = False

        self.setWindowTitle(plan.title)
        self.resize(740, 500)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        target_desc = host.display_name if host.is_local else f"远程 Linux: {host.display_name}"
        header = QLabel(f"<b>目标主机：</b>{target_desc}<br><b>说明：</b>{plan.summary}<br><b>路径：</b>{plan.target_path}")
        header.setWordWrap(True)
        layout.addWidget(header)

        tabs = QTabWidget()
        self.script_edit = QPlainTextEdit(plan.shell_script)
        self.script_edit.setReadOnly(True)
        self.script_edit.setFont(_mono_font())
        tabs.addTab(self.script_edit, "一键 Shell 脚本（含自动备份）")

        self.config_edit = QPlainTextEdit(plan.config_content)
        self.config_edit.setReadOnly(True)
        self.config_edit.setFont(_mono_font())
        tabs.addTab(self.config_edit, "配置内容预览")
        layout.addWidget(tabs)

        btn_row = QHBoxLayout()
        self.copy_script_btn = QPushButton("复制 Shell 脚本")
        self.copy_script_btn.setObjectName("SecondaryBtn")
        self.copy_script_btn.clicked.connect(self._copy_script)

        self.copy_cfg_btn = QPushButton("复制配置内容")
        self.copy_cfg_btn.setObjectName("SecondaryBtn")
        self.copy_cfg_btn.clicked.connect(self._copy_cfg)

        self.apply_btn = QPushButton("立即应用到本机" if host.is_local else f"通过 SSH 应用到 {host.name}")
        self.apply_btn.setObjectName("PrimaryBtn")
        if host.is_local and not plan.can_apply_local:
            self.apply_btn.setEnabled(False)
            self.apply_btn.setToolTip("此项为 Linux 专属配置，请在顶部切换到远程 SSH 主机应用，或复制脚本到服务器执行")
        self.apply_btn.clicked.connect(self._run_apply)

        close_btn = QPushButton("关闭")
        close_btn.setObjectName("SecondaryBtn")
        close_btn.clicked.connect(self.reject)

        btn_row.addWidget(self.copy_script_btn)
        btn_row.addWidget(self.copy_cfg_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.apply_btn)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _copy_script(self) -> None:
        QApplication.clipboard().setText(self.plan.shell_script)
        QMessageBox.information(self, "已复制", "Shell 脚本已复制到剪贴板，可直接粘贴到 Linux 终端执行。")

    def _copy_cfg(self) -> None:
        QApplication.clipboard().setText(self.plan.config_content)
        QMessageBox.information(self, "已复制", "配置内容已复制到剪贴板。")

    def _run_apply(self) -> None:
        self.apply_btn.setEnabled(False)
        self.apply_btn.setText("正在应用...")
        self._worker = ApplyWorker(self.plan, self.host, self)
        self._worker.completed.connect(self._on_applied)
        self._worker.start()

    def _on_applied(self, ok: bool, msg: str) -> None:
        self.apply_btn.setEnabled(True)
        self.apply_btn.setText("立即应用到本机" if self.host.is_local else f"通过 SSH 应用到 {self.host.name}")
        if ok:
            self.applied_ok = True
            QMessageBox.information(self, "应用成功", msg)
            self.accept()
        else:
            QMessageBox.warning(self, "应用失败", msg)


class SSHHostManagerDialog(QDialog):
    """远程 Linux SSH 主机管理弹窗."""

    def __init__(self, storage: ConfigStorage, parent=None) -> None:
        super().__init__(parent)
        self.storage = storage
        self._current_id: Optional[str] = None
        self._test_worker: Optional[SSHTestWorker] = None

        self.setWindowTitle("远程 Linux 服务器管理 (SSH)")
        self.resize(720, 440)

        root = QHBoxLayout(self)

        # 左侧列表
        left = QVBoxLayout()
        left.addWidget(QLabel("<b>已保存服务器</b>"))
        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._on_select)
        left.addWidget(self.list_widget)

        l_btns = QHBoxLayout()
        add_btn = QPushButton("+ 新增服务器")
        add_btn.setObjectName("PrimaryBtn")
        add_btn.clicked.connect(self._new_host)
        del_btn = QPushButton("删除")
        del_btn.setObjectName("SecondaryBtn")
        del_btn.clicked.connect(self._delete_host)
        l_btns.addWidget(add_btn)
        l_btns.addWidget(del_btn)
        left.addLayout(l_btns)
        root.addLayout(left, 2)

        # 右侧表单
        right = QVBoxLayout()
        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("例如: K8s-Master-01")
        self.host_edit = QLineEdit()
        self.host_edit.setPlaceholderText("例如: 192.168.1.10")
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(22)
        self.user_edit = QLineEdit("root")

        self.auth_combo = QComboBox()
        self.auth_combo.addItems(["密码认证 (password)", "私钥认证 (key)"])
        self.auth_combo.currentIndexChanged.connect(self._toggle_auth)

        self.pwd_edit = QLineEdit()
        self.pwd_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_edit.setPlaceholderText("SSH 密码 / sudo 密码")

        key_row = QHBoxLayout()
        self.key_edit = QLineEdit()
        self.key_edit.setPlaceholderText("~/.ssh/id_rsa 路径")
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._browse_key)
        key_row.addWidget(self.key_edit)
        key_row.addWidget(browse_btn)
        key_widget = QWidget()
        key_widget.setLayout(key_row)
        self._key_widget = key_widget

        self.sudo_chk = QCheckBox("非 root 用户修改系统配置时自动使用 sudo")
        self.sudo_chk.setChecked(True)

        form.addRow("备注名称:", self.name_edit)
        form.addRow("IP / 域名:", self.host_edit)
        form.addRow("SSH 端口:", self.port_spin)
        form.addRow("用户名:", self.user_edit)
        form.addRow("认证方式:", self.auth_combo)
        form.addRow("密码:", self.pwd_edit)
        form.addRow("私钥文件:", key_widget)
        form.addRow("", self.sudo_chk)
        right.addLayout(form)

        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        right.addWidget(self.status_lbl)
        right.addStretch()

        r_btns = QHBoxLayout()
        self.test_btn = QPushButton("测试 SSH 连接")
        self.test_btn.setObjectName("AccentBtn")
        self.test_btn.clicked.connect(self._test_conn)

        save_btn = QPushButton("保存主机")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._save_host)

        done_btn = QPushButton("完成")
        done_btn.setObjectName("SecondaryBtn")
        done_btn.clicked.connect(self.accept)

        r_btns.addWidget(self.test_btn)
        r_btns.addStretch()
        r_btns.addWidget(save_btn)
        r_btns.addWidget(done_btn)
        right.addLayout(r_btns)

        root.addLayout(right, 3)
        self._refresh_list()
        self._toggle_auth()

    def _toggle_auth(self) -> None:
        is_key = self.auth_combo.currentIndex() == 1
        self._key_widget.setEnabled(is_key)

    def _browse_key(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "选择 SSH 私钥文件", str(Path.home() / ".ssh"))
        if path:
            self.key_edit.setText(path)

    def _refresh_list(self) -> None:
        self.list_widget.clear()
        for h in self.storage.hosts:
            if h.is_local:
                continue
            item = QListWidgetItem(f"{h.name} ({h.username}@{h.host}:{h.port})")
            item.setData(Qt.ItemDataRole.UserRole, h.id)
            self.list_widget.addItem(item)

    def _on_select(self, current: Optional[QListWidgetItem], _prev) -> None:
        if current is None:
            return
        hid = current.data(Qt.ItemDataRole.UserRole)
        h = self.storage.get_host(hid)
        self._current_id = h.id
        self.name_edit.setText(h.name)
        self.host_edit.setText(h.host)
        self.port_spin.setValue(h.port)
        self.user_edit.setText(h.username)
        self.auth_combo.setCurrentIndex(1 if h.auth_type == "key" else 0)
        self.pwd_edit.setText(h.password)
        self.key_edit.setText(h.key_path)
        self.sudo_chk.setChecked(h.use_sudo)
        self.status_lbl.setText("")

    def _new_host(self) -> None:
        self.list_widget.clearSelection()
        self._current_id = None
        self.name_edit.clear()
        self.host_edit.clear()
        self.port_spin.setValue(22)
        self.user_edit.setText("root")
        self.auth_combo.setCurrentIndex(0)
        self.pwd_edit.clear()
        self.key_edit.clear()
        self.sudo_chk.setChecked(True)
        self.status_lbl.setText("")

    def _collect_host(self) -> Optional[TargetHost]:
        host = self.host_edit.text().strip()
        if not host:
            QMessageBox.warning(self, "提示", "请填写服务器 IP 或域名。")
            return None
        name = self.name_edit.text().strip() or host
        return TargetHost(
            id=self._current_id or f"ssh-{uuid.uuid4().hex[:8]}",
            name=name,
            is_local=False,
            host=host,
            port=self.port_spin.value(),
            username=self.user_edit.text().strip() or "root",
            auth_type="key" if self.auth_combo.currentIndex() == 1 else "password",
            password=self.pwd_edit.text(),
            key_path=self.key_edit.text().strip(),
            use_sudo=self.sudo_chk.isChecked(),
        )

    def _save_host(self) -> None:
        h = self._collect_host()
        if h is None:
            return
        self.storage.upsert_host(h)
        self._current_id = h.id
        self._refresh_list()
        self.status_lbl.setText(f"<span style='color:#059669;'>已保存主机: {h.name}</span>")

    def _delete_host(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            return
        hid = item.data(Qt.ItemDataRole.UserRole)
        self.storage.delete_host(hid)
        self._new_host()
        self._refresh_list()

    def _test_conn(self) -> None:
        h = self._collect_host()
        if h is None:
            return
        self.test_btn.setEnabled(False)
        self.status_lbl.setText("正在连接测试...")
        self._test_worker = SSHTestWorker(h, self)
        self._test_worker.completed.connect(self._on_tested)
        self._test_worker.start()

    def _on_tested(self, ok: bool, msg: str) -> None:
        self.test_btn.setEnabled(True)
        color = "#059669" if ok else "#DC2626"
        self.status_lbl.setText(f"<span style='color:{color};'>{msg}</span>")


class SourceManagerDialog(QDialog):
    """自定义镜像源管理弹窗（增删改 + 恢复内置 + JSON 导入导出）."""

    def __init__(self, storage: ConfigStorage, tool: str, parent=None) -> None:
        super().__init__(parent)
        self.storage = storage
        self.tool = tool
        self._current_id: Optional[str] = None

        self.setWindowTitle(f"管理镜像源 ({tool})")
        self.resize(740, 440)

        root = QHBoxLayout(self)
        left = QVBoxLayout()
        left.addWidget(QLabel("<b>当前类别镜像源</b>"))
        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._on_select)
        left.addWidget(self.list_widget)

        l_btns = QHBoxLayout()
        add_btn = QPushButton("+ 新增源")
        add_btn.setObjectName("PrimaryBtn")
        add_btn.clicked.connect(self._new_source)
        del_btn = QPushButton("删除")
        del_btn.setObjectName("SecondaryBtn")
        del_btn.clicked.connect(self._delete_source)
        reset_btn = QPushButton("恢复默认")
        reset_btn.setObjectName("SecondaryBtn")
        reset_btn.clicked.connect(self._reset_defaults)
        l_btns.addWidget(add_btn)
        l_btns.addWidget(del_btn)
        l_btns.addWidget(reset_btn)
        left.addLayout(l_btns)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("例如: 公司自建 Harbor / 私有镜像站")
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("例如: https://docker.example.com")
        self.probe_edit = QLineEdit()
        self.probe_edit.setPlaceholderText("可选，留空自动按工具类型推导")
        self.dl_edit = QLineEdit()
        self.dl_edit.setPlaceholderText("可选，用于真实下载测速的文件 URL")
        self.note_edit = QLineEdit()
        self.note_edit.setPlaceholderText("备注说明（可选）")

        form.addRow("源名称:", self.name_edit)
        form.addRow("主地址:", self.url_edit)
        form.addRow("探测地址:", self.probe_edit)
        form.addRow("测速文件:", self.dl_edit)
        form.addRow("备注:", self.note_edit)
        right.addLayout(form)
        right.addStretch()

        io_row = QHBoxLayout()
        imp_btn = QPushButton("导入 JSON")
        imp_btn.setObjectName("SecondaryBtn")
        imp_btn.clicked.connect(self._import_json)
        exp_btn = QPushButton("导出 JSON")
        exp_btn.setObjectName("SecondaryBtn")
        exp_btn.clicked.connect(self._export_json)
        io_row.addWidget(imp_btn)
        io_row.addWidget(exp_btn)
        io_row.addStretch()

        save_btn = QPushButton("保存源")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._save_source)
        close_btn = QPushButton("完成")
        close_btn.setObjectName("SecondaryBtn")
        close_btn.clicked.connect(self.accept)
        io_row.addWidget(save_btn)
        io_row.addWidget(close_btn)
        right.addLayout(io_row)

        root.addLayout(right, 3)
        self._refresh_list()

    def _refresh_list(self) -> None:
        self.list_widget.clear()
        for s in self.storage.get_all_sources(self.tool):
            item = QListWidgetItem(f"{s.name}  ({s.url or '直连'})")
            item.setData(Qt.ItemDataRole.UserRole, s.id)
            self.list_widget.addItem(item)

    def _on_select(self, current: Optional[QListWidgetItem], _prev) -> None:
        if current is None:
            return
        sid = current.data(Qt.ItemDataRole.UserRole)
        for s in self.storage.get_all_sources(self.tool):
            if s.id == sid:
                self._current_id = s.id
                self.name_edit.setText(s.name)
                self.url_edit.setText(s.url)
                self.probe_edit.setText(s.probe_url)
                self.dl_edit.setText(s.download_url)
                self.note_edit.setText(s.note)
                return

    def _new_source(self) -> None:
        self.list_widget.clearSelection()
        self._current_id = None
        self.name_edit.clear()
        self.url_edit.clear()
        self.probe_edit.clear()
        self.dl_edit.clear()
        self.note_edit.clear()

    def _save_source(self) -> None:
        name = self.name_edit.text().strip()
        url = self.url_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请填写源名称。")
            return
        # 保留已有 extra 字段
        old_extra = {}
        if self._current_id:
            for s in self.storage.get_all_sources(self.tool):
                if s.id == self._current_id:
                    old_extra = dict(s.extra)
                    break
        src = MirrorSource(
            id=self._current_id or f"custom-{self.tool}-{uuid.uuid4().hex[:6]}",
            tool=self.tool,
            name=name,
            url=url,
            probe_url=self.probe_edit.text().strip(),
            download_url=self.dl_edit.text().strip(),
            extra=old_extra,
            builtin=False,
            note=self.note_edit.text().strip(),
        )
        self.storage.upsert_source(src)
        self._current_id = src.id
        self._refresh_list()

    def _delete_source(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            return
        sid = item.data(Qt.ItemDataRole.UserRole)
        self.storage.delete_source(sid)
        self._new_source()
        self._refresh_list()

    def _reset_defaults(self) -> None:
        reply = QMessageBox.question(self, "确认恢复", f"确定将 {self.tool} 类别的镜像源恢复为内置默认列表吗？")
        if reply == QMessageBox.StandardButton.Yes:
            self.storage.reset_builtin_sources(self.tool)
            self._refresh_list()

    def _import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "导入镜像源 JSON", "", "JSON (*.json)")
        if not path:
            return
        try:
            cnt = self.storage.import_sources_json(Path(path))
            self._refresh_list()
            QMessageBox.information(self, "导入成功", f"成功导入 {cnt} 条镜像源。")
        except Exception as exc:
            QMessageBox.warning(self, "导入失败", str(exc))

    def _export_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "导出镜像源 JSON", f"{self.tool}-sources.json", "JSON (*.json)")
        if not path:
            return
        try:
            self.storage.export_sources_json(Path(path), self.tool)
            QMessageBox.information(self, "导出成功", f"已导出至 {path}")
        except Exception as exc:
            QMessageBox.warning(self, "导出失败", str(exc))


class ImagePullerDialog(QDialog):
    """Docker / K8s 镜像批量加速拉取 + retag 还原 + 离线导出工具."""

    def __init__(
        self,
        sources: List[MirrorSource],
        default_source: Optional[MirrorSource],
        host: TargetHost,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.sources = sources
        self.host = host
        self._ssh_worker: Optional[SSHCommandWorker] = None

        self.setWindowTitle("Docker / K8s 镜像加速拉取器")
        self.resize(800, 580)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("加速源:"))
        self.src_combo = QComboBox()
        default_idx = 0
        for i, s in enumerate(sources):
            self.src_combo.addItem(f"{s.name} ({s.url})", s)
            if default_source and s.id == default_source.id:
                default_idx = i
        self.src_combo.setCurrentIndex(default_idx)
        self.src_combo.currentIndexChanged.connect(self._regenerate)
        top_bar.addWidget(self.src_combo, 2)

        top_bar.addWidget(QLabel("运行时:"))
        self.rt_combo = QComboBox()
        self.rt_combo.addItems(["docker", "ctr (containerd k8s.io)", "nerdctl"])
        self.rt_combo.currentIndexChanged.connect(self._regenerate)
        top_bar.addWidget(self.rt_combo, 1)

        self.tar_chk = QCheckBox("拉完导出离线 .tar")
        self.tar_chk.toggled.connect(self._regenerate)
        top_bar.addWidget(self.tar_chk)
        layout.addLayout(top_bar)

        layout.addWidget(QLabel("<b>原始镜像列表（每行一个，自动识别 registry.k8s.io / gcr.io / ghcr.io / quay.io / docker.io）：</b>"))
        self.input_edit = QPlainTextEdit()
        self.input_edit.setFont(_mono_font())
        self.input_edit.setMaximumHeight(140)
        self.input_edit.setPlainText(
            "registry.k8s.io/kube-apiserver:v1.31.0\n"
            "registry.k8s.io/pause:3.9\n"
            "nginx:alpine"
        )
        self.input_edit.textChanged.connect(self._regenerate)
        layout.addWidget(self.input_edit)

        layout.addWidget(QLabel("<b>生成的加速拉取 + retag 还原脚本：</b>"))
        self.script_preview = QPlainTextEdit()
        self.script_preview.setReadOnly(True)
        self.script_preview.setFont(_mono_font())
        layout.addWidget(self.script_preview, 1)

        btn_row = QHBoxLayout()
        copy_btn = QPushButton("复制脚本")
        copy_btn.setObjectName("PrimaryBtn")
        copy_btn.clicked.connect(self._copy)

        self.exec_ssh_btn = QPushButton(
            f"在远程 {host.name} 执行拉取" if not host.is_local else "（切换顶部 SSH 主机后可一键远程拉取）"
        )
        self.exec_ssh_btn.setObjectName("AccentBtn")
        self.exec_ssh_btn.setEnabled(not host.is_local)
        self.exec_ssh_btn.clicked.connect(self._exec_ssh)

        close_btn = QPushButton("关闭")
        close_btn.setObjectName("SecondaryBtn")
        close_btn.clicked.connect(self.accept)

        btn_row.addWidget(copy_btn)
        btn_row.addWidget(self.exec_ssh_btn)
        btn_row.addStretch()
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        self._regenerate()

    def _regenerate(self) -> None:
        src: MirrorSource = self.src_combo.currentData()
        if not src:
            return
        rt_text = self.rt_combo.currentText()
        rt = "ctr" if rt_text.startswith("ctr") else ("nerdctl" if rt_text.startswith("nerdctl") else "docker")
        script = build_image_pull_script(
            self.input_edit.toPlainText(),
            src,
            runtime=rt,
            export_tar=self.tar_chk.isChecked(),
        )
        self.script_preview.setPlainText(script)

    def _copy(self) -> None:
        QApplication.clipboard().setText(self.script_preview.toPlainText())
        QMessageBox.information(self, "已复制", "镜像加速拉取脚本已复制到剪贴板。")

    def _exec_ssh(self) -> None:
        self.exec_ssh_btn.setEnabled(False)
        self.exec_ssh_btn.setText("正在远程拉取镜像...")
        self._ssh_worker = SSHCommandWorker(
            self.host, self.script_preview.toPlainText(), sudo=True, parent=self
        )
        self._ssh_worker.completed.connect(self._on_ssh_done)
        self._ssh_worker.start()

    def _on_ssh_done(self, ok: bool, msg: str) -> None:
        self.exec_ssh_btn.setEnabled(True)
        self.exec_ssh_btn.setText(f"在远程 {self.host.name} 执行拉取")
        if ok:
            QMessageBox.information(self, "远程拉取完成", msg[-1200:])
        else:
            QMessageBox.warning(self, "远程拉取失败", msg[-1200:])


class GitHubDownloadDialog(QDialog):
    """GitHub Release / Raw 加速链接转换与极速下载弹窗."""

    def __init__(
        self,
        sources: List[MirrorSource],
        default_source: Optional[MirrorSource],
        host: TargetHost,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.host = host
        self._dl_worker: Optional[FileDownloadWorker] = None
        self._ssh_worker: Optional[SSHCommandWorker] = None

        self.setWindowTitle("GitHub Release / Raw 极速下载器")
        self.resize(740, 360)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        form = QFormLayout()
        self.src_combo = QComboBox()
        default_idx = 0
        for i, s in enumerate(sources):
            self.src_combo.addItem(f"{s.name} ({s.url or '直连'})", s)
            if default_source and s.id == default_source.id:
                default_idx = i
        self.src_combo.setCurrentIndex(default_idx)
        self.src_combo.currentIndexChanged.connect(self._update_preview)

        self.raw_edit = QLineEdit()
        self.raw_edit.setPlaceholderText("粘贴 GitHub Release 或 Raw 链接，如 https://github.com/kubernetes/kubectl/...")
        self.raw_edit.textChanged.connect(self._update_preview)

        self.accel_edit = QLineEdit()
        self.accel_edit.setReadOnly(True)

        self.cmd_edit = QLineEdit()
        self.cmd_edit.setReadOnly(True)
        self.cmd_edit.setFont(_mono_font())

        form.addRow("加速节点:", self.src_combo)
        form.addRow("原始链接:", self.raw_edit)
        form.addRow("加速链接:", self.accel_edit)
        form.addRow("Linux 命令:", self.cmd_edit)
        layout.addLayout(form)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        self.status_lbl = QLabel("")
        layout.addWidget(self.status_lbl)
        layout.addStretch()

        btn_row = QHBoxLayout()
        copy_url_btn = QPushButton("复制加速链接")
        copy_url_btn.setObjectName("SecondaryBtn")
        copy_url_btn.clicked.connect(lambda: self._copy_text(self.accel_edit.text(), "加速链接"))

        copy_cmd_btn = QPushButton("复制 curl 命令")
        copy_cmd_btn.setObjectName("SecondaryBtn")
        copy_cmd_btn.clicked.connect(lambda: self._copy_text(self.cmd_edit.text(), "curl 下载命令"))

        self.dl_local_btn = QPushButton("下载到本机")
        self.dl_local_btn.setObjectName("PrimaryBtn")
        self.dl_local_btn.clicked.connect(self._download_local)

        self.dl_ssh_btn = QPushButton(
            f"在 {host.name} 下载" if not host.is_local else "SSH 远程下载"
        )
        self.dl_ssh_btn.setObjectName("AccentBtn")
        self.dl_ssh_btn.setEnabled(not host.is_local)
        self.dl_ssh_btn.clicked.connect(self._download_ssh)

        btn_row.addWidget(copy_url_btn)
        btn_row.addWidget(copy_cmd_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.dl_local_btn)
        btn_row.addWidget(self.dl_ssh_btn)
        layout.addLayout(btn_row)

    def _update_preview(self) -> None:
        src: MirrorSource = self.src_combo.currentData()
        raw = self.raw_edit.text().strip()
        if not src or not raw:
            self.accel_edit.clear()
            self.cmd_edit.clear()
            return
        accel = rewrite_github_url(raw, src)
        self.accel_edit.setText(accel)
        self.cmd_edit.setText(f"curl -fSL -O '{accel}'")

    def _copy_text(self, text: str, label: str) -> None:
        if not text:
            return
        QApplication.clipboard().setText(text)
        self.status_lbl.setText(f"已复制{label}到剪贴板。")

    def _download_local(self) -> None:
        url = self.accel_edit.text().strip()
        if not url:
            QMessageBox.warning(self, "提示", "请先粘贴 GitHub 链接。")
            return
        default_name = url.rstrip("/").split("/")[-1] or "download.bin"
        save_path, _ = QFileDialog.getSaveFileName(self, "保存文件", str(Path.home() / "Downloads" / default_name))
        if not save_path:
            return
        self.dl_local_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        self.status_lbl.setText("正在极速下载...")
        self._dl_worker = FileDownloadWorker(url, Path(save_path), self)
        self._dl_worker.progress.connect(self._on_progress)
        self._dl_worker.completed.connect(self._on_dl_done)
        self._dl_worker.start()

    def _on_progress(self, got: int, total: int) -> None:
        if total > 0:
            self.progress.setRange(0, total)
            self.progress.setValue(got)
            pct = got * 100.0 / total
            self.status_lbl.setText(f"下载中: {got / 1048576:.2f} MB / {total / 1048576:.2f} MB ({pct:.1f}%)")
        else:
            self.status_lbl.setText(f"已下载: {got / 1048576:.2f} MB")

    def _on_dl_done(self, ok: bool, msg: str) -> None:
        self.dl_local_btn.setEnabled(True)
        self.progress.setVisible(False)
        self.status_lbl.setText(msg)
        if ok:
            QMessageBox.information(self, "下载完成", msg)
        else:
            QMessageBox.warning(self, "下载失败", msg)

    def _download_ssh(self) -> None:
        cmd = self.cmd_edit.text().strip()
        if not cmd:
            return
        self.dl_ssh_btn.setEnabled(False)
        self.status_lbl.setText(f"正在远程主机 {self.host.name} 执行下载...")
        self._ssh_worker = SSHCommandWorker(self.host, cmd, sudo=False, parent=self)
        self._ssh_worker.completed.connect(self._on_ssh_done)
        self._ssh_worker.start()

    def _on_ssh_done(self, ok: bool, msg: str) -> None:
        self.dl_ssh_btn.setEnabled(True)
        self.status_lbl.setText("远程下载完成" if ok else f"远程下载失败: {msg}")
        if ok:
            QMessageBox.information(self, "远程下载成功", f"已在 {self.host.name} 当前目录完成下载。\n{msg}")
        else:
            QMessageBox.warning(self, "远程下载失败", msg)


class SubscriptionUpdateDialog(QDialog):
    """在线检测并更新最新镜像源（内置社区自动巡检清单 + 支持自定义订阅 URL）."""

    def __init__(
        self,
        storage: ConfigStorage,
        extra_gh_proxies: Optional[List[str]] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.extra_gh_proxies = extra_gh_proxies or []
        self._worker: Optional[SubscriptionUpdateWorker] = None
        self.updated_any = False

        self.setWindowTitle("在线检查并更新最新镜像源")
        self.resize(780, 500)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        tip = QLabel(
            "已内置高活跃度开源社区巡检清单（Docker Hub / GitHub 加速），无需手动寻找。"
            "点击「立即更新」自动通过国内多通道拉取并增量合并，不会覆盖你手动添加的私有源。"
        )
        tip.setWordWrap(True)
        tip.setObjectName("SubHint")
        layout.addWidget(tip)

        # 订阅列表
        self.list_widget = QListWidget()
        self.list_widget.setMaximumHeight(165)
        layout.addWidget(self.list_widget)

        # 添加自定义订阅（可选）
        add_row = QHBoxLayout()
        self.custom_name = QLineEdit()
        self.custom_name.setPlaceholderText("自定义订阅名称（可选）")
        self.custom_url = QLineEdit()
        self.custom_url.setPlaceholderText("自定义订阅 URL（支持 JSON / Markdown / 纯文本 URL 列表）")
        self.custom_tool = QComboBox()
        self.custom_tool.addItems(["all (自动识别)", "docker", "k8s", "github", "maven", "rpm", "apt", "go", "helm"])
        add_btn = QPushButton("+ 添加订阅")
        add_btn.setObjectName("SecondaryBtn")
        add_btn.clicked.connect(self._add_custom_feed)
        del_btn = QPushButton("删除选中")
        del_btn.setObjectName("SecondaryBtn")
        del_btn.clicked.connect(self._delete_selected_feed)

        add_row.addWidget(self.custom_name, 2)
        add_row.addWidget(self.custom_url, 4)
        add_row.addWidget(self.custom_tool, 1)
        add_row.addWidget(add_btn)
        add_row.addWidget(del_btn)
        layout.addLayout(add_row)

        # 日志输出
        layout.addWidget(QLabel("<b>更新日志：</b>"))
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(_mono_font())
        layout.addWidget(self.log_view, 1)

        # 底部按钮
        btn_row = QHBoxLayout()
        self.update_btn = QPushButton("立即检查并更新全部")
        self.update_btn.setObjectName("PrimaryBtn")
        self.update_btn.clicked.connect(self._start_update)

        close_btn = QPushButton("关闭")
        close_btn.setObjectName("SecondaryBtn")
        close_btn.clicked.connect(self.accept)

        btn_row.addWidget(self.update_btn)
        btn_row.addStretch()
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        self._refresh_list()

    def _refresh_list(self) -> None:
        self.list_widget.clear()
        for f in self.storage.subscriptions:
            status = f"  [{f.last_status}]" if f.last_status else ""
            item = QListWidgetItem(f"{f.name} ({f.tool}) — {f.url}{status}")
            item.setData(Qt.ItemDataRole.UserRole, f.id)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if f.enabled else Qt.CheckState.Unchecked)
            self.list_widget.addItem(item)

    def _sync_check_states(self) -> None:
        state_map = {}
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            fid = item.data(Qt.ItemDataRole.UserRole)
            state_map[fid] = item.checkState() == Qt.CheckState.Checked
        for f in self.storage.subscriptions:
            if f.id in state_map:
                f.enabled = state_map[f.id]
        self.storage.save_subscriptions()

    def _add_custom_feed(self) -> None:
        url = self.custom_url.text().strip()
        if not url.startswith(("http://", "https://")):
            QMessageBox.warning(self, "提示", "请输入以 http:// 或 https:// 开头的订阅地址。")
            return
        tool_text = self.custom_tool.currentText().split(" ")[0]
        name = self.custom_name.text().strip() or f"自定义订阅 ({tool_text})"
        feed = SubscriptionFeed(
            id=f"sub-custom-{uuid.uuid4().hex[:6]}",
            name=name,
            tool=tool_text,
            url=url,
            parser="auto",
            enabled=True,
            builtin=False,
        )
        self.storage.upsert_subscription(feed)
        self.custom_name.clear()
        self.custom_url.clear()
        self._refresh_list()

    def _delete_selected_feed(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            return
        fid = item.data(Qt.ItemDataRole.UserRole)
        self.storage.delete_subscription(fid)
        self._refresh_list()

    def _start_update(self) -> None:
        self._sync_check_states()
        enabled_feeds = [f for f in self.storage.subscriptions if f.enabled]
        if not enabled_feeds:
            QMessageBox.information(self, "提示", "请至少勾选一个订阅源。")
            return
        self.update_btn.setEnabled(False)
        self.update_btn.setText("正在拉取最新镜像源...")
        self.log_view.setPlainText(f"开始同步 {len(enabled_feeds)} 个订阅清单...\n")

        self._worker = SubscriptionUpdateWorker(
            storage=self.storage,
            feeds=enabled_feeds,
            extra_gh_proxies=self.extra_gh_proxies,
            parent=self,
        )
        self._worker.finished_reports.connect(self._on_done)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_done(self, reports: List[FeedUpdateReport]) -> None:
        self.update_btn.setEnabled(True)
        self.update_btn.setText("立即检查并更新全部")

        total_added = 0
        total_updated = 0
        lines = []
        for r in reports:
            if r.ok:
                total_added += r.added_count
                total_updated += r.updated_count
                lines.append(
                    f"[✓] {r.feed_name}\n"
                    f"    发现 {r.fetched_count} 个源 | 新增 {r.added_count} 个 | 重新启用 {r.updated_count} 个\n"
                    f"    通道: {r.via_url}"
                )
            else:
                lines.append(f"[✗] {r.feed_name}\n    失败: {r.error}")

        lines.append("")
        lines.append(f"同步完成：共新增 {total_added} 个源，重新启用 {total_updated} 个源。建议回到主界面点击「开始测速」验证实际速率。")
        self.log_view.setPlainText("\n".join(lines))
        if total_added > 0 or total_updated > 0:
            self.updated_any = True
        self._refresh_list()

    def _on_failed(self, err: str) -> None:
        self.update_btn.setEnabled(True)
        self.update_btn.setText("立即检查并更新全部")
        self.log_view.appendPlainText(f"\n[错误] {err}")
