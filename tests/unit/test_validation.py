import pytest

from energy_pipeline.entsoe.validation import (
    EntsoeResponseError,
    validate_actual_load_response,
)

VALID_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<GL_MarketDocument xmlns="urn:iec62325.351:tc57wg16:451-6:generationloaddocument:3:0">
    <mRID>abc123</mRID>
</GL_MarketDocument>
"""

ACKNOWLEDGEMENT_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<Acknowledgement_MarketDocument xmlns="urn:iec62325.351:tc57wg16:451-1:acknowledgementdocument:7:0">
    <Reason>
        <code>999</code>
        <text>No matching data found</text>
    </Reason>
</Acknowledgement_MarketDocument>
"""


def test_valid_gl_market_document_passes():
    """
    Checks that a namespaced GL_MarketDocument is accepted
    """
    validate_actual_load_response(VALID_XML)


def test_acknowledgement_document_raises_with_reason():
    """
    Checks that an acknowledgement document is rejected and its reason is reported
    """
    with pytest.raises(EntsoeResponseError, match="No matching data found"):
        validate_actual_load_response(ACKNOWLEDGEMENT_XML)


def test_malformed_xml_raises():
    """
    Checks that broken XML is rejected
    """
    with pytest.raises(EntsoeResponseError, match="not valid XML"):
        validate_actual_load_response(b"<GL_MarketDocument>")


def test_unexpected_root_raises():
    """
    Checks that an unknown document type is rejected
    """
    with pytest.raises(EntsoeResponseError, match="Unexpected XML root element: html"):
        validate_actual_load_response(b"<html><body>Gateway error</body></html>")
