"""T-A3: Amazon Search Term report headers → canonical schema."""

import io

import pandas as pd

from ppc_optimizer.data.report_adapter import parse_number, to_amazon_headers, to_canonical

CSV = """Date,Portfolio name,Currency,Campaign Name,Ad Group Name,Targeting,Match Type,Customer Search Term,Impressions,Clicks,Click-Thru Rate (CTR),Cost Per Click (CPC),Spend,7 Day Total Sales,Total Advertising Cost of Sales (ACOS),Total Return on Advertising Spend (ROAS),7 Day Total Orders (#),7 Day Total Units (#),7 Day Conversion Rate
"Jan 05, 2026",P1,USD,Camp A,AG 1,wireless earbuds,EXACT,Wireless  Earbuds,"1,200",12,1.00%,$0.85,$10.20,"$1,049.50",0.97%,102.9,3,4,25.00%
"Jan 05, 2026",P1,USD,Camp A,AG auto,*,-,earbud case,300,2,0.67%,$0.70,$1.40,$0.00,,0,0,0,0.00%
"""


def test_parse_number_handles_currency_and_percent():
    s = parse_number(pd.Series(["$1,234.50", "12.5%", "", "-", "7"]))
    assert (
        s.iloc[0] == 1234.5
        and s.iloc[1] == 12.5
        and s.isna().iloc[2]
        and s.isna().iloc[3]
        and s.iloc[4] == 7
    )


def test_to_canonical_maps_headers_and_drops_ratios():
    df = to_canonical(pd.read_csv(io.StringIO(CSV)))
    assert {"ctr", "cpc", "acos"}.isdisjoint(df.columns)
    r = df.iloc[0]
    assert (
        r["impressions"] == 1200
        and r["clicks"] == 12
        and r["spend"] == 10.2
        and r["sales"] == 1049.5
    )
    assert r["search_term"] == "wireless earbuds" and r["match_type"] == "exact"
    assert df.iloc[1]["match_type"] == "auto"


def test_round_trip_through_amazon_headers():
    df = to_canonical(pd.read_csv(io.StringIO(CSV)))
    df["campaign_name"], df["ad_group_name"] = "Camp A", ["AG 1", "AG auto"]
    back = to_canonical(to_amazon_headers(df))
    pd.testing.assert_series_equal(back["clicks"], df["clicks"], check_names=False)
    pd.testing.assert_series_equal(back["sales"], df["sales"], check_names=False)
