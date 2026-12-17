# SAMPLE VALUES – replace with your own; generic ingredient/product names.
import os
import datetime
import io
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import openpyxl
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image as PILImage, UnidentifiedImageError
from pypdf import PdfWriter

app = FastAPI(title="batchflow PDF Service")

SHEET_FORMULA = "Formula_Product_X"
SHEET_BACHING = "Baching_Record"
SHEET_LOG = "Log_Batch"
SHEET_SPECS = "Specs"
ALL_SHEETS = [SHEET_FORMULA, SHEET_BACHING, SHEET_LOG, SHEET_SPECS]
PRINT_AREA = {SHEET_FORMULA: "A1:L21"}

SPEC_ROW = {"ABV": 3, "SG": 4, "DENSITY": 5, "PH": 6, "BRIX": 7}

                                                                            
                                                                     
                                                                       
                                                                            
                                                                           
           
HOLIDAYS_BY_YEAR = {
    int(year): {datetime.date.fromisoformat(day) for day in days}
    for year, days in json.loads(os.environ.get("BATCHFLOW_HOLIDAYS_JSON", "{}")).items()
}


def _holidays_for_year(year: int) -> set:
    if year not in HOLIDAYS_BY_YEAR:
        raise HTTPException(
            status_code=422,
            detail=(
                f"No tengo la lista de feriados de {year} cargada -- pedile a operator la lista "
                f"y agregala a HOLIDAYS_BY_YEAR en main.py (y en bridge.py) antes de seguir. "
                f"Sin esto la fecha de Baching_Record saldria mal en silencio."
            ),
        )
    return HOLIDAYS_BY_YEAR[year]


def _prev_business_day(d: datetime.date) -> datetime.date:
    d -= datetime.timedelta(days=1)
    while d.weekday() >= 5 or d in _holidays_for_year(d.year):
        d -= datetime.timedelta(days=1)
    return d


                                                                            
                                                                          
                                                                        
                                                                           
                                                                         
                                                                           
                                                                         
                                                                  
# SAMPLE VALUES – replace with your own
SENTINELS = {
    (SHEET_BACHING, "F29"): ("label", "WG"),
    (SHEET_BACHING, "F30"): ("label", "PG"),
    (SHEET_FORMULA, "K21"): ("formula_contains", "ROUNDUP(J21"),
    (SHEET_FORMULA, "L21"): ("formula_contains", "K21*2"),
}


def _verify_sentinels(wb: openpyxl.Workbook) -> None:
    problems = []
    for (sheet, coord), (kind, expected) in SENTINELS.items():
        actual = wb[sheet][coord].value
        if kind == "label":
            if str(actual).strip() != expected:
                problems.append(f"{sheet}!{coord} deberia decir '{expected}' pero dice {actual!r}")
        elif kind == "formula_contains":
            exp = expected if isinstance(expected, tuple) else (expected,)
            if not (isinstance(actual, str) and any(e in actual for e in exp)):
                problems.append(f"{sheet}!{coord} deberia tener una formula con '{expected}' pero tiene {actual!r}")
    if problems:
        raise HTTPException(
            status_code=422,
            detail=(
                "La plantilla Formularios.xlsx parece haber cambiado de estructura -- "
                + "; ".join(problems)
                + ". No se calcularon valores para el Tracker/correo, revisar el archivo antes de reintentar."
            ),
        )


def _convert_to_pdf(xlsx_path: Path, workdir: Path) -> Path:
                                                                          
                                                                             
                                                                           
                                                                        
                                                          
    profile_dir = workdir / "lo_profile"
    try:
        result = subprocess.run(
            [
                "soffice", "--headless",
                f"-env:UserInstallation=file://{profile_dir}",
                "--convert-to", "pdf", "--outdir", str(workdir), str(xlsx_path),
            ],
            capture_output=True, text=True, timeout=60,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="LibreOffice tardo mas de 60s convirtiendo a PDF -- probablemente el archivo esta corrupto o el servidor esta sobrecargado. No reintentar automaticamente sin revisar.",
        )
    pdf_path = xlsx_path.with_suffix(".pdf")
    if result.returncode != 0 or not pdf_path.exists():
        raise HTTPException(
            status_code=500,
            detail=f"fallo la conversion a PDF (returncode={result.returncode}): {result.stdout} {result.stderr}",
        )
    return pdf_path


