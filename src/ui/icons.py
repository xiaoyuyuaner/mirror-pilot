from __future__ import annotations

import math
from typing import Dict

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

_ICON_CACHE: Dict[tuple[str, str, int], QIcon] = {}
_APP_ICON_CACHE: QIcon | None = None


def render_app_pixmap(size: int = 256) -> QPixmap:
    """矢量绘制 MirrorPilot 专属应用图标（深钴蓝到天蓝渐变圆角 + 纯白测速弧 + 加速导航棱镜）."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    s = float(size)
    margin = s * 0.04
    rect = QRectF(margin, margin, s - 2 * margin, s - 2 * margin)
    radius = s * 0.22

    # 1. 圆角渐变底板 (#1D4ED8 -> #0EA5E9)
    grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    grad.setColorAt(0.0, QColor("#1D4ED8"))
    grad.setColorAt(0.55, QColor("#2563EB"))
    grad.setColorAt(1.0, QColor("#0EA5E9"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(grad)
    p.drawRoundedRect(rect, radius, radius)

    # 顶部柔光高光层
    hl_grad = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + s * 0.45))
    hl_grad.setColorAt(0.0, QColor(255, 255, 255, 42))
    hl_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.setBrush(hl_grad)
    p.drawRoundedRect(rect, radius, radius)

    # 2. 外圈测速表盘弧线
    arc_margin = s * 0.19
    arc_rect = QRectF(arc_margin, arc_margin, s - 2 * arc_margin, s - 2 * arc_margin)
    arc_pen = QPen(QColor(255, 255, 255, 215), max(1.6, s * 0.052))
    arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(arc_pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    # Qt 角度单位为 1/16 度，从左下 (-40°) 顺时针绕上方到右下 (220°)
    p.drawArc(arc_rect, -35 * 16, 250 * 16)

    # 3. 居中对称「导航加速箭 + 镜像棱镜」
    cx, cy = s * 0.5, s * 0.52
    top = QPointF(cx, s * 0.25)
    left_wing = QPointF(s * 0.28, s * 0.72)
    right_wing = QPointF(s * 0.72, s * 0.72)
    inner_notch = QPointF(cx, s * 0.58)

    # 左半纯白
    left_path = QPainterPath()
    left_path.moveTo(top)
    left_path.lineTo(left_wing)
    left_path.lineTo(inner_notch)
    left_path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 245))
    p.drawPath(left_path)

    # 右半轻微磨砂通透感，体现“镜像折射”层次
    right_path = QPainterPath()
    right_path.moveTo(top)
    right_path.lineTo(right_wing)
    right_path.lineTo(inner_notch)
    right_path.closeSubpath()
    p.setBrush(QColor(224, 242, 254, 220))
    p.drawPath(right_path)

    # 底部小速度光点
    p.setBrush(QColor(255, 255, 255, 235))
    dot_r = s * 0.036
    p.drawEllipse(QPointF(cx, s * 0.76), dot_r, dot_r)

    p.end()
    return pm


def get_app_icon() -> QIcon:
    global _APP_ICON_CACHE
    if _APP_ICON_CACHE is None:
        icon = QIcon()
        for sz in (16, 24, 32, 48, 64, 128, 256):
            icon.addPixmap(render_app_pixmap(sz))
        _APP_ICON_CACHE = icon
    return _APP_ICON_CACHE


def get_icon(name: str, color: str = "#374151", size: int = 16) -> QIcon:
    """纯 QPainter 矢量绘制 crisp 界面图标（零外部依赖，支持任意颜色与高清缩放）."""
    key = (name, color, size)
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]

    dpr = 2
    px = size * dpr
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.scale(px / 24.0, px / 24.0)

    c = QColor(color)
    pen = QPen(c, 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    if name == "container":
        # 3D 立方体容器
        top = QPainterPath()
        top.moveTo(12, 3)
        top.lineTo(20, 7.5)
        top.lineTo(12, 12)
        top.lineTo(4, 7.5)
        top.closeSubpath()
        p.drawPath(top)
        p.drawLine(QPointF(4, 7.5), QPointF(4, 16.5))
        p.drawLine(QPointF(4, 16.5), QPointF(12, 21))
        p.drawLine(QPointF(12, 21), QPointF(20, 16.5))
        p.drawLine(QPointF(20, 16.5), QPointF(20, 7.5))
        p.drawLine(QPointF(12, 12), QPointF(12, 21))

    elif name == "backend":
        # </> 代码构建图标
        p.drawLine(QPointF(8.5, 7), QPointF(3.5, 12))
        p.drawLine(QPointF(3.5, 12), QPointF(8.5, 17))
        p.drawLine(QPointF(15.5, 7), QPointF(20.5, 12))
        p.drawLine(QPointF(20.5, 12), QPointF(15.5, 17))
        p.drawLine(QPointF(13.5, 5.5), QPointF(10.5, 18.5))

    elif name == "linux":
        # 终端窗口 >_
        p.drawRoundedRect(QRectF(3, 4.5, 18, 15), 2.5, 2.5)
        p.drawLine(QPointF(7, 9.5), QPointF(10.5, 12.2))
        p.drawLine(QPointF(10.5, 12.2), QPointF(7, 15))
        p.drawLine(QPointF(12.5, 15), QPointF(17, 15))

    elif name == "download":
        # 云端加速下载
        p.drawArc(QRectF(5, 5, 10, 9), 15 * 16, 175 * 16)
        p.drawArc(QRectF(12.5, 7.5, 7, 6.5), -90 * 16, 190 * 16)
        p.drawArc(QRectF(3.5, 9, 6, 5), 90 * 16, 180 * 16)
        p.drawLine(QPointF(12, 11.5), QPointF(12, 19.5))
        p.drawLine(QPointF(9, 16.5), QPointF(12, 19.5))
        p.drawLine(QPointF(15, 16.5), QPointF(12, 19.5))

    elif name == "docker":
        # Docker 集装箱堆叠 + 船体轮廓
        for x, y in ((6, 7), (10, 7), (14, 7), (10, 3.8)):
            p.drawRect(QRectF(x, y, 3, 2.5))
        hull = QPainterPath()
        hull.moveTo(3, 12)
        hull.lineTo(19.5, 12)
        hull.quadTo(21.5, 12, 21, 14)
        hull.quadTo(19, 19, 11, 19)
        hull.quadTo(4, 19, 3, 12)
        p.drawPath(hull)

    elif name == "k8s":
        # K8s 舵轮七边形/六边形
        pts = []
        for i in range(6):
            ang = math.radians(i * 60 - 90)
            pts.append(QPointF(12 + 8.2 * math.cos(ang), 12 + 8.2 * math.sin(ang)))
        path = QPainterPath(pts[0])
        for pt in pts[1:]:
            path.lineTo(pt)
        path.closeSubpath()
        p.drawPath(path)
        p.drawEllipse(QPointF(12, 12), 2.8, 2.8)
        for pt in pts:
            p.drawLine(QPointF(12 + (pt.x() - 12) * 0.35, 12 + (pt.y() - 12) * 0.35), pt)

    elif name == "helm":
        # Helm 船舵轮
        p.drawEllipse(QPointF(12, 12), 6.2, 6.2)
        p.drawEllipse(QPointF(12, 12), 2.0, 2.0)
        for i in range(8):
            ang = math.radians(i * 45)
            p.drawLine(
                QPointF(12 + 2.2 * math.cos(ang), 12 + 2.2 * math.sin(ang)),
                QPointF(12 + 9.2 * math.cos(ang), 12 + 9.2 * math.sin(ang)),
            )

    elif name == "maven":
        # M 字构件徽章
        p.drawRoundedRect(QRectF(3.5, 4, 17, 16), 3, 3)
        p.drawLine(QPointF(7.5, 16), QPointF(7.5, 8.5))
        p.drawLine(QPointF(7.5, 8.5), QPointF(12, 13.2))
        p.drawLine(QPointF(12, 13.2), QPointF(16.5, 8.5))
        p.drawLine(QPointF(16.5, 8.5), QPointF(16.5, 16))

    elif name == "gradle":
        # 齿轮构建图标
        p.drawEllipse(QPointF(12, 12), 4.0, 4.0)
        for i in range(8):
            ang = math.radians(i * 45)
            p.drawLine(
                QPointF(12 + 5.8 * math.cos(ang), 12 + 5.8 * math.sin(ang)),
                QPointF(12 + 8.5 * math.cos(ang), 12 + 8.5 * math.sin(ang)),
            )

    elif name == "go":
        # 极速双箭头 >>
        p.drawLine(QPointF(5, 7), QPointF(11, 12))
        p.drawLine(QPointF(11, 12), QPointF(5, 17))
        p.drawLine(QPointF(12.5, 7), QPointF(18.5, 12))
        p.drawLine(QPointF(18.5, 12), QPointF(12.5, 17))

    elif name in ("rpm", "apt"):
        # 软件包盒子
        p.drawRoundedRect(QRectF(4, 5, 16, 14), 2.5, 2.5)
        p.drawLine(QPointF(4, 10), QPointF(20, 10))
        p.drawLine(QPointF(12, 5), QPointF(12, 10))
        if name == "apt":
            p.drawLine(QPointF(9, 14.5), QPointF(15, 14.5))
        else:
            p.drawLine(QPointF(12, 12.5), QPointF(12, 16.5))
            p.drawLine(QPointF(10, 14.5), QPointF(14, 14.5))

    elif name == "github":
        # Git 分支节点
        p.drawEllipse(QPointF(7, 6), 2.2, 2.2)
        p.drawEllipse(QPointF(7, 18), 2.2, 2.2)
        p.drawEllipse(QPointF(17, 9), 2.2, 2.2)
        p.drawLine(QPointF(7, 8.2), QPointF(7, 15.8))
        path = QPainterPath(QPointF(17, 11.2))
        path.quadTo(17, 15.5, 9.2, 17.5)
        p.drawPath(path)

    elif name == "local":
        # 电脑显示器
        p.drawRoundedRect(QRectF(3, 4.5, 18, 12), 2, 2)
        p.drawLine(QPointF(9, 19.5), QPointF(15, 19.5))
        p.drawLine(QPointF(12, 16.5), QPointF(12, 19.5))

    elif name == "server":
        # SSH 服务器机架
        p.drawRoundedRect(QRectF(3.5, 4, 17, 6.5), 1.8, 1.8)
        p.drawRoundedRect(QRectF(3.5, 13.5, 17, 6.5), 1.8, 1.8)
        p.setBrush(c)
        p.drawEllipse(QPointF(7, 7.25), 0.9, 0.9)
        p.drawEllipse(QPointF(7, 16.75), 0.9, 0.9)

    elif name == "puller":
        # 镜像多层堆叠拉取
        top = QPainterPath()
        top.moveTo(12, 3.5)
        top.lineTo(20, 7.5)
        top.lineTo(12, 11.5)
        top.lineTo(4, 7.5)
        top.closeSubpath()
        p.drawPath(top)
        p.drawLine(QPointF(4, 12), QPointF(12, 16))
        p.drawLine(QPointF(12, 16), QPointF(20, 12))
        p.drawLine(QPointF(4, 16.5), QPointF(12, 20.5))
        p.drawLine(QPointF(12, 20.5), QPointF(20, 16.5))

    elif name == "speedtest":
        # 测速仪表盘
        p.drawArc(QRectF(3.5, 5, 17, 17), 0, 180 * 16)
        p.drawLine(QPointF(12, 15.5), QPointF(16.8, 10.5))
        p.setBrush(c)
        p.drawEllipse(QPointF(12, 15.5), 1.4, 1.4)

    elif name == "fastest":
        # 闪电
        bolt = QPainterPath()
        bolt.moveTo(13.5, 3)
        bolt.lineTo(5.5, 13.2)
        bolt.lineTo(11.5, 13.2)
        bolt.lineTo(10.5, 21)
        bolt.lineTo(18.5, 10.8)
        bolt.lineTo(12.5, 10.8)
        bolt.closeSubpath()
        p.drawPath(bolt)

    elif name == "switch":
        # 双向切换箭头
        p.drawLine(QPointF(4.5, 8.5), QPointF(19.5, 8.5))
        p.drawLine(QPointF(16, 5.2), QPointF(19.5, 8.5))
        p.drawLine(QPointF(16, 11.8), QPointF(19.5, 8.5))
        p.drawLine(QPointF(19.5, 15.5), QPointF(4.5, 15.5))
        p.drawLine(QPointF(8, 12.2), QPointF(4.5, 15.5))
        p.drawLine(QPointF(8, 18.8), QPointF(4.5, 15.5))

    elif name == "manage":
        # 滑块管理
        p.drawLine(QPointF(4, 7), QPointF(20, 7))
        p.drawLine(QPointF(4, 12), QPointF(20, 12))
        p.drawLine(QPointF(4, 17), QPointF(20, 17))
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(9, 7), 2.1, 2.1)
        p.drawEllipse(QPointF(15, 12), 2.1, 2.1)
        p.drawEllipse(QPointF(10, 17), 2.1, 2.1)

    elif name == "update":
        # 刷新/更新环形箭头
        p.drawArc(QRectF(4.5, 4.5, 15, 15), 35 * 16, 290 * 16)
        p.drawLine(QPointF(16.5, 4.5), QPointF(19.5, 7.8))
        p.drawLine(QPointF(19.5, 7.8), QPointF(15.5, 9.2))

    elif name == "link":
        # 当前源链接
        p.drawArc(QRectF(4, 8, 8, 8), 90 * 16, 180 * 16)
        p.drawArc(QRectF(12, 8, 8, 8), -90 * 16, 180 * 16)
        p.drawLine(QPointF(8, 8), QPointF(11, 8))
        p.drawLine(QPointF(8, 16), QPointF(11, 16))
        p.drawLine(QPointF(13, 8), QPointF(16, 8))
        p.drawLine(QPointF(13, 16), QPointF(16, 16))
        p.drawLine(QPointF(9, 12), QPointF(15, 12))

    elif name == "clean":
        # 屏蔽/停用失效源
        p.drawEllipse(QPointF(12, 12), 7.8, 7.8)
        p.drawLine(QPointF(6.8, 6.8), QPointF(17.2, 17.2))

    elif name in ("python_ai", "pip", "uv", "conda"):
        # Python / AI 双蛇/菱形分子风格
        p.drawRoundedRect(QRectF(4.5, 4.5, 9, 7), 3, 3)
        p.drawRoundedRect(QRectF(10.5, 12.5, 9, 7), 3, 3)
        p.setBrush(c)
        p.drawEllipse(QPointF(7.5, 7.5), 0.9, 0.9)
        p.drawEllipse(QPointF(16.5, 16.5), 0.9, 0.9)

    elif name == "huggingface":
        # 笑脸/模型节点
        p.drawEllipse(QPointF(12, 12), 8, 8)
        p.setBrush(c)
        p.drawEllipse(QPointF(9.2, 10), 1.0, 1.0)
        p.drawEllipse(QPointF(14.8, 10), 1.0, 1.0)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(8.5, 10, 7, 6), 200 * 16, 140 * 16)

    elif name in ("frontend", "npm", "pnpm", "yarn"):
        # 六边形 Node / JS 徽章
        pts = [QPointF(12 + 8 * math.cos(math.radians(i * 60 - 90)), 12 + 8 * math.sin(math.radians(i * 60 - 90))) for i in range(6)]
        hp = QPainterPath(pts[0])
        for pt in pts[1:]:
            hp.lineTo(pt)
        hp.closeSubpath()
        p.drawPath(hp)
        p.drawLine(QPointF(9, 15), QPointF(9, 9))
        p.drawLine(QPointF(9, 9), QPointF(15, 15))
        p.drawLine(QPointF(15, 15), QPointF(15, 9))

    elif name == "cargo":
        # Rust 齿轮箱
        p.drawRoundedRect(QRectF(4.5, 6, 15, 12), 2, 2)
        p.drawLine(QPointF(4.5, 10), QPointF(19.5, 10))
        p.drawLine(QPointF(9.5, 10), QPointF(9.5, 18))
        p.drawLine(QPointF(14.5, 10), QPointF(14.5, 18))

    elif name == "homebrew":
        # 啤酒杯图标
        p.drawRoundedRect(QRectF(5.5, 7, 10.5, 12.5), 1.8, 1.8)
        p.drawArc(QRectF(14, 9.5, 5, 6.5), -90 * 16, 180 * 16)
        p.drawLine(QPointF(6.5, 5.2), QPointF(15, 5.2))

    elif name in ("alpine", "arch"):
        # 山峰 / A 字极简徽章
        mt = QPainterPath()
        mt.moveTo(4, 18.5)
        mt.lineTo(12, 4.5)
        mt.lineTo(20, 18.5)
        p.drawPath(mt)
        p.drawLine(QPointF(8.2, 13.5), QPointF(15.8, 13.5))

    p.end()
    pm.setDevicePixelRatio(dpr)
    icon = QIcon(pm)
    _ICON_CACHE[key] = icon
    return icon
