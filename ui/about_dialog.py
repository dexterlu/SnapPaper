from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLayout
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap

from core.version import __version__
from ui.icons import LOGO_PATH, load_app_icon

GITHUB_URL = "https://github.com/dexterlu/SnapPaper"


class AboutDialog(QDialog):
    """Simple About dialog - app identity, version, and where to find/report
    the project. Relies on the same parent-cascaded QSS theming as
    SettingsDialog (object-named accent button) rather than inline palette
    colors, since it never needs to re-skin itself after the fact."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("關於 SnapPaper")
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        # The dialog's own size is derived entirely from this layout's
        # content instead of a hardcoded (width, height) guess - an earlier
        # hardcoded height clipped the logo pixmap because the guess didn't
        # actually fit everything below it. Width is controlled below via
        # the wrapping tagline label's maximumWidth, not setFixedWidth on
        # the dialog itself - SetFixedSize computes size from the layout's
        # sizeHint and would silently override any width set that way.
        layout.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)

        logo_label = QLabel()
        # Load the pixmap directly at the one size actually needed, rather
        # than building the full 10-size QIcon load_app_icon() produces for
        # the taskbar/title-bar just to throw away 9 of them - this runs
        # every time the dialog opens, not once at startup.
        if LOGO_PATH.exists():
            logo_pixmap = QPixmap(str(LOGO_PATH)).scaled(
                96, 96, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
        else:
            logo_pixmap = load_app_icon().pixmap(96, 96)
        logo_label.setPixmap(logo_pixmap)
        logo_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(logo_label)

        name_label = QLabel("SnapPaper 論文快譯通")
        name_label.setObjectName("pane_title_zh")
        name_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        name_label.setStyleSheet("font-size: 16px; font-weight: 600;")
        layout.addWidget(name_label)

        version_label = QLabel(f"v{__version__}")
        version_label.setObjectName("pane_title_en")
        version_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(version_label)

        tagline_label = QLabel("複製即翻——常駐剪貼簿的論文閱讀輔助工具")
        tagline_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        tagline_label.setWordWrap(True)
        # Bounds the dialog's overall width (via SetFixedSize's sizeHint
        # calculation above) by bounding the one label long enough to need
        # wrapping - a plain setFixedWidth() on the dialog doesn't work here
        # since SetFixedSize recomputes and overrides it.
        tagline_label.setMaximumWidth(280)
        layout.addWidget(tagline_label)

        credits_label = QLabel("Built with PyQt6 · EasyOCR")
        credits_label.setObjectName("pane_title_en")
        credits_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(credits_label)

        link_label = QLabel(f'<a href="{GITHUB_URL}">{GITHUB_URL}</a>')
        link_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        link_label.setOpenExternalLinks(True)
        layout.addWidget(link_label)

        layout.addStretch()

        btn_row = QHBoxLayout()
        close_btn = QPushButton("關閉")
        close_btn.setObjectName("accent_btn")
        close_btn.clicked.connect(self.accept)
        btn_row.addStretch()
        btn_row.addWidget(close_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)