def _fill_common(wb: openpyxl.Workbook, meta: dict):
    ingredient_a_gal = float(meta["ingredient_a_gal"])
    batch = str(meta["batch_number"])

    ws_formula = wb[SHEET_FORMULA]
    ws_formula["D4"] = ingredient_a_gal
    ws_formula["G7"] = f"Batch # {batch}"

    ws_baching = wb[SHEET_BACHING]
    if meta.get("initial_proof"):
        ws_baching["K8"] = float(meta["initial_proof"])
    if meta.get("tank_number"):
        ws_baching["D8"] = meta["tank_number"]

    fecha_str = meta.get("fecha", "")
    if fecha_str:
        batch_day = datetime.datetime.strptime(fecha_str, "%m/%d/%Y").date()
        pre_batch_day = _prev_business_day(batch_day)
                                                                             
                                                                  
        ws_baching["B11"] = pre_batch_day
        ws_baching["B12"] = pre_batch_day
        ws_baching["B13"] = batch_day
        ws_baching["B14"] = batch_day
        ws_baching["B15"] = batch_day

                                                                             
                                                                            
                                                                             
                                                                             
    ws_formula["C21"] = "=+Baching_Record!G29"

    ws_log = wb[SHEET_LOG]
    if meta.get("source_batch"):
        ws_log["B11"] = meta["source_batch"]
    fecha = meta.get("fecha", "")
    ws_log["E41"] = f"Product X\nBatch # {batch}\n{fecha}"

    ws_log["D51"] = str(meta.get("operator_name", ""))

    ws_specs = wb[SHEET_SPECS]
    lecturas = meta.get("lecturas", {})
    for param, row in SPEC_ROW.items():
        if param in lecturas and lecturas[param] not in (None, ""):
            value = float(lecturas[param])
            if param == "ABV":
                                                                                           
                value = value / 100
            ws_specs[f"B{row}"] = value

                                                                        
                                                                            
                                                    
    ws_log["B8"] = "Product X"
    ws_log["B9"] = "=+Baching_Record!G29"
    ws_log["B13"] = "=+Baching_Record!J29"

    for sheet in ALL_SHEETS:
        s = wb[sheet]
                                                                            
                                                                            
                                                                           
                                                                     
        s.print_area = PRINT_AREA.get(sheet, s.dimensions)
        s.page_setup.orientation = "portrait" if sheet == SHEET_LOG else "landscape"
        s.page_setup.fitToWidth = 1
        s.page_setup.fitToHeight = 1
        s.sheet_properties.pageSetUpPr.fitToPage = True

    wb.calculation.fullCalcOnLoad = True


def _recalculate(xlsx_path: Path, workdir: Path) -> Path:
                                                                            
                                                                             
                                                                           
                                                                            
                                          
    precalc_dir = workdir / "precalc"
    precalc_dir.mkdir()
    profile_dir = workdir / "lo_profile_precalc"
    try:
        result = subprocess.run(
            [
                "soffice", "--headless", f"-env:UserInstallation=file://{profile_dir}",
                "--convert-to", "xlsx", "--outdir", str(precalc_dir), str(xlsx_path),
            ],
            capture_output=True, text=True, timeout=60,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="LibreOffice tardo mas de 60s recalculando el workbook -- probablemente el archivo esta corrupto o el servidor esta sobrecargado. No reintentar automaticamente sin revisar.",
        )
    out_path = precalc_dir / xlsx_path.name
    if result.returncode != 0 or not out_path.exists():
        raise HTTPException(
            status_code=500,
            detail=f"fallo el recalculo (returncode={result.returncode}): {result.stdout} {result.stderr}",
        )
    return out_path


def _export_single_sheet(src_path: Path, sheet_name: str, workdir: Path) -> Path:
                                                                          
                                                                            
                                                                              
                                                                 
                                                                         
                                                                              
                                                                         
                                                                            
    recalced_path = _recalculate(src_path, workdir)
    ws_values = openpyxl.load_workbook(recalced_path, data_only=True)[sheet_name]

    wb = openpyxl.load_workbook(src_path)
    ws = wb[sheet_name]
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith("="):
                cell.value = ws_values[cell.coordinate].value

    for name in list(wb.sheetnames):
        if name != sheet_name:
            del wb[name]

    ws.print_area = ws.dimensions
    ws.page_setup.orientation = "portrait" if sheet_name == SHEET_LOG else "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    out_path = workdir / f"{sheet_name.replace(' ', '_').replace('.', '')}.xlsx"
    wb.save(out_path)
    return _convert_to_pdf(out_path, workdir)


@app.get("/health")
def health():
    return {"status": "ok", "libreoffice": shutil.which("soffice") is not None}


