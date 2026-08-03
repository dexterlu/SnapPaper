from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap, QColor, QPainter

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
LOGO_PATH = ASSETS_DIR / "logo.png"

# Standard Windows/macOS/Linux icon sizes requested for title bars, taskbars,
# and alt-tab switchers.
ICON_SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def _create_fallback_icon() -> QIcon:
    """Generates a dynamic 32x32 QIcon, used only if the logo asset is absent."""
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    painter.setBrush(QColor("#89B4FA"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(2, 2, 28, 28)

    painter.setPen(QColor("#11111B"))
    font = painter.font()
    font.setPixelSize(18)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "S")
    painter.end()

    return QIcon(pixmap)


def load_app_icon() -> QIcon:
    """Loads the SnapPaper logo as a multi-resolution QIcon, falling back to a
    generated placeholder if the asset is missing. Each taskbar/title-bar size
    is baked explicitly from the source image instead of handing Qt a single
    large pixmap, so the icon stays crisp at 16-32px instead of being scaled
    down on the fly."""
    if not LOGO_PATH.exists():
        return _create_fallback_icon()

    source = QPixmap(str(LOGO_PATH))
    icon = QIcon()
    for size in ICON_SIZES:
        icon.addPixmap(source.scaled(
            size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
        ))
    return icon
