"""把简历 md 转成单页 A4 PDF。
策略:md → HTML(头像 base64 内嵌 + 紧凑 CSS) → Edge headless 渲染 → PDF。
"""
import base64
import os
import re
import subprocess
import sys
from pathlib import Path

import markdown

DESKTOP = Path(r"C:\Users\54025\Desktop")
MD_FILE = DESKTOP / "简历 - 副本 (2).md"
AVATAR = DESKTOP / "avatar.jpg"
HTML_OUT = DESKTOP / "简历 - 副本 (2).html"
PDF_OUT = DESKTOP / "盛健康-简历.pdf"

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_edge() -> str:
    for p in EDGE_CANDIDATES:
        if Path(p).exists():
            return p
    raise FileNotFoundError("未找到 Edge,请改用 Chrome/Chromium")


def embed_avatar_b64(path: Path) -> str:
    if not path.exists():
        return ""
    data = path.read_bytes()
    mime = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else f"image/{path.suffix[1:]}"
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


def build_html(md_text: str, avatar_uri: str) -> str:
    md_text = re.sub(
        r'src="\./avatar\.jpg"',
        f'src="{avatar_uri}"',
        md_text,
    )
    html_body = markdown.markdown(
        md_text,
        extensions=["extra", "sane_lists", "smarty"],
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>简历</title>
</head>
<body>
{html_body}
</body>
</html>"""


COMPACT_CSS = """
@page {
    size: A4;
    margin: 0;
}

* { box-sizing: border-box; }

html, body {
    font-family: "Microsoft YaHei", "微软雅黑", "PingFang SC", Arial, sans-serif;
    font-size: 10pt;
    line-height: 1.35;
    color: #111;
    margin: 0;
    padding: 0;
    page-break-after: avoid;
    page-break-before: avoid;
}

h1 {
    font-size: 18pt;
    margin: 0 0 1mm 0;
    font-weight: 700;
    text-align: center;
    display: block;
}

h2 {
    font-size: 12pt;
    margin: 2.5mm 0 1mm 0;
    border-bottom: 1pt solid #333;
    padding-bottom: 0.5mm;
    font-weight: 700;
    page-break-after: avoid;
}

h3 {
    font-size: 10.5pt;
    margin: 1.5mm 0 0.5mm 0;
    font-weight: 700;
    page-break-after: avoid;
}

p { margin: 0.5mm 0; }

blockquote {
    margin: 0.5mm 0;
    padding-left: 3mm;
    color: #444;
    border-left: 2pt solid #888;
    font-size: 9.5pt;
}

ul, ol {
    margin: 0.8mm 0 1mm 0;
    padding-left: 5mm;
}

li { margin: 0.2mm 0; }
li > p { margin: 0; }

strong { color: #000; }

hr {
    border: none;
    border-top: 0.5pt solid #bbb;
    margin: 1.5mm 0;
}

img[alt="头像"] {
    float: right;
    width: 20mm;
    height: 20mm;
    object-fit: cover;
    margin: 0 0 2mm 4mm;
    page-break-inside: avoid;
}
"""


def render_with_edge(html_path: Path, pdf_path: Path, edge_exe: str):
    # A4 = 210mm x 297mm,Edge 用 inch,1 inch = 25.4mm
    # 8.27 x 11.69 in
    cmd = [
        edge_exe,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--print-to-pdf-paper-width-px=794",   # A4 width @ 96dpi (210mm)
        "--print-to-pdf-paper-height-px=1123", # A4 height @ 96dpi (297mm)
        "--print-to-pdf-margin-top-px=38",      # 10mm
        "--print-to-pdf-margin-bottom-px=38",
        "--print-to-pdf-margin-left-px=46",     # 12mm
        "--print-to-pdf-margin-right-px=46",
        f"--print-to-pdf={pdf_path}",
        f"file:///{html_path.as_posix()}",
    ]
    print("[run]", " ".join(cmd))
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        print("[stderr]", proc.stderr)
        raise RuntimeError("Edge 渲染失败")


def main():
    if not MD_FILE.exists():
        raise FileNotFoundError(MD_FILE)

    md_text = MD_FILE.read_text(encoding="utf-8")
    avatar_uri = embed_avatar_b64(AVATAR)
    if not avatar_uri:
        print(f"[warn] 头像未找到: {AVATAR}")

    html = build_html(md_text, avatar_uri)
    # 把 CSS 用 <style> 内嵌,避免 Edge 对外链 CSS 的处理差异
    html = html.replace("</head>", f"<style>{COMPACT_CSS}</style></head>")

    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"[ok] HTML 已写出: {HTML_OUT}")

    edge = find_edge()
    print(f"[ok] 使用 Edge: {edge}")

    render_with_edge(HTML_OUT, PDF_OUT, edge)
    print(f"[ok] PDF 已写出: {PDF_OUT}")

    size_kb = PDF_OUT.stat().st_size / 1024
    print(f"[info] PDF 大小: {size_kb:.1f} KB")


if __name__ == "__main__":
    main()