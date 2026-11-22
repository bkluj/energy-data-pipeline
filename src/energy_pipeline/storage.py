from datetime import date
from pathlib import Path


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
