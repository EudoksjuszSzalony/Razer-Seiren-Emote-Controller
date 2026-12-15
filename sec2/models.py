"""Lazy, file-versioned metadata for the SEC 2.0 emote library.

Only small directory metadata is collected on the GUI thread. Pillow opens
media files on a dedicated, interruptible QThread. The view and QML delegates
never scan GIF frames during resize or scrolling.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
import re
from urllib.parse import quote

from PIL import Image
from PySide6.QtCore import (
    QAbstractListModel, QModelIndex, Property, QSortFilterProxyModel, Qt,
    QThread, Signal,
)

from media_library import LIBRARY_SUFFIXES


def display_emote_name(stem: str) -> str:
    """Make numbered legacy filenames readable without renaming stored media."""
    name = re.sub(r"^\d+_", "", stem).replace("_", " ").strip()
    return name or stem


def frame_count_from_file(path: Path) -> int:
    """Read animation count only, on a worker; 0 means unreadable."""
    try:
        with Image.open(path) as image:
            return max(1, int(getattr(image, "n_frames", 1)))
    except (OSError, ValueError, SyntaxError, EOFError, Image.DecompressionBombError):
        return 0


@dataclass(frozen=True)
class EmoteEntry:
    path: Path
    name: str
    stamp: tuple[int, int]  # (mtime_ns, byte size)
    frame_count: int | None = None

    @property
    def animated(self) -> bool:
        return self.frame_count is not None and self.frame_count > 1

    @property
    def url(self) -> str:
        # The provider is rooted in EMOTES_DIR; never embed an absolute path.
        # Versioning invalidates QML's image cache when media changes on disk.
        return (f"image://secemotes/{quote(self.path.name, safe='')}"
                f"?v={self.stamp[0]}-{self.stamp[1]}")


class FrameMetadataWorker(QThread):
    """Batch image metadata without modifying Qt models from this thread."""

    batchReady = Signal(int, object)

    def __init__(self, generation: int, tasks: list[tuple[str, tuple[int, int]]]):
        super().__init__()
        self.generation = generation
        self.tasks = tasks

    def run(self):
        batch = []
        for filename, stamp in self.tasks:
            if self.isInterruptionRequested():
                break
            batch.append((filename, stamp, frame_count_from_file(Path(filename))))
            if len(batch) >= 24:
                self.batchReady.emit(self.generation, batch)
                batch = []
        if batch and not self.isInterruptionRequested():
            self.batchReady.emit(self.generation, batch)


class EmoteLibraryModel(QAbstractListModel):
    """The model owns versioned metadata; the preview provider owns pixels."""

    countChanged = Signal()
    pendingChanged = Signal()
    NAME = int(Qt.ItemDataRole.UserRole) + 1
    URL = NAME + 1
    ANIMATED = NAME + 2
    FILE = NAME + 3
    FRAMES = NAME + 4

    def __init__(self, folder: Path, parent=None, *, auto_metadata=True):
        super().__init__(parent)
        self.folder = Path(folder)
        self._entries: list[EmoteEntry] = []
        self._row_by_file: dict[str, int] = {}
        self._metadata_cache: dict[tuple[str, tuple[int, int]], int] = {}
        self._workers: set[FrameMetadataWorker] = set()
        self._generation = 0
        self._pending = 0
        self._auto_metadata = auto_metadata
        self.refresh()

    def roleNames(self):
        return {
            self.NAME: b"emoteName",
            self.URL: b"emoteUrl",
            self.ANIMATED: b"isAnimated",
            self.FILE: b"fileName",
            self.FRAMES: b"frameCount",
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
            self.FRAMES: -1 if entry.frame_count is None else entry.frame_count,
        }.get(role)

    @Property(int, notify=countChanged)
    def count(self):
        return len(self._entries)

    @Property(int, notify=pendingChanged)
    def pendingCount(self):
        return self._pending

    def entry_at(self, row: int):
        return self._entries[row]

    def entry_by_filename(self, filename: str):
        for entry in self._entries:
            if entry.path.name == filename:
                return entry
        return None

    def refresh(self):
        """Reconcile files; reuse n_frames for unchanged (name, mtime, size)."""
        self._generation += 1
        for worker in self._workers:
            worker.requestInterruption()

        entries = []
        try:
            files = sorted(
                (p for p in self.folder.iterdir()
                 if p.is_file() and p.suffix.lower() in LIBRARY_SUFFIXES),
                key=lambda p: p.name.casefold(),
            )
        except (FileNotFoundError, PermissionError, OSError):
            files = []
        for p in files:
            try:
                st = p.stat()
            except (FileNotFoundError, PermissionError, OSError):
                continue
            stamp = (st.st_mtime_ns, st.st_size)
            cached = self._metadata_cache.get((str(p), stamp))
            entries.append(EmoteEntry(p, display_emote_name(p.stem), stamp, cached))

        valid_stamps = {(str(e.path), e.stamp) for e in entries}
        self._metadata_cache = {
            key: value for key, value in self._metadata_cache.items()
            if key in valid_stamps
        }
        self.beginResetModel()
        self._entries = entries
        self._row_by_file = {str(entry.path): i for i, entry in enumerate(entries)}
        self.endResetModel()
        self.countChanged.emit()
        self._update_pending()
        if self._auto_metadata:
            self.start_metadata_scan()

    def _update_pending(self):
        current = sum(entry.frame_count is None for entry in self._entries)
        if current != self._pending:
            self._pending = current
            self.pendingChanged.emit()

    def start_metadata_scan(self):
        """Safe to call repeatedly: in-flight files are handled by this worker."""
        tasks = [
            (str(entry.path), entry.stamp)
            for entry in self._entries if entry.frame_count is None
        ]
        if not tasks:
            return
        # A previous scan for this generation is already running.
        if any(worker.generation == self._generation and worker.isRunning()
               for worker in self._workers):
            return
        worker = FrameMetadataWorker(self._generation, tasks)
        self._workers.add(worker)
        worker.batchReady.connect(self._apply_metadata_batch)
        worker.finished.connect(lambda w=worker: self._workers.discard(w))
        worker.start()

    def _apply_metadata_batch(self, generation: int, batch: list):
        if generation != self._generation:
            return
        for filename, stamp, frames in batch:
            row = self._row_by_file.get(filename)
            if row is None:
                continue
            entry = self._entries[row]
            if entry.stamp != stamp or entry.frame_count is not None:
                continue
            self._metadata_cache[(filename, stamp)] = frames
            self._entries[row] = replace(entry, frame_count=frames)
            index = self.index(row, 0)
            self.dataChanged.emit(index, index, [self.ANIMATED, self.FRAMES])
        self._update_pending()

    def shutdown(self):
        """Finish safely before QApplication or test fixtures are destroyed."""
        for worker in tuple(self._workers):
            worker.requestInterruption()
        for worker in tuple(self._workers):
            worker.wait()
        self._workers.clear()


class EmoteFilterModel(QSortFilterProxyModel):
    """Filter over in-memory metadata; never reread files during resize."""

    queryChanged = Signal()
    categoryChanged = Signal()
    sortModeChanged = Signal()
    visibleCountChanged = Signal()

    def __init__(self, source: EmoteLibraryModel, parent=None):
        super().__init__(parent)
        self._query = ""
        self._category = "all"
        self._sort_mode = "default"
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

    @Property(str, notify=sortModeChanged)
    def sortMode(self):
        return self._sort_mode

    @sortMode.setter
    def sortMode(self, value):
        if value not in ("default", "name-asc", "name-desc"):
            value = "default"
        if value == self._sort_mode:
            return
        self._sort_mode = value
        if value == "default":
            self.sort(-1)
        else:
            self.setSortRole(EmoteLibraryModel.NAME)
            order = (Qt.SortOrder.AscendingOrder if value == "name-asc"
                     else Qt.SortOrder.DescendingOrder)
            self.sort(0, order)
        self.sortModeChanged.emit()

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
        if (self._query and self._query not in entry.name.casefold()
                and self._query not in entry.path.stem.casefold()):
            return False
        if self._category == "animated":
            return entry.animated
        if self._category == "static":
            return entry.frame_count == 1
        return True
