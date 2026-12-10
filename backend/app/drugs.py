"""Medicine list: import from the Kaggle "A-Z Medicine Dataset of India" CSV (or the bundled sample), search, and the /drugs API.

What this is: a list of product NAMES with the ingredients the source printed for each. It is used to give patients and doctors a limited, searchable
choice instead of free typing. It is NOT a clinical reference: it carries no interactions, no contraindications, no dosing, and it is not reviewed.
Prices in the source file are deliberately NOT imported (this app shows no price data)."""
import csv, hashlib, io, re, zipfile
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, delete, insert, func
from sqlalchemy.orm import Session
from . import models as m
from .db import get_db

# ---------------------------------------------------------------- parsing
_WS = re.compile(r"\s+")
_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
_STRENGTH_GROUP = re.compile(r"^(.*?)\s*\(([^()]*)\)\s*$")
def norm(s: str) -> str: return _WS.sub(" ", (s or "").strip()).lower()
def tokens(s: str) -> list[str]: return _TOKEN.findall((s or "").lower())

def parse_ingredient(text: str) -> dict | None:
    """'Amoxycillin (500mg)' -> {'name': 'Amoxycillin', 'strength': '500mg'}. The last bracket is a strength only if it contains a digit."""
    t = _WS.sub(" ", (text or "").strip())
    if not t or t.lower() in {"nan", "none", "null", "-"}: return None
    mt = _STRENGTH_GROUP.match(t)
    if mt and mt.group(1) and re.search(r"\d", mt.group(2)): return {"name": mt.group(1).strip()[:120], "strength": mt.group(2).strip()[:40]}
    return {"name": t[:120], "strength": None}

def composition_text(ings: list[dict]) -> str:
    return " + ".join(f"{i['name']} ({i['strength']})" if i.get("strength") else i["name"] for i in ings)

# Source column -> our field. Matching ignores case, spaces, underscores and the price column's currency sign.
_COLS = {"id": "id", "name": "name", "isdiscontinued": "discontinued", "manufacturername": "manufacturer", "type": "form",
         "packsizelabel": "pack", "shortcomposition1": "c1", "shortcomposition2": "c2", "shortcomposition3": "c3"}
def _key(h: str) -> str: return re.sub(r"[^a-z0-9]", "", (h or "").lower())

class ImportError_(Exception): pass

def _open_csv(path: Path):
    """Returns (text_stream, display_name). Accepts a .csv or the .zip that Kaggle downloads (uses the first .csv inside)."""
    if path.suffix.lower() == ".zip":
        zf = zipfile.ZipFile(path); names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not names: raise ImportError_(f"{path.name} contains no .csv file")
        return io.TextIOWrapper(zf.open(names[0]), encoding="utf-8-sig", newline=""), names[0]
    return open(path, encoding="utf-8-sig", newline=""), path.name

def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest()

def import_csv(db: Session, path: str | Path, *, key: str = "az", label: str = "A-Z Medicine Dataset of India (Kaggle)", is_sample: bool = False, batch: int = 5000) -> dict:
    """Replace the medicine list with the contents of the file, in one transaction. Raises ImportError_ with a plain message if the file is not usable."""
    path = Path(path)
    if not path.exists(): raise ImportError_(f"File not found: {path}")
    stream, shown = _open_csv(path)
    with stream:
        rd = csv.reader(stream)
        try: header = next(rd)
        except StopIteration: raise ImportError_("The file is empty")
        idx = {}   # field -> column number; the first matching column wins if a field appears twice
        for i, h in enumerate(header):
            f = _COLS.get(_key(h))
            if f and f not in idx: idx[f] = i
        if "name" not in idx or "c1" not in idx:
            raise ImportError_("This does not look like the A-Z medicine dataset. Needed columns: name, short_composition1 "
                               f"(also used when present: id, Is_discontinued, manufacturer_name, type, pack_size_label, short_composition2). Found: {', '.join(header[:12])}")
        get = lambda row, f: (row[idx[f]].strip() if f in idx and idx[f] < len(row) else "")
        db.execute(delete(m.Drug)); db.execute(delete(m.DrugSource))
        seen_keys: set = set(); buf: list[dict] = []; read = imported = 0; skipped = {"no_name": 0, "duplicate": 0}
        for n, row in enumerate(rd, 1):
            if not any(c.strip() for c in row): continue
            read += 1
            name = _WS.sub(" ", get(row, "name"))[:200]
            if not name: skipped["no_name"] += 1; continue
            ings = [x for x in (parse_ingredient(get(row, f)) for f in ("c1", "c2", "c3")) if x]
            manu = get(row, "manufacturer")[:200] or None
            dedupe = (norm(name), norm(manu or ""), tuple(norm(composition_text([i])) for i in ings))
            if dedupe in seen_keys: skipped["duplicate"] += 1; continue
            seen_keys.add(dedupe)
            sid = get(row, "id") or f"r{n}"
            nn = norm(name)
            buf.append({"id": f"{key}-{sid}", "name": name, "name_norm": nn, "search_text": " ".join(tokens(nn) + [t for i in ings for t in tokens(i["name"])]),
                        "manufacturer": manu, "form": get(row, "form")[:60] or None, "pack": get(row, "pack")[:100] or None, "ingredients": ings,
                        "discontinued": get(row, "discontinued").strip().lower() in {"true", "1", "yes"}})
            imported += 1
            if len(buf) >= batch: db.execute(insert(m.Drug), buf); buf = []
        if buf: db.execute(insert(m.Drug), buf)
        if not imported: db.rollback(); raise ImportError_("No usable rows found in the file")
        skipped_total = sum(skipped.values())
        db.add(m.DrugSource(key=key, label=label, file_name=shown, sha256=_sha256(path), rows_read=read, rows_imported=imported, rows_skipped=skipped_total, is_sample=is_sample))
        db.commit()
    return {"read": read, "imported": imported, "skipped": skipped, "file": shown}

