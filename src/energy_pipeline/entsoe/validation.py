import xml.etree.ElementTree as ET


class EntsoeResponseError(Exception):
    """Raised when an ENTSO-E response does not contain the expected data document."""


def validate_actual_load_response(content: bytes) -> None:
    """
    Checks that an ENTSO-E response is a GL_MarketDocument (actual load data).
    Raises EntsoeResponseError for malformed XML, acknowledgement (error) documents
    and unexpected document types.
    """
    try:
        root = ET.fromstring(content)
    except ET.ParseError as err:
        raise EntsoeResponseError(f"Response is not valid XML: {err}") from err

    # ElementTree stores namespaced tags as "{namespace}LocalName" - keep only the local name
    root_name = root.tag.rsplit("}", 1)[-1]

    if root_name == "GL_MarketDocument":
        return

    if root_name == "Acknowledgement_MarketDocument":
        # "{*}" matches any namespace
        reason = root.findtext("{*}Reason/{*}text") or "no reason given"
        raise EntsoeResponseError(f"ENTSO-E returned an acknowledgement document: {reason}")

    raise EntsoeResponseError(f"Unexpected XML root element: {root_name}")
