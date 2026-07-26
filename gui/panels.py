import wx


class ComponentListPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.components = []
        self.on_component_activated = None

        sizer = wx.BoxSizer(wx.VERTICAL)

        self.filter_input = wx.TextCtrl(self)
        self.filter_input.SetHint("Filter components...")
        self.filter_input.Bind(wx.EVT_TEXT, self._on_filter)
        sizer.Add(self.filter_input, 0, wx.EXPAND | wx.ALL, 4)

        self.list_box = wx.ListBox(self)
        self.list_box.Bind(wx.EVT_LISTBOX_DCLICK, self._on_double_click)
        sizer.Add(self.list_box, 1, wx.EXPAND | wx.ALL, 4)

        self.detail = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self.detail.SetMinSize((-1, 80))
        sizer.Add(self.detail, 0, wx.EXPAND | wx.ALL, 4)

        self.SetSizer(sizer)

    def set_components(self, components):
        self.components = components
        self._repopulate()

    def _repopulate(self, filter_text=""):
        self.list_box.Clear()
        ft = filter_text.lower()
        for c in self.components:
            ref = c.get("ref", "?")
            value = c.get("value", "")
            tag = " (power)" if c.get("is_power") else ""
            display = f"{ref}: {value}{tag}"
            if ft and ft not in ref.lower() and ft not in value.lower():
                continue
            self.list_box.Append(display, c)

    def _on_filter(self, event):
        self._repopulate(self.filter_input.GetValue())

    def _on_double_click(self, event):
        idx = self.list_box.GetSelection()
        if idx == wx.NOT_FOUND:
            return
        comp = self.list_box.GetClientData(idx)
        if comp and self.on_component_activated:
            self.on_component_activated(comp["ref"])
        if comp:
            ref = comp["ref"]
            value = comp.get("value", "")
            lib = comp.get("lib_id", "?")
            pins = comp.get("pins", [])
            power = "Yes" if comp.get("is_power") else "No"
            detail = (
                f"Reference: {ref}\n"
                f"Value: {value}\n"
                f"Library: {lib}\n"
                f"Pins: {', '.join(str(p) for p in pins)}\n"
                f"Power: {power}"
            )
            self.detail.SetValue(detail)


class NetViewerPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.nets = []
        self.on_net_selected = None

        sizer = wx.BoxSizer(wx.VERTICAL)

        self.filter_input = wx.TextCtrl(self)
        self.filter_input.SetHint("Filter nets...")
        self.filter_input.Bind(wx.EVT_TEXT, self._on_filter)
        sizer.Add(self.filter_input, 0, wx.EXPAND | wx.ALL, 4)

        self.list_box = wx.ListBox(self)
        self.list_box.Bind(wx.EVT_LISTBOX, self._on_select)
        sizer.Add(self.list_box, 1, wx.EXPAND | wx.ALL, 4)

        self.detail = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self.detail.SetMinSize((-1, 80))
        sizer.Add(self.detail, 0, wx.EXPAND | wx.ALL, 4)

        self.SetSizer(sizer)

    def set_nets(self, nets):
        self.nets = nets
        self._repopulate()

    def _repopulate(self, filter_text=""):
        self.list_box.Clear()
        ft = filter_text.lower()
        for n in self.nets:
            name = n.get("name", "")
            if ft and ft not in name.lower():
                conns = n.get("connections", [])
                if not any(ft in f"{c[0]}:{c[1]}" for c in conns):
                    continue
            self.list_box.Append(name, n)

    def _on_filter(self, event):
        self._repopulate(self.filter_input.GetValue())

    def _on_select(self, event):
        idx = self.list_box.GetSelection()
        if idx == wx.NOT_FOUND:
            return
        net = self.list_box.GetClientData(idx)
        if net:
            conns = net.get("connections", [])
            lines = [f"Net: {net['name']}", f"Connections ({len(conns)}):"]
            for ref, pin in conns:
                lines.append(f"  {ref} pin {pin}")
            self.detail.SetValue("\n".join(lines))
