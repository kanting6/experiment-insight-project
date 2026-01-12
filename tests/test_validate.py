import pandas as pd

from expinsight.validate import validate_dataset


def test_assignment_integrity_catches_crossover():
    df = pd.DataFrame(
        [
            dict(session_id="s1", user_id="u1", variant="control", device="mobile", channel="seo", country="US",
                 pageviews=2, time_on_site_sec=30, bounced=False, converted=False, revenue=0.0, pre_revenue_30d=10.0),
            dict(session_id="s2", user_id="u1", variant="treatment", device="mobile", channel="seo", country="US",
                 pageviews=2, time_on_site_sec=30, bounced=False, converted=False, revenue=0.0, pre_revenue_30d=10.0),
        ]
    )
    res = validate_dataset(df, assignment_unit="user_id", expected_alloc={"control": 0.5, "treatment": 0.5}, srm_alpha=0.001)
    assert res.ok is False
    assert res.integrity_ok is False
