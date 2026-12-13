from datetime import date
from pathlib import Path

import pandas as pd


def build_raw_path(base_dir: Path, country: str, day: date) -> Path:
    """
    Builds the path for a raw XML file, e.g. data/raw/entsoe/actual_load/PL/2026-11-15.xml
    """
    if not country.isalpha():
        raise ValueError(f"Invalid country code: {country!r}")

    file_name = f"{day.isoformat()}.xml"
    return base_dir / "entsoe" / "actual_load" / country.upper() / file_name


def save_raw_xml(content: bytes, path: Path) -> Path:
    """
    Saves raw XML bytes to disk. Raises FileExistsError if the file already exists.
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    # "xb" = exclusive create, binary: fails instead of overwriting an existing file
    with path.open("xb") as file:
        file.write(content)

    return path


def save_parquet(df: pd.DataFrame, path: Path) -> Path:
    """
    Saves a DataFrame as a Parquet file (PyArrow engine), without the index.
    Raises FileExistsError if the file already exists.
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    # "xb" fails before anything is written if the file exists, so the cleanup
    # below can only ever remove a file created by this call
    with path.open("xb") as file:
        try:
            df.to_parquet(file, engine="pyarrow", index=False)
        except BaseException:
            file.close()
            path.unlink()
            raise

    return path
