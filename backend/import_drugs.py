"""Import the medicine list (Kaggle "A-Z Medicine Dataset of India" CSV, or the .zip Kaggle gives you) into the database.
Usage:   python import_drugs.py path/to/A_Z_medicines_dataset_of_India.csv        (or the .zip)
         python import_drugs.py --sample                                         (the small bundled sample; for demos and tests)
Replaces the whole list in one transaction. Prices in the file are NOT imported. Safe to re-run."""
import sys, time
from pathlib import Path
from app import config
from app.db import Base, engine, SessionLocal
from app import drugs
def main(argv):
    if not argv or argv[0] in ("-h", "--help"): print(__doc__); return 0
    Base.metadata.create_all(engine)
    sample = argv[0] == "--sample"
    path = Path(__file__).parent / "data" / "sample_drugs.csv" if sample else Path(argv[0]).expanduser()
    db = SessionLocal(); t = time.time()
    try:
        r = drugs.import_csv(db, path, key="sample" if sample else "az", label="Bundled SAMPLE list (not the Kaggle data)" if sample else "A-Z Medicine Dataset of India (Kaggle)", is_sample=sample)
    except drugs.ImportError_ as e:
        print(f"Import failed: {e}"); return 1
    finally: db.close()
    print(f"Imported {r['imported']:,} medicines from {r['file']} in {time.time()-t:.1f}s (rows read: {r['read']:,}; skipped: {r['skipped']}).")
    print("Not imported by design: prices. Reminder: this is a list of names and ingredients, not a clinical reference.")
    return 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
