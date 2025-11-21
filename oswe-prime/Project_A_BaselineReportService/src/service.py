import time
import json
import threading
import random

# Baseline monolithic report service
# Everything is computed synchronously with heavy query cost

DEFAULT_LATENCY = 2.5  # seconds for baseline single heavy call

class BaselineReportService:
    def __init__(self):
        # Simulated backend data (raw rows)
        self._data = self._generate_sample_data()

    def _generate_sample_data(self):
        # Return a list of records with day, region, channel, campaign, metric
        data = []
        regions = ['NA', 'EU', 'APAC']
        channels = ['Email', 'Search', 'Social']
        for day in range(1, 31):
            for region in regions:
                for channel in channels:
                    for campaign in range(1, 6):
                        data.append({
                            'day': f'2025-11-{day:02d}',
                            'region': region,
                            'channel': channel,
                            'campaign': f'camp_{campaign}',
                            'impressions': random.randint(10, 1000),
                            'clicks': random.randint(0, 100),
                            'revenue': round(random.random()*1000, 2),
                        })
        return data

    def get_report(self, start_date=None, end_date=None, dimensions=None, granularity='day', query_id=None, simulate_peak=False):
        # Validate input minimal
        if dimensions is not None and not isinstance(dimensions, (list, tuple)):
            raise ValueError('dimensions must be a list of dimension names')

        # Simulate heavy query time
        time.sleep(DEFAULT_LATENCY + (1.0 if simulate_peak else 0.0))

        # Aggregate raw data ignoring pre-aggregation
        # Very simple aggregation
        metrics = {'impressions': 0, 'clicks': 0, 'revenue': 0.0}
        filtered = self._filter_by_date(start_date, end_date)
        for row in filtered:
            metrics['impressions'] += row['impressions']
            metrics['clicks'] += row['clicks']
            metrics['revenue'] += row['revenue']

        status = 'ok'
        result = {
            'status': status,
            'query_id': query_id,
            'metrics': metrics,
            'meta': {
                'fetched_rows': len(filtered),
                'used_pre_aggregation': False,
                'freshness': {
                    'last_full_sync': None,
                    'last_incremental_sync': None,
                    'in_progress_incremental': False,
                }
            }
        }
        return result

    def _filter_by_date(self, start_date, end_date):
        # naive: ignore boundaries for now
        return self._data

    def export_report_sync(self, start_date=None, end_date=None, dimensions=None, max_rows_sync=1000):
        # Export everything synchronously - heavy operations
        rows = self._filter_by_date(start_date, end_date)
        # Simulate heavy export
        time.sleep(1)
        return {'status': 'ok', 'rows_exported': len(rows), 'sync': True}

    # No async export, no caching, no pre-agg, no layered loading
