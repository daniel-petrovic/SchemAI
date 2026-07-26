import wx
import threading


class ChatPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.schematic = None
        self._busy = False

        sizer = wx.BoxSizer(wx.VERTICAL)

        header = wx.StaticText(self, label="SchemAI Chat")
        header.SetFont(wx.Font(12, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        sizer.Add(header, 0, wx.ALL, 6)

        self.history = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2 | wx.HSCROLL,
        )
        self.history.SetFont(wx.Font(10, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        sizer.Add(self.history, 1, wx.EXPAND | wx.ALL, 4)

        input_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.input = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.input.SetHint("Ask about the circuit...")
        self.input.Bind(wx.EVT_TEXT_ENTER, self._on_send)
        input_sizer.Add(self.input, 1, wx.EXPAND | wx.RIGHT, 4)

        self.send_btn = wx.Button(self, label="Send")
        self.send_btn.Bind(wx.EVT_BUTTON, self._on_send)
        input_sizer.Add(self.send_btn, 0)

        sizer.Add(input_sizer, 0, wx.EXPAND | wx.ALL, 4)

        help_text = wx.StaticText(self, label="Commands: /list, /nets, /focus <ref>, /raw")
        help_text.SetFont(wx.Font(9, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_ITALIC, wx.FONTWEIGHT_NORMAL))
        sizer.Add(help_text, 0, wx.LEFT | wx.BOTTOM, 8)

        self.SetSizer(sizer)

    def set_schematic(self, schematic):
        self.schematic = schematic
        self._append_system(f"Loaded: {len(schematic.components)} components, {len(schematic.nets)} nets")

    def focus_component(self, ref):
        if not self.schematic:
            self._append_system("No schematic loaded.")
            return
        ref = ref.upper()
        refs = {ref}
        for n in self.schematic.nets:
            conn_refs = [c[0] for c in n["connections"]]
            if ref in conn_refs:
                for c in n["connections"]:
                    refs.add(c[0])
        data = self.schematic.to_yaml(filter_refs=list(refs))
        self._append_user(f"/focus {ref}")
        self._ask_llm(f"Explain this subcircuit focused on component {ref}:\n\n{data}")

    def _on_send(self, event):
        if self._busy:
            return
        text = self.input.GetValue().strip()
        if not text:
            return
        self.input.SetValue("")
        self._append_user(text)

        if not self.schematic:
            self._append_system("No schematic loaded. Open a .kicad_sch file first.")
            return

        if text == "/list":
            lines = []
            for c in self.schematic.components:
                tag = " (power)" if c.get("is_power") else ""
                lines.append(f"  {c['ref']}: {c['value']}{tag}")
            self._append_system("\n".join(lines))
            return

        if text.startswith("/nets"):
            parts = text.split(maxsplit=1)
            filt = parts[1] if len(parts) > 1 else ""
            lines = []
            count = 0
            for n in self.schematic.nets:
                if filt and filt not in n["name"] and not any(filt in c[0] for c in n["connections"]):
                    continue
                conns = ", ".join(f"{c[0]}:{c[1]}" for c in n["connections"])
                lines.append(f"  {n['name']}: [{conns}]")
                count += 1
            lines.append(f"  ({count} nets shown)")
            self._append_system("\n".join(lines))
            return

        if text.startswith("/focus"):
            parts = text.split(maxsplit=1)
            if len(parts) < 2:
                self._append_system("Usage: /focus <component_ref>")
                return
            self.focus_component(parts[1])
            return

        if text == "/raw":
            self._append_system(self.schematic.to_yaml())
            return

        data = self.schematic.to_yaml()
        self._ask_llm(data, question=text)

    def _ask_llm(self, circuit_data, question=""):
        from llm_interface import explain

        self._busy = True
        self.send_btn.Disable()
        self.input.Disable()

        def run():
            try:
                result = explain(circuit_data, question=question)
                wx.CallAfter(self._append_ai, result)
            except Exception as e:
                wx.CallAfter(self._append_system, f"Error: {e}")
            finally:
                wx.CallAfter(self._llm_done)

        threading.Thread(target=run, daemon=True).start()

    def _llm_done(self):
        self._busy = False
        self.send_btn.Enable()
        self.input.Enable()
        self.input.SetFocus()

    def _append_user(self, text):
        self.history.SetDefaultStyle(wx.TextAttr(wx.Colour(0, 0, 180)))
        self.history.AppendText(f"You: {text}\n\n")
        self.history.SetDefaultStyle(wx.TextAttr(wx.NullColour))

    def _append_ai(self, text):
        self.history.SetDefaultStyle(wx.TextAttr(wx.Colour(0, 120, 0)))
        self.history.AppendText(f"SchemAI: {text}\n\n")
        self.history.SetDefaultStyle(wx.TextAttr(wx.NullColour))

    def _append_system(self, text):
        self.history.SetDefaultStyle(wx.TextAttr(wx.Colour(120, 120, 120)))
        self.history.AppendText(f"{text}\n\n")
        self.history.SetDefaultStyle(wx.TextAttr(wx.NullColour))
