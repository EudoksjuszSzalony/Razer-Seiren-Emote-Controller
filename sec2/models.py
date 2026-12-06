"""Read-only, metadata-first Qt models for the SEC 2.0 emote library."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QAbstractListModel, QModelIndex, Property, QSortFilterProxyModel, Qt, QUrl, Signal

from media_library import LIBRARY_SUFFIXES


@dataclass(frozen=True)
class EmoteEntry:
    path: Path
    name: str
    animated: bool

    @property
    def url(self) -> str:
        return QUrl.fromLocalFile(str(self.path)).toString()


class EmoteLibraryModel(QAbstractListModel):
    """Scan only filenames on startup; image decoding belongs to Qt's async Image."""

    countChanged = Signal()
    NAME = int(Qt.ItemDataRole.UserRole) + 1
    URL = NAME + 1
    ANIMATED = NAME + 2
    FILE = NAME + 3

    def __init__(self, folder: Path, parent=None):
        super().__init__(parent)
        self.folder = Path(folder)
        self._entries: list[EmoteEntry] = []
        self.refresh()

    def roleNames(self):
        return {
            self.NAME: b"emoteName",
            self.URL: b"emoteUrl",
            self.ANIMATED: b"isAnimated",
            self.FILE: b"fileName",
        }

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._entries)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._entries):
            return None
        entry = self._entries[index.row()]
        return {
            self.NAME: entry.name,
            self.URL: entry.url,
            self.ANIMATED: entry.animated,
            self.FILE: entry.path.name,
        }.get(role)

    @Property(int, notify=countChanged)
    def count(self):
        return len(self._entries)

    def entry_at(self, row: int):
        return self._entries[row]

    def refresh(self):
        try:
            files = sorted(
                (p for p in self.folder.iterdir()
                 if p.is_file() and p.suffix.lower() in LIBRARY_SUFFIXES),
                key=lambda p: p.name.casefold(),
            )
        except (FileNotFoundError, PermissionError, OSError):
            files = []
        entries = [
            EmoteEntry(path=p, name=p.stem, animated=p.suffix.lower() == ".gif")
            for p in files
        ]
        self.beginResetModel()
        self._entries = entries
        self.endResetModel()
        self.countChanged.emit()


class EmoteFilterModel(QSortFilterProxyModel):
    """Filter over in-memory metadata; never reread files when filtering or resizing."""

    queryChanged = Signal()
    categoryChanged = Signal()
    visibleCountChanged = Signal()

    def __init__(self, source: EmoteLibraryModel, parent=None):
        super().__init__(parent)
        self._query = ""
        self._category = "all"
        self.setDynamicSortFilter(True)
        self.setSourceModel(source)
        for signal in (self.modelReset, self.rowsInserted, self.rowsRemoved,
                       self.layoutChanged):
            signal.connect(lambda *args: self.visibleCountChanged.emit())

    @Property(str, notify=queryChanged)
    def query(self):
        return self._query

    @query.setter
    def query(self, value):
        value = (value or "").strip().casefold()
        if self._query != value:
            self._query = value
            self._refilter()
            self.queryChanged.emit()
            self.visibleCountChanged.emit()

    @Property(str, notify=categoryChanged)
    def category(self):
        return self._category

    @category.setter
    def category(self, value):
        value = value if value in ("all", "animated", "static") else "all"
        if value != self._category:
            self._category = value
            self._refilter()
            self.categoryChanged.emit()
            self.visibleCountChanged.emit()

    @Property(int, notify=visibleCountChanged)
    def visibleCount(self):
        return self.rowCount()

    def _refilter(self):
        if hasattr(self, "beginFilterChange"):
            self.beginFilterChange()
            self.endFilterChange(QSortFilterProxyModel.Direction.Rows)
        else:
            self.invalidateFilter()  # Qt 6.8 compatibility

    def filterAcceptsRow(self, source_row, source_parent):
        entry = self.sourceModel().entry_at(source_row)
        if self._query and self._query not in entry.name.casefold():
            return False
        if self._category == "animated" and not entry.animated:
            return False
        if self._category == "static" and entry.animated:
            return False
        return True
