#!/usr/bin/env python3
import sys
import wx
from gui.app import MainFrame


def main():
    app = wx.App(False)
    frame = MainFrame()
    frame.Show()

    if len(sys.argv) > 1:
        frame._load_file(sys.argv[1])

    app.MainLoop()


if __name__ == "__main__":
    main()
