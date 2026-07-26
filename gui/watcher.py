import wx
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

EXTENSION = ".kicad_sch"

EVT_FILE_CHANGED = wx.NewEventType()
EVT_BIND_FILE_CHANGED = wx.PyEventBinder(EVT_FILE_CHANGED, 1)


class FileChangedEvent(wx.PyCommandEvent):
    def __init__(self, filepath):
        super().__init__(EVT_FILE_CHANGED)
        self.filepath = filepath


class _Handler(FileSystemEventHandler):
    def __init__(self, parent, target_file=None):
        super().__init__()
        self.parent = parent
        self.target_file = os.path.abspath(target_file) if target_file else None

    def on_modified(self, event):
        if event.is_directory:
            return
        if not event.src_path.endswith(EXTENSION):
            return
        abs_path = os.path.abspath(event.src_path)
        if self.target_file and abs_path != self.target_file:
            return
        wx.PostEvent(self.parent, FileChangedEvent(abs_path))


class DirectoryWatcher:
    def __init__(self, parent):
        self.parent = parent
        self.observer = None
        self.watched_dir = None

    def start(self, directory, target_file=None):
        self.stop()
        self.watched_dir = os.path.abspath(directory)
        self.observer = Observer()
        handler = _Handler(self.parent, target_file)
        self.observer.schedule(handler, self.watched_dir, recursive=False)
        self.observer.daemon = True
        self.observer.start()

    def stop(self):
        if self.observer and self.observer.is_alive():
            self.observer.stop()
            self.observer.join(timeout=2)
        self.observer = None
        self.watched_dir = None

    @property
    def active(self):
        return self.observer is not None and self.observer.is_alive()
