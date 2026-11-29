import tempfile, subprocess, os

def imprimir_direto_windows(html_recibo):
    fd, tmp_path = tempfile.mkstemp(suffix=".html")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(f"<html><body style='font-family:monospace;font-size:12px;width:75mm;margin:0;padding:4px;'>{html_recibo}</body></html>")
    subprocess.Popen(["rundll32.exe", "mshtml.dll,PrintHTML", tmp_path], shell=True)
