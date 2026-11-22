from datetime import date

import pytest

from energy_pipeline.storage import build_raw_path, save_raw_xml

SAMPLE_XML = b'<?xml version="1.0" encoding="UTF-8"?>\n<GL_MarketDocument>\xc5\x81\xc3\xb3d\xc5\xba</GL_MarketDocument>\n'


def test_save_raw_xml_preserves_bytes(tmp_path):
    """
    Checks that the saved file contains exactly the original bytes
    """
    path = tmp_path / "response.xml"

    saved_path = save_raw_xml(SAMPLE_XML, path)

    assert saved_path == path
    assert path.read_bytes() == SAMPLE_XML


def test_save_raw_xml_creates_missing_directories(tmp_path):
    """
    Checks that missing parent directories are created automatically
    """
    path = build_raw_path(tmp_path, "PL", date(2026, 11, 15))

    save_raw_xml(SAMPLE_XML, path)

    assert path == tmp_path / "entsoe" / "actual_load" / "PL" / "2026-11-15.xml"
    assert path.is_file()


def test_save_raw_xml_does_not_overwrite_existing_file(tmp_path):
    """
    Checks that an existing file is not overwritten
    """
    path = tmp_path / "response.xml"
    path.write_bytes(b"original")

    with pytest.raises(FileExistsError):
        save_raw_xml(SAMPLE_XML, path)

    assert path.read_bytes() == b"original"
