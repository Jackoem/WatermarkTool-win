import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile


SOURCE = Path(__file__).parent
ROOT = SOURCE.parent
RELEASE = (SOURCE / "VERSION").read_text(encoding="ascii").strip()
PRODUCT = f"水印助手-{RELEASE}"
APP = SOURCE / "package" / "WatermarkTool"
RUNTIME = APP / "runtime"
PYTHON = Path(sys.base_prefix)
VERSION = f"{sys.version_info.major}{sys.version_info.minor}"
PACKAGE = ROOT / f"WatermarkTool-{RELEASE}-Windows.zip"


def build():
    RUNTIME.mkdir(parents=True, exist_ok=True)
    for name in ("python.exe", f"python{VERSION}.dll", "python3.dll", "LICENSE.txt"):
        shutil.copy2(PYTHON / name, RUNTIME)
    for dll in PYTHON.glob("vcruntime*.dll"):
        shutil.copy2(dll, RUNTIME)
    for name in ("_ctypes.pyd", "_winapi.pyd", "libffi-8.dll", "select.pyd", "_socket.pyd", "_bz2.pyd", "_lzma.pyd", "unicodedata.pyd"):
        extension = PYTHON / "DLLs" / name
        if extension.exists():
            shutil.copy2(extension, RUNTIME)
    for dll in (PYTHON / "DLLs").glob("libffi*.dll"):
        shutil.copy2(dll, RUNTIME)
    excluded = {"site-packages", "__pycache__", "test", "tests", "ensurepip", "tkinter", "turtledemo", "idlelib"}
    library = PYTHON / "Lib"
    for source in sorted(library.rglob("*.py")):
        relative = source.relative_to(library)
        if not excluded.intersection(relative.parts):
            destination = RUNTIME / "Lib" / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
    (RUNTIME / "stdlib.zip").unlink(missing_ok=True)
    (RUNTIME / f"python{VERSION}._pth").write_text("Lib\n.\n..\n", encoding="ascii")

    for name in ("launcher.py", "local_host.py", "WatermarkTool.html"):
        shutil.copy2(SOURCE / name, APP)
    pdfjs = SOURCE / "node_modules" / "pdfjs-dist"
    if not pdfjs.is_dir():
        pdfjs = ROOT / "local-watermark" / "node_modules" / "pdfjs-dist"
    pdf_output = APP / "pdfjs"
    pdf_output.mkdir(exist_ok=True)
    for name in ("pdf.min.mjs", "pdf.worker.min.mjs"):
        shutil.copy2(pdfjs / "legacy" / "build" / name, pdf_output)
    shutil.copy2(pdfjs / "LICENSE", pdf_output)
    for name in ("cmaps", "standard_fonts", "wasm", "iccs"):
        shutil.copytree(pdfjs / name, pdf_output / name, dirs_exist_ok=True)
    compiler = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    sdk = Path(os.environ.get("WATERMARK_WEBVIEW2_SDK", r"C:\Program Files (x86)\Microsoft Office\root\Office16\ADDINS\Microsoft Power Query for Excel Integrated\bin"))
    webview_core = "Microsoft.Web.WebView2.Core.dll"
    webview_forms = "Microsoft.Web.WebView2.WinForms.dll"
    for name in (webview_core, webview_forms, "WebView2Loader.dll"):
        shutil.copy2(sdk / name, APP)
    loader = (APP / "WebView2Loader.dll").read_bytes()
    header = struct.unpack_from("<I", loader, 60)[0]
    machine = struct.unpack_from("<H", loader, header + 4)[0]
    platform = {0x14c: "x86", 0x8664: "x64"}[machine]
    shutil.copy2(SOURCE / "WindowHost.exe.config", APP)
    subprocess.run(
        [str(compiler), "/nologo", "/target:winexe", f"/platform:{platform}",
         f"/win32manifest:{SOURCE / 'WindowHost.manifest'}",
         "/reference:System.Windows.Forms.dll", "/reference:System.Drawing.dll",
         f"/reference:{APP / webview_core}", f"/reference:{APP / webview_forms}",
         f"/out:{APP / 'WindowHost.exe'}", str(SOURCE / "WindowHost.cs")],
        check=True,
    )
    (APP / "WatermarkTool.exe").unlink(missing_ok=True)
    (RUNTIME / "pythonw.exe").unlink(missing_ok=True)
    executable = APP / "水印助手.exe"
    subprocess.run(
        [str(compiler), "/nologo", "/target:winexe", "/platform:anycpu",
         "/reference:System.Windows.Forms.dll", f"/out:{executable}", str(SOURCE / "StartWatermark.cs")],
        check=True,
    )
    subprocess.run(
        [str(RUNTIME / "python.exe"), "-I", "-B", "-c",
         "from pathlib import Path; from local_host import AppServer; AppServer(Path.cwd()).server_close()"],
        cwd=APP, check=True, timeout=15,
    )
    subprocess.run([str(executable), "--verify"], check=True, timeout=40)
    with zipfile.ZipFile(PACKAGE, "w", zipfile.ZIP_DEFLATED) as output:
        for item in sorted(APP.rglob("*")):
            relative = item.relative_to(APP)
            if item.is_file() and "__pycache__" not in relative.parts:
                if item == executable:
                    relative = relative.with_name(f"{PRODUCT}.exe")
                output.write(item, Path(PRODUCT) / relative)
    with zipfile.ZipFile(PACKAGE) as output:
        assert output.testzip() is None
        assert f"{PRODUCT}/{PRODUCT}.exe" in output.namelist()
        assert output.read(f"{PRODUCT}/WatermarkTool.html") == (SOURCE / "WatermarkTool.html").read_bytes()
    print(PACKAGE, PACKAGE.stat().st_size, hashlib.sha256(PACKAGE.read_bytes()).hexdigest())


if __name__ == "__main__":
    build()
