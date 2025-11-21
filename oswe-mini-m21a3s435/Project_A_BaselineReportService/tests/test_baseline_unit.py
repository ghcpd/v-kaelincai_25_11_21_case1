from src.service import BaselineReportService


def test_baseline_simple():
    svc = BaselineReportService()
    out = svc.request_full_report({'time_granularity':'day'})
    assert out['status'] == 'ok'


def test_baseline_error():
    svc = BaselineReportService()
    out = svc.request_full_report({'wrong':'x'})
    assert out['status'] == 'error'
