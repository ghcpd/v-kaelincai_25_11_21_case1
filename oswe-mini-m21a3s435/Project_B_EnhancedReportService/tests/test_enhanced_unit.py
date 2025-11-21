from src.service import EnhancedReportService


def test_core_fetch():
    svc = EnhancedReportService({'cache_warm': True})
    out = svc.fetch_core_kpis({'time_granularity': 'day'})
    assert out['status'] == 'ok'
    assert 'metrics' in out


def test_missing_granularity():
    svc = EnhancedReportService()
    out = svc.fetch_core_kpis({})
    assert out['status'] == 'error'


def test_export_async():
    svc = EnhancedReportService()
    out = svc.export({'time_granularity': 'day', 'dimensions': {'region':'North'}})
    # likely small export -> sync
    assert out['status'] == 'ok'
