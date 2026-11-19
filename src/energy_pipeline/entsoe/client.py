from datetime import datetime, timezone

import httpx

def build_actual_load_params(
        start: datetime,
        end: datetime,
        bidding_zone: str,
) -> dict[str,str]:


    if start.utcoffset() is None or end.utcoffset() is None:
        raise ValueError("No specified timezone is set")

    if start >= end:
        raise ValueError("Start date must be earlier than end date")

    period_start = start.astimezone(timezone.utc).strftime("%Y%m%d%H%M")    # already string
    period_end = end.astimezone(timezone.utc).strftime("%Y%m%d%H%M")        # already string

    out_bidding_zone_domain = bidding_zone

    document_type = 'A65'
    process_type = 'A16'


    return {
        "documentType":document_type,
        "processType":process_type,
        "outBiddingZone_Domain":out_bidding_zone_domain,
        "periodStart":period_start,
        "periodEnd":period_end
    }


def fetch_actual_load(
        start: datetime,
        end: datetime,
        bidding_zone: str,
        api_key: str
) -> bytes:

    # sprawdzanie czy api key jest dostępny
    if not api_key:
        raise ValueError("No ENTSOE_API_KEY api key detected")

    # przygotuj parametry zapytania
    params = build_actual_load_params(
        start=start,
        end=end,
        bidding_zone=bidding_zone
    )

    # dodaj securityToken
    params['securityToken'] = api_key  # dodaję do słownika parametr z api key

    # wykonaj zapytanie HTTP GET
    url = "https://web-api.tp.entsoe.eu/api"
    response = httpx.get(
        url=url,
        params=params,
        timeout=20
    )

    # sprawdź status HTTP
    response.raise_for_status()

    # zwróć odpowiedź jako bytes
    return response.content
