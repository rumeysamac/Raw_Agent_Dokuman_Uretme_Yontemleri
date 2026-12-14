import asyncio
import concurrent.futures
import html
import json
import os
import re
import time
from datetime import datetime
from typing import Dict

import psutil
from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

from schemas import GorselDokumanVerisi


def _safe_filename(text: str) -> str:
    """Türkçe karakterleri koruyarak güvenli dosya adı üretir."""
    cleaned = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE).strip()
    return re.sub(r"[-\s]+", "_", cleaned)[:60] or "Dokuman"


def _measure_chromium_tree_ram_mb(base_pids: set[int]) -> float:
    """Yeni başlatılan Chromium alt süreçlerinin toplam RAM (RSS) kullanımını MB cinsinden ölçer."""
    toplam_bayt = 0
    for proc in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            name = (proc.info["name"] or "").lower()
            if proc.info["pid"] not in base_pids and ("chrome" in name or "chromium" in name or "headless" in name):
                mem = proc.info["memory_info"]
                if mem:
                    toplam_bayt += mem.rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return round(toplam_bayt / (1024 * 1024), 1)


def _build_html(veri: GorselDokumanVerisi, template_dir: str, template_name: str, bugun: str) -> str:
    """Pydantic verisini Jinja2 HTML şablonuyla birleştirir."""
    context = veri.model_dump()
    context["tarih"] = bugun

    # Tablo satırlarını sütun sayısına göre normalize et (eksik/fazla hücre taşmasını önler)
    for bolum in context.get("bolumler", []):
        tablo = bolum.get("tablo")
        if tablo and tablo.get("sutunlar"):
            n_cols = len(tablo["sutunlar"])
            tablo["satirlar"] = [
                (list(satir) + [""] * n_cols)[:n_cols] for satir in tablo.get("satirlar", [])
            ]

    context["grafik_json"] = json.dumps(context.get("grafik"), ensure_ascii=False).replace("</", "<\\/")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    abs_template_dir = template_dir if os.path.isabs(template_dir) else os.path.join(base_dir, template_dir)

    env = Environment(
        loader=FileSystemLoader(abs_template_dir),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(template_name)
    return template.render(**context)


def _chromium_pdf_worker(html_content: str, pdf_yolu: str, dokuman_turu: str, bugun: str) -> Dict[str, object]:
    """
    Ayrı bir iş parçacığında (thread) başsız Chromium başlatır, JavaScript grafiklerinin
    çizilmesini bekler ve A4 PDF çıktısı alır. Bu yapı Windows'ta hem CLI (asyncio.run)
    hem de Streamlit event loop içinde çakışmadan çalışmayı garanti eder.
    """
    baslangic = time.perf_counter()

    mevcut_chrome_pidleri = {
        p.info["pid"]
        for p in psutil.process_iter(["pid", "name"])
        if p.info.get("name") and ("chrome" in p.info["name"].lower() or "headless" in p.info["name"].lower())
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1024, "height": 1440})

        # 1. HTML ve CSS'i tarayıcıya yükle
        page.set_content(html_content, wait_until="load")

        # 2. V8 JavaScript motorunun SVG/grafik çizimini bitirmesini bekle
        page.wait_for_function("window.__RENDER_READY__ === true", timeout=5000)

        # Chromium tepe RAM kullanımını tarayıcı kapanmadan hemen önce ölç
        chromium_ram_mb = _measure_chromium_tree_ram_mb(mevcut_chrome_pidleri)

        guvenli_tur = html.escape(dokuman_turu)
        header_html = (
            '<div style="width:100%;font-family:Segoe UI,Arial,sans-serif;font-size:7.5pt;'
            'color:#94a3b8;padding:0 16mm;text-align:right;">'
            f"{guvenli_tur} &bull; {bugun}</div>"
        )
        footer_html = (
            '<div style="width:100%;font-family:Segoe UI,Arial,sans-serif;font-size:8pt;'
            'color:#64748b;padding:0 16mm;display:flex;justify-content:space-between;'
            'border-top:1px solid #e2e8f0;padding-top:4px;">'
            f"<span>{guvenli_tur} (Playwright + Chromium)</span>"
            '<span>Sayfa <span class="pageNumber"></span> / <span class="totalPages"></span></span>'
            "</div>"
        )

        # 3. Tarayıcı motorundan vektörel PDF üret
        pdf_bytes = page.pdf(
            path=pdf_yolu,
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template=header_html,
            footer_template=footer_html,
            margin={"top": "18mm", "bottom": "20mm", "left": "16mm", "right": "16mm"},
        )

        browser.close()

    render_sure_ms = round((time.perf_counter() - baslangic) * 1000, 2)
    return {
        "pdf_bytes": pdf_bytes,
        "render_sure_ms": render_sure_ms,
        "chromium_ram_mb": chromium_ram_mb,
    }


async def render_document_playwright(
    veri: GorselDokumanVerisi,
    template_dir: str = "templates",
    template_name: str = "rapor_sablonu.html",
    output_dir: str = "outputs",
) -> Dict[str, object]:
    """Yapısal doküman verisini Headless Chromium üzerinde çalıştırıp PDF'e dönüştürür."""
    bugun = datetime.now().strftime("%d.%m.%Y")
    html_content = _build_html(veri, template_dir, template_name, bugun)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    abs_output_dir = output_dir if os.path.isabs(output_dir) else os.path.join(base_dir, output_dir)
    os.makedirs(abs_output_dir, exist_ok=True)

    dosya_adi = f"{_safe_filename(veri.dokuman_turu)}_{_safe_filename(veri.ana_baslik)}.pdf"
    pdf_yolu = os.path.abspath(os.path.join(abs_output_dir, dosya_adi))

    loop = asyncio.get_running_loop()
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        sonuc = await loop.run_in_executor(
            pool,
            _chromium_pdf_worker,
            html_content,
            pdf_yolu,
            veri.dokuman_turu,
            bugun,
        )

    return {
        "pdf_path": pdf_yolu,
        "pdf_bytes": sonuc["pdf_bytes"],
        "html_content": html_content,
        "dokuman_turu": veri.dokuman_turu,
        "bolum_sayisi": len(veri.bolumler),
        "grafik_var_mi": veri.grafik is not None,
        "render_sure_ms": sonuc["render_sure_ms"],
        "chromium_ram_mb": sonuc["chromium_ram_mb"],
    }
