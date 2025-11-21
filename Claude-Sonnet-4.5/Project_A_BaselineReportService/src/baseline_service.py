"""
Baseline Operational Report Service
Simple monolithic implementation without optimizations
"""
import time
import random
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta


class BaselineReportService:
    """
    Simple reporting service with no optimizations:
    - Single heavy endpoint
    - No layered loading
    - No pre-aggregation
    - No incremental freshness
    - Synchronous-only export
    """
    
    def __init__(self):
        self.simulated_db_delay = 0.5  # Simulates heavy query delay
        
    def _simulate_heavy_query(self, complexity: float = 1.0):
        """Simulate database query with delay"""
        delay = self.simulated_db_delay * complexity
        time.sleep(min(delay, 0.1))  # Cap for testing speed
        return delay
    
    def _generate_kpi_data(self, date_range: str, dimensions: Optional[Dict] = None) -> Dict:
        """Generate mock KPI data"""
        return {
            "revenue": random.randint(100000, 500000),
            "orders": random.randint(1000, 5000),
            "conversion_rate": round(random.uniform(0.02, 0.08), 4),
            "avg_order_value": round(random.uniform(50, 200), 2),
            "customer_count": random.randint(800, 4000)
        }
    
    def get_report(self, 
                   date_range: str,
                   granularity: str = "daily",
                   dimensions: Optional[Dict] = None,
                   filters: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Main report endpoint - fetches all data in one heavy call
        
        Args:
            date_range: Date range for the report
            granularity: Time granularity (daily/weekly/monthly)
            dimensions: Dimension breakdown (region/channel/campaign)
            filters: Filter conditions
            
        Returns:
            Complete report with all data and metadata
        """
        start_time = time.time()
        
        # Validate inputs (basic)
        if not date_range:
            return {
                "status": "error",
                "error": "date_range is required"
            }
        
        if granularity not in ["daily", "weekly", "monthly"]:
            return {
                "status": "error",
                "error": f"Invalid granularity: {granularity}"
            }
        
        # Simulate heavy query - everything in one go
        complexity = 1.0
        if dimensions:
            complexity += len(dimensions) * 0.5
        if filters:
            complexity += len(filters) * 0.3
            
        query_delay = self._simulate_heavy_query(complexity)
        
        # Generate data
        core_kpis = self._generate_kpi_data(date_range, dimensions)
        
        # Add dimension breakdowns if requested
        dimension_data = {}
        if dimensions:
            for dim_name, dim_values in dimensions.items():
                dimension_data[dim_name] = {}
                if isinstance(dim_values, list):
                    for val in dim_values:
                        dimension_data[dim_name][val] = self._generate_kpi_data(date_range)
        
        latency = time.time() - start_time
        
        return {
            "status": "success",
            "metrics": core_kpis,
            "dimension_breakdowns": dimension_data,
            "metadata": {
                "date_range": date_range,
                "granularity": granularity,
                "query_latency_seconds": round(latency, 4),
                "simulated_db_delay": round(query_delay, 4),
                "timestamp": datetime.now().isoformat(),
                "cache_hit": False,
                "pre_aggregated": False,
                "data_complete": True
            }
        }
    
    def export_report(self, 
                     date_range: str,
                     granularity: str = "daily",
                     dimensions: Optional[Dict] = None,
                     format: str = "excel") -> Dict[str, Any]:
        """
        Synchronous export - blocks until complete
        
        Args:
            date_range: Date range for export
            granularity: Time granularity
            dimensions: Dimensions to include
            format: Export format (excel/csv)
            
        Returns:
            Export result with file path
        """
        start_time = time.time()
        
        # Get report data
        report = self.get_report(date_range, granularity, dimensions)
        
        if report["status"] != "success":
            return report
        
        # Simulate export processing (synchronous)
        export_delay = 0.2 + (len(str(report)) / 10000) * 0.1
        time.sleep(min(export_delay, 0.05))  # Cap for testing
        
        latency = time.time() - start_time
        
        return {
            "status": "success",
            "export_path": f"/exports/report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format}",
            "export_type": "synchronous",
            "format": format,
            "metadata": {
                "export_latency_seconds": round(latency, 4),
                "total_rows": random.randint(100, 1000),
                "file_size_kb": random.randint(50, 500)
            }
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Basic health check"""
        return {
            "status": "healthy",
            "service": "BaselineReportService",
            "version": "1.0.0",
            "timestamp": datetime.now().isoformat()
        }