# ---------------------------------------------------------------- search
def _like_escape(s: str) -> str: return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

def view(d: m.Drug) -> dict:
    return {"id": d.id, "name": d.name, "composition": composition_text(d.ingredients or []), "ingredients": d.ingredients or [],
            "manufacturer": d.manufacturer, "pack": d.pack, "form": d.form, "discontinued": d.discontinued}

def search(db: Session, q: str, limit: int = 10, include_discontinued: bool = False) -> list[m.Drug]:
    """Names that START with the query come first; then names/ingredients containing every word of the query. Case-insensitive."""
    qn = norm(q); toks = tokens(qn)
    if len(qn) < 2 or not toks: return []
    base = select(m.Drug)
    if not include_discontinued: base = base.where(m.Drug.discontinued.is_(False))
    if db.get_bind().dialect.name == "sqlite":    # index-friendly range scan (LIKE would not use the index here)
        prefix = base.where(m.Drug.name_norm >= qn, m.Drug.name_norm < qn + "\uffff")
    else:
        prefix = base.where(m.Drug.name_norm.like(_like_escape(qn) + "%", escape="\\"))
    out = list(db.scalars(prefix.order_by(m.Drug.name_norm).limit(limit)))
    if len(out) < limit:
        have = {d.id for d in out}; cond = base
        for t in toks: cond = cond.where(m.Drug.search_text.like("%" + _like_escape(t) + "%", escape="\\"))
        if have: cond = cond.where(m.Drug.id.not_in(have))
        out += list(db.scalars(cond.order_by(func.length(m.Drug.name_norm), m.Drug.name_norm).limit(limit - len(out))))
    return out

def get_drug(db: Session, drug_id: str) -> m.Drug:
    d = db.get(m.Drug, drug_id)
    if not d: raise HTTPException(422, "That medicine is not in the medicine list. Pick one from the search results.")
    return d

# ---------------------------------------------------------------- API
router = APIRouter(tags=["drugs"])
from .main import current_user  # noqa: E402  (same pattern as the other routers)

@router.get("/drugs/search")
def drugs_search(q: str = Query("", max_length=100), limit: int = Query(10, ge=1, le=25), include_discontinued: bool = False,
                 user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return {"query": q, "results": [view(d) for d in search(db, q, limit, include_discontinued)]}

@router.get("/drugs/meta")
def drugs_meta(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.scalar(select(m.DrugSource).order_by(m.DrugSource.imported_at.desc()))
    if not s: return {"loaded": False, "count": 0, "note": "No medicine list has been imported yet. Run: python import_drugs.py <file.csv>"}
    return {"loaded": True, "label": s.label, "is_sample": s.is_sample, "count": s.rows_imported, "imported_at": s.imported_at, "file": s.file_name, "sha256": s.sha256,
            "note": "A list of product names and the ingredients the source printed for each. Not clinically reviewed. It has no interaction, dosing or price data."}

@router.get("/drugs/{drug_id}")
def drugs_get(drug_id: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    d = db.get(m.Drug, drug_id)
    if not d: raise HTTPException(404, "Not found")
    return view(d)
