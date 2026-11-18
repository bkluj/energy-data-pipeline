from datetime import datetime, timezone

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

# start = datetime(2026, 11, 18, 10, 30)
# end = datetime(2026, 11, 19, 10, 30, tzinfo=timezone.utc)
#
# print(build_actual_load_params(
#         start = start,
#         end = end,
#         bidding_zone = '10YPL-AREA-----S'
# ))