@app.post("/foto-a-pdf")
async def foto_a_pdf(file: UploadFile = File(...)):
    """Converts a single instrument photo (jpg/png) into a standalone one-page PDF.
    Kept separate from /generar-paquete's 'combinado' target so n8n can convert each
    QC photo with a plain HTTP Request node (fixed single-file upload) instead of a
    Code node building a dynamic multipart body."""
    workdir = Path(tempfile.mkdtemp(prefix="batchflow_foto_"))
    try:
        photo_bytes = await file.read()
        out_path = workdir / "foto.pdf"
        try:
            with PILImage.open(io.BytesIO(photo_bytes)) as img:
                img.convert("RGB").save(out_path, "PDF")
        except UnidentifiedImageError:
            raise HTTPException(
                status_code=422,
                detail="No pude leer la foto -- puede estar corrupta o en un formato no soportado. Volve a mandarla.",
            )
        pdf_bytes = out_path.read_bytes()
        filename = Path(file.filename or "foto").stem + ".pdf"
        headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
        return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


@app.post("/generar-formula")
async def generar_formula(file: UploadFile = File(...), data: str = Form(...)):
    try:
        meta = json.loads(data)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"campo 'data' no es JSON valido: {e}")

    batch_number = str(meta.get("batch_number", "")).strip()
    ingredient_a_gal = meta.get("ingredient_a_gal")
    if not batch_number or ingredient_a_gal in (None, ""):
        raise HTTPException(status_code=400, detail="batch_number y ingredient_a_gal son obligatorios")

    workdir = Path(tempfile.mkdtemp(prefix="batchflow_"))
    xlsx_path = workdir / "formula.xlsx"
    try:
        xlsx_path.write_bytes(await file.read())
        wb = openpyxl.load_workbook(xlsx_path)
        if SHEET_FORMULA not in wb.sheetnames:
            raise HTTPException(status_code=422, detail=f"la plantilla no tiene una hoja '{SHEET_FORMULA}'")
        for name in list(wb.sheetnames):
            if name != SHEET_FORMULA:
                del wb[name]
        ws = wb[SHEET_FORMULA]
        ws["D4"] = float(ingredient_a_gal)
        ws["G7"] = f"Batch # {batch_number}"
        wb.calculation.fullCalcOnLoad = True
        ws.print_area = "A1:L21"
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 1
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        wb.save(xlsx_path)

        pdf_path = _convert_to_pdf(xlsx_path, workdir)
        pdf_bytes = pdf_path.read_bytes()
        headers = {"Content-Disposition": f'attachment; filename="Formula_{batch_number}.pdf"'}
        return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


TARGET_SHEET = {"formula": SHEET_FORMULA, "baching": SHEET_BACHING, "log": SHEET_LOG, "specs": SHEET_SPECS}
TARGET_FILENAME_PREFIX = {"formula": "Formula", "baching": "Baching_Record", "log": "Log_Batch", "specs": "Specs"}


def _append_photo_pages(base_pdf: Path, photos: list[bytes], workdir: Path) -> Path:
    writer = PdfWriter()
    writer.append(str(base_pdf))
    for i, photo_bytes in enumerate(photos):
        img_pdf_path = workdir / f"foto_{i}.pdf"
        with PILImage.open(__import__("io").BytesIO(photo_bytes)) as img:
            img.convert("RGB").save(img_pdf_path, "PDF")
        writer.append(str(img_pdf_path))
    out_path = workdir / "with_photos.pdf"
    with open(out_path, "wb") as f:
        writer.write(f)
    return out_path


@app.post("/generar-paquete")
async def generar_paquete(
    file: UploadFile = File(...),
    data: str = Form(...),
    fotos: list[UploadFile] = File([]),
):
    """Returns ONE PDF per call, picked by meta['target']:
    'formula' | 'baching' | 'log' | 'specs' -> that single sheet, one page.
    'combinado' -> all 4 sheets in one multi-page PDF, plus one extra page
    per file in `fotos` (only used for this target -- the individual sheet
    PDFs never carry photos).
    Filling happens on every call so each request is self-contained (safe to
    retry, no shared state between the 5 calls a batch close makes). The
    public version does not include personal signature assets."""
    try:
        meta = json.loads(data)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"campo 'data' no es JSON valido: {e}")

    batch_number = str(meta.get("batch_number", "")).strip()
    target = str(meta.get("target", "")).strip().lower()
    if not batch_number or meta.get("ingredient_a_gal") in (None, ""):
        raise HTTPException(status_code=400, detail="batch_number y ingredient_a_gal son obligatorios")
    if target not in TARGET_SHEET and target != "combinado":
        raise HTTPException(status_code=400, detail="target debe ser: formula, baching, log, specs o combinado")

    workdir = Path(tempfile.mkdtemp(prefix="batchflow_pkg_"))
    master_path = workdir / "master.xlsx"
    try:
        master_path.write_bytes(await file.read())

        wb = openpyxl.load_workbook(master_path)
        for sheet in ALL_SHEETS:
            if sheet not in wb.sheetnames:
                raise HTTPException(status_code=422, detail=f"la plantilla no tiene una hoja '{sheet}'")
        _fill_common(wb, meta)
        filled_path = workdir / "filled.xlsx"
        wb.save(filled_path)

        if target == "combinado":
            pdf_path = _convert_to_pdf(filled_path, workdir)
            photo_bytes_list = [await f.read() for f in fotos if f is not None and f.filename]
            if photo_bytes_list:
                pdf_path = _append_photo_pages(pdf_path, photo_bytes_list, workdir)
            filename = f"Batch_{batch_number}_Completo.pdf"
        else:
            pdf_path = _export_single_sheet(filled_path, TARGET_SHEET[target], workdir)
            filename = f"{TARGET_FILENAME_PREFIX[target]}_{batch_number}.pdf"

        pdf_bytes = pdf_path.read_bytes()
        headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
        return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


