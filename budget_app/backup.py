import zipfile
from datetime import datetime
from pathlib import Path

DATA_FILES = ["transactions.jsonl", "categories.jsonl", "budgets.jsonl"]


def create_backup(data_dir: str = "data") -> Path:
    source = Path(data_dir)
    files = [source / name for name in DATA_FILES if (source / name).exists()]
    if not files:
        raise ValueError(f"백업할 데이터가 없습니다: {source}")

    out_dir = source.parent / "backups"
    out_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = out_dir / f"backup_{stamp}.zip"
    tmp = target.with_name(target.name + ".tmp")

    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for file in files:
            z.write(file, arcname=file.name)
    tmp.replace(target)
    return target