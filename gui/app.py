import wx
import os

from kicad_sch import Schematics
from gui.panels import ComponentListPanel, NetViewerPanel
from gui.chat import ChatPanel
from gui.watcher import DirectoryWatcher, EVT_FILE_CHANGED, EVT_BIND_FILE_CHANGED

ID_OPEN = wx.NewIdRef()
ID_WATCH_DIR = wx.NewIdRef()
ID_WATCH_STOP = wx.NewIdRef()


class MainFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="SchemAI", size=(1100, 700))
        self.schematic = None
        self.filepath = None
        self.watcher = DirectoryWatcher(self)

        self._create_menu()
        self._create_toolbar()
        self._create_layout()
        self._create_statusbar()

        self.Bind(EVT_BIND_FILE_CHANGED, self._on_file_changed)
        self.Bind(wx.EVT_CLOSE, self._on_close)

    def _create_menu(self):
        menubar = wx.MenuBar()

        file_menu = wx.Menu()
        open_item = file_menu.Append(ID_OPEN, "&Open Schematic...\tCtrl+O")
        file_menu.AppendSeparator()
        watch_item = file_menu.Append(ID_WATCH_DIR, "&Watch Directory...")
        stop_watch_item = file_menu.Append(ID_WATCH_STOP, "&Stop Watching")
        file_menu.AppendSeparator()
        quit_item = file_menu.Append(wx.ID_EXIT, "&Quit\tCtrl+Q")

        menubar.Append(file_menu, "&File")
        self.SetMenuBar(menubar)

        self.Bind(wx.EVT_MENU, self._on_open, open_item)
        self.Bind(wx.EVT_MENU, self._on_watch_dir, watch_item)
        self.Bind(wx.EVT_MENU, self._on_stop_watch, stop_watch_item)
        self.Bind(wx.EVT_MENU, self._on_quit, quit_item)

    def _create_toolbar(self):
        self.toolbar = self.CreateToolBar()
        self.toolbar.AddTool(ID_OPEN, "Open", wx.ArtProvider.GetBitmap(wx.ART_FILE_OPEN, wx.ART_TOOLBAR, (16, 16)), "Open schematic")
        self.toolbar.Realize()

    def _create_layout(self):
        splitter = wx.SplitterWindow(self, style=wx.SP_LIVE_UPDATE)

        left_panel = wx.Panel(splitter)
        left_sizer = wx.BoxSizer(wx.VERTICAL)

        self.notebook = wx.Notebook(left_panel)

        self.comp_panel = ComponentListPanel(self.notebook)
        self.comp_panel.on_component_activated = self._on_component_focus
        self.notebook.AddPage(self.comp_panel, "Components")

        self.net_panel = NetViewerPanel(self.notebook)
        self.notebook.AddPage(self.net_panel, "Nets")

        left_sizer.Add(self.notebook, 1, wx.EXPAND)
        left_panel.SetSizer(left_sizer)

        self.chat_panel = ChatPanel(splitter)

        splitter.SplitVertically(left_panel, self.chat_panel, 350)
        splitter.SetMinimumPaneSize(250)

        self.splitter = splitter

    def _create_statusbar(self):
        self.statusbar = self.CreateStatusBar(3)
        self.statusbar.SetStatusWidths([-2, -1, -1])
        self.statusbar.SetStatusText("No file loaded", 0)
        self.statusbar.SetStatusText("Components: 0", 1)
        self.statusbar.SetStatusText("Nets: 0", 2)

    def _on_open(self, event):
        with wx.FileDialog(
            self,
            "Open KiCad Schematic",
            wildcard="KiCad Schematic (*.kicad_sch)|*.kicad_sch|All files (*.*)|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dlg:
            if dlg.ShowModal() == wx.ID_CANCEL:
                return
            self._load_file(dlg.GetPath())

    def _load_file(self, filepath):
        try:
            self.schematic = Schematics(filepath)
            self.filepath = filepath
        except Exception as e:
            wx.MessageBox(f"Error loading schematic:\n{e}", "Error", wx.OK | wx.ICON_ERROR)
            return

        self.comp_panel.set_components(self.schematic.components)
        self.net_panel.set_nets(self.schematic.nets)
        self.chat_panel.set_schematic(self.schematic)

        name = os.path.basename(filepath)
        self.SetTitle(f"SchemAI - {name}")
        self.statusbar.SetStatusText(name, 0)
        self.statusbar.SetStatusText(f"Components: {len(self.schematic.components)}", 1)
        self.statusbar.SetStatusText(f"Nets: {len(self.schematic.nets)}", 2)

        directory = os.path.dirname(os.path.abspath(filepath))
        self.watcher.start(directory, target_file=filepath)

    def _on_file_changed(self, event):
        if event.filepath == self.filepath and self.filepath:
            self._load_file(self.filepath)

    def _on_component_focus(self, ref):
        self.chat_panel.focus_component(ref)

    def _on_watch_dir(self, event):
        with wx.DirDialog(self, "Select directory to watch") as dlg:
            if dlg.ShowModal() == wx.ID_CANCEL:
                return
            directory = dlg.GetPath()
            target = self.filepath if self.filepath else None
            self.watcher.start(directory, target_file=target)
            self.statusbar.SetStatusText(f"Watching: {directory}", 0)

    def _on_stop_watch(self, event):
        self.watcher.stop()
        if self.filepath:
            self.statusbar.SetStatusText(os.path.basename(self.filepath), 0)
        else:
            self.statusbar.SetStatusText("Not watching", 0)

    def _on_quit(self, event):
        self.Close()

    def _on_close(self, event):
        self.watcher.stop()
        self.Destroy()