@app.post("/combinar-pdfs")
async def combinar_pdfs(
    batch_number: str = Form(...),
    log_batch: UploadFile = File(...),
    baching_record: UploadFile = File(...),
    specs: UploadFile = File(...),
    formula: UploadFile = File(...),
    foto1: UploadFile = File(None),
    foto2: UploadFile = File(None),
):
    """Merges the batch's already-generated individual PDFs into one combined
    document, in the fixed order: Log_Batch, foto(s) (0-2, order between them
    doesn't matter), Baching_Record, Specs, Formula. Pure PDF-page concatenation
    (no xlsx/LibreOffice work) -- kept isolated from /generar-paquete so n8n can
    call this with a plain HTTP Request node per foto-count variant (0/1/2),
    same reasoning as /foto-a-pdf: no Code node building a dynamic multipart body."""
    workdir = Path(tempfile.mkdtemp(prefix="batchflow_combinar_"))
    try:
        ordered = [log_batch]
        if foto1 is not None and foto1.filename:
            ordered.append(foto1)
        if foto2 is not None and foto2.filename:
            ordered.append(foto2)
        ordered += [baching_record, specs, formula]

        writer = PdfWriter()
        for i, f in enumerate(ordered):
            part_path = workdir / f"part_{i}.pdf"
            part_path.write_bytes(await f.read())
            writer.append(str(part_path))

        out_path = workdir / "combinado.pdf"
        with open(out_path, "wb") as out:
            writer.write(out)

        pdf_bytes = out_path.read_bytes()
        filename = f"PDF_Completo_{batch_number}.pdf"
        headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
        return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


@app.post("/valores-tracker")
async def valores_tracker(file: UploadFile = File(...), data: str = Form(...)):
    """Returns computed values the X:\\ Tracker bridge (bridge.py) needs, read from
    the same filled+recalculated workbook /generar-paquete builds internally:
    Baching_Record!G29 (WG batch), Baching_Record!G30 (PG batch), and
    Formula_Product_X!L21 (cases). Kept isolated so bridge.py never has to open or
    recalculate Formularios.xlsx itself -- it just asks this service for the numbers."""
    try:
        meta = json.loads(data)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"campo 'data' no es JSON valido: {e}")

    batch_number = str(meta.get("batch_number", "")).strip()
    if not batch_number or meta.get("ingredient_a_gal") in (None, ""):
        raise HTTPException(status_code=400, detail="batch_number y ingredient_a_gal son obligatorios")

    workdir = Path(tempfile.mkdtemp(prefix="batchflow_valores_"))
    master_path = workdir / "master.xlsx"
    try:
        master_path.write_bytes(await file.read())

        wb = openpyxl.load_workbook(master_path)
        for sheet in ALL_SHEETS:
            if sheet not in wb.sheetnames:
                raise HTTPException(status_code=422, detail=f"la plantilla no tiene una hoja '{sheet}'")
        _verify_sentinels(wb)
        _fill_common(wb, meta)
        filled_path = workdir / "filled.xlsx"
        wb.save(filled_path)

        recalced_path = _recalculate(filled_path, workdir)
        wbv = openpyxl.load_workbook(recalced_path, data_only=True)
        wg_batch = wbv[SHEET_BACHING]["G29"].value
        pg_batch = wbv[SHEET_BACHING]["G30"].value
        cases = wbv[SHEET_FORMULA]["L21"].value
        palets = wbv[SHEET_FORMULA]["K21"].value

        return {"wg_batch": wg_batch, "pg_batch": pg_batch, "cases": cases, "palets": palets}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
