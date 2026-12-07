# PyInstaller build for the desktop app:  pyinstaller raymail.spec
# macOS gives "dist/Raymail.app"; Windows gives the folder "dist/Raymail" with "Raymail.exe"
# (no console) and "raymail.exe" (the command line, with a console) side by side.
import re
import sys

VERSION = re.search(r'^__version__ = "([^"]+)"', open("raymail.py", encoding="utf-8").read(), re.M).group(1)
# macOS: PyInstaller turns the PNG into .icns (needs Pillow); it is on Apple's 1024 grid (824 px tile, room for
# the shadow). Windows: the .ico made by packaging/make_icons.py, whose tile fills the square like other Windows
# apps, with every size made on its own.
ICON = "assets/icon-mac.png" if sys.platform == "darwin" else "app/logo.ico"

# Windows has no time zone database of its own: invite times need the tzdata package's files
TZ = []
if sys.platform == "win32":
    from PyInstaller.utils.hooks import collect_data_files
    TZ = collect_data_files("tzdata")

# Windows: time zones for invites, and WinRT for the notice banners (#131)
WIN_HIDDEN = ["tzdata", "winrt.windows.ui.notifications", "winrt.windows.data.xml.dom",
              "winrt.windows.foundation"] if sys.platform == "win32" else []

a = Analysis(["raymail_app.py"], datas=[("app", "app")] + TZ,
             hiddenimports=["raymail"] + (["UserNotifications"] if sys.platform == "darwin" else []) + WIN_HIDDEN,
             excludes=["tkinter", "unittest", "pydoc"])
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="raymail", console=False, icon=ICON)
    coll = COLLECT(exe, a.binaries, a.datas, name="raymail")
    app = BUNDLE(coll, name="Raymail.app", icon=ICON, bundle_identifier="io.github.erict16.raymail",
                 info_plist={"CFBundleName": "Raymail", "CFBundleDisplayName": "Raymail",
                             "CFBundleShortVersionString": VERSION, "CFBundleVersion": VERSION,
                             "NSHighResolutionCapable": True, "LSMinimumSystemVersion": "11.0",
                             "NSRequiresAquaSystemAppearance": False})
else:
    # Windows: one folder, "dist/Raymail", that the installer (packaging/windows) puts in place (#128).
    # A folder starts faster than a one-file .exe, which unpacks itself into %TEMP% on every start.
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Raymail", console=False, icon=ICON)
    # A window program has no console, so the raymail command is its own small
    # console program beside it. On the Mac the app's own program is the command: <app> cli ...
    c = Analysis(["raymail.py"], excludes=["tkinter", "unittest", "pydoc", "webview"])
    cli = EXE(PYZ(c.pure), c.scripts, [], exclude_binaries=True, name="raymail", console=True, icon=ICON)
    coll = COLLECT(exe, a.binaries, a.datas, cli, c.binaries, c.datas, name="Raymail")
