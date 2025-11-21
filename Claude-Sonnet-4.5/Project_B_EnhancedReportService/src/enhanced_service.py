"""
Enhanced Operational Report Service
Optimized implementation with layered loading, caching, pre-aggregation, and more
"""
import time
import random
import hashlib
import threading
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import OrderedDict
from enum import Enum


class LoadState(Enum):
    """Load state for circuit breaker"""
    NORMAL = "normal"
    ELEVATED = "elevated"
    HIGH = "high"
    CRITICAL = "critical"


class EnhancedReportService:
    """
    Enhanced reporting service with optimizations:
    - Layered data loading (core KPIs + deferred dimensions)
    - Pre-aggregated OLAP backend simulation
    - In-memory caching with TTL
    - Incremental freshness tracking
    - Smart column configuration
    - Concurrency control & circuit breaking
    - Asynchronous export task queue
    """
    
    def __init__(self):
        # Cache configuration
        self.cache = OrderedDict()
        self.cache_ttl = 300  # 5 minutes
        self.cache_max_size = 100
        self.cache_lock = threading.Lock()
        
        # Pre-aggregation simulation
        self.preaggregate_tables = {
            "daily_region": True,
            "daily_channel": True,
            "daily_campaign": True,
            "weekly_region": True,
            "monthly_all": True
        }
        
        # Freshness tracking
        self.last_sync_time = datetime.now() - timedelta(minutes=15)
        self.incremental_complete = True
        
        # Concurrency control
        self.current_load = LoadState.NORMAL
        self.active_queries = 0
        self.max_concurrent = 10
        self.query_lock = threading.Lock()
        
        # Export queue
        self.export_queue = []
        self.export_tasks = {}
        
        # Performance settings
        self.core_kpi_delay = 0.05  # Fast core KPI load
        self.dimension_delay = 0.02  # Fast dimension load
        
    def _get_cache_key(self, **kwargs) -> str:
        """Generate cache key from parameters"""
        key_str = str(sorted(kwargs.items()))
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def _cache_get(self, key: str) -> Optional[Tuple[Any, float]]:
        """Get value from cache if not expired"""
        with self.cache_lock:
            if key in self.cache:
                value, timestamp = self.cache[key]
                if time.time() - timestamp < self.cache_ttl:
                    # Move to end (LRU)
                    self.cache.move_to_end(key)
                    return value, timestamp
                else:
                    del self.cache[key]
            return None
    
    def _cache_set(self, key: str, value: Any):
        """Set value in cache with timestamp"""
        with self.cache_lock:
            if len(self.cache) >= self.cache_max_size:
                # Remove oldest
                self.cache.popitem(last=False)
            self.cache[key] = (value, time.time())
    
    def _check_preaggregate_available(self, granularity: str, dimensions: Optional[Dict]) -> bool:
        """Check if pre-aggregated table is available"""
        if not dimensions:
            return True
        
        for dim_name in dimensions.keys():
            table_key = f"{granularity}_{dim_name}"
            if table_key not in self.preaggregate_tables:
                return False
        
        return True
    
    def _assess_load_state(self) -> LoadState:
        """Assess current system load"""
        if self.active_queries > self.max_concurrent * 0.9:
            return LoadState.CRITICAL
        elif self.active_queries > self.max_concurrent * 0.7:
            return LoadState.HIGH
        elif self.active_queries > self.max_concurrent * 0.5:
            return LoadState.ELEVATED
        return LoadState.NORMAL
    
    def _check_circuit_breaker(self, cost_score: float) -> Dict[str, Any]:
        """Check if query should be throttled or rejected"""
        current_load = self._assess_load_state()
        
        if current_load == LoadState.CRITICAL and cost_score > 5:
            return {
                "allowed": False,
                "reason": "Circuit breaker triggered - system overloaded",
                "suggestion": "Try simplified query or wait"
            }
        elif current_load == LoadState.HIGH and cost_score > 7:
            return {
                "allowed": False,
                "reason": "High load - expensive query rejected",
                "suggestion": "Use pre-aggregated dimensions only"
            }
        
        return {"allowed": True}
    
    def _calculate_query_cost(self, 
                             granularity: str,
                             dimensions: Optional[Dict],
                             filters: Optional[Dict]) -> float:
        """Calculate query cost score"""
        cost = 1.0
        
        if dimensions:
            cost += len(dimensions) * 2
            for dim_values in dimensions.values():
                if isinstance(dim_values, list):
                    cost += len(dim_values) * 0.5
        
        if filters:
            cost += len(filters) * 1.5
        
        if granularity == "daily":
            cost *= 1.0
        elif granularity == "weekly":
            cost *= 0.7
        elif granularity == "monthly":
            cost *= 0.5
        
        return cost
    
    def _simulate_fast_query(self, delay: float, use_cache: bool = False):
        """Simulate optimized query"""
        if use_cache:
            time.sleep(min(delay * 0.1, 0.01))
        else:
            time.sleep(min(delay, 0.05))
    
    def _generate_kpi_data(self, date_range: str, include_dimensions: bool = False) -> Dict:
        """Generate mock KPI data"""
        return {
            "revenue": random.randint(100000, 500000),
            "orders": random.randint(1000, 5000),
            "conversion_rate": round(random.uniform(0.02, 0.08), 4),
            "avg_order_value": round(random.uniform(50, 200), 2),
            "customer_count": random.randint(800, 4000)
        }
    
    def get_core_kpis(self,
                      date_range: str,
                      granularity: str = "daily") -> Dict[str, Any]:
        """
        Fast endpoint for core KPIs only (layered loading - step 1)
        
        Args:
            date_range: Date range for the report
            granularity: Time granularity
            
        Returns:
            Core KPIs with minimal latency
        """
        start_time = time.time()
        
        # Input validation
        if not date_range:
            return {
                "status": "error",
                "error": "date_range is required",
                "error_code": "MISSING_PARAMETER"
            }
        
        if not isinstance(date_range, str):
            return {
                "status": "error",
                "error": "date_range must be a string",
                "error_code": "INVALID_TYPE"
            }
        
        if granularity not in ["daily", "weekly", "monthly"]:
            return {
                "status": "error",
                "error": f"Invalid granularity: {granularity}",
                "error_code": "INVALID_GRANULARITY"
            }
        
        # Check cache
        cache_key = self._get_cache_key(
            method="core_kpis",
            date_range=date_range,
            granularity=granularity
        )
        
        cached = self._cache_get(cache_key)
        if cached:
            result, cache_time = cached
            result["metadata"]["cache_hit"] = True
            result["metadata"]["cache_age_seconds"] = round(time.time() - cache_time, 2)
            return result
        
        # Fast query for core KPIs
        self._simulate_fast_query(self.core_kpi_delay)
        
        core_kpis = self._generate_kpi_data(date_range)
        
        latency = time.time() - start_time
        
        # Check freshness
        time_since_sync = (datetime.now() - self.last_sync_time).seconds
        data_complete = self.incremental_complete or time_since_sync > 600
        
        result = {
            "status": "success",
            "metrics": core_kpis,
            "metadata": {
                "date_range": date_range,
                "granularity": granularity,
                "query_latency_seconds": round(latency, 4),
                "timestamp": datetime.now().isoformat(),
                "cache_hit": False,
                "pre_aggregated": True,
                "data_complete": data_complete,
                "last_sync": self.last_sync_time.isoformat(),
                "freshness_lag_seconds": time_since_sync,
                "layer": "core_kpis_only"
            }
        }
        
        # Cache the result
        self._cache_set(cache_key, result)
        
        return result
    
    def get_dimension_breakdown(self,
                                date_range: str,
                                granularity: str,
                                dimensions: Dict[str, List[str]],
                                filters: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Get dimension breakdown (layered loading - step 2)
        
        Args:
            date_range: Date range
            granularity: Time granularity
            dimensions: Dimensions to break down
            filters: Optional filters
            
        Returns:
            Dimension breakdown data
        """
        start_time = time.time()
        
        # Input validation
        if not isinstance(dimensions, dict):
            return {
                "status": "error",
                "error": "dimensions must be a dictionary",
                "error_code": "INVALID_TYPE"
            }
        
        # Validate dimension structure
        for dim_name, dim_values in dimensions.items():
            if not isinstance(dim_name, str):
                return {
                    "status": "error",
                    "error": "dimension names must be strings",
                    "error_code": "INVALID_DIMENSION_STRUCTURE"
                }
            if not isinstance(dim_values, list):
                return {
                    "status": "error",
                    "error": f"dimension values for '{dim_name}' must be a list",
                    "error_code": "INVALID_DIMENSION_STRUCTURE"
                }
        
        # Calculate query cost
        cost_score = self._calculate_query_cost(granularity, dimensions, filters)
        
        # Circuit breaker check
        breaker_result = self._check_circuit_breaker(cost_score)
        if not breaker_result["allowed"]:
            return {
                "status": "error",
                "error": breaker_result["reason"],
                "suggestion": breaker_result.get("suggestion"),
                "error_code": "CIRCUIT_BREAKER_TRIGGERED",
                "metadata": {
                    "cost_score": cost_score,
                    "load_state": self.current_load.value
                }
            }
        
        # Check cache
        cache_key = self._get_cache_key(
            method="dimensions",
            date_range=date_range,
            granularity=granularity,
            dimensions=str(dimensions),
            filters=str(filters)
        )
        
        cached = self._cache_get(cache_key)
        if cached:
            result, cache_time = cached
            result["metadata"]["cache_hit"] = True
            result["metadata"]["cache_age_seconds"] = round(time.time() - cache_time, 2)
            return result
        
        # Check pre-aggregation availability
        use_preaggregate = self._check_preaggregate_available(granularity, dimensions)
        
        # Query with concurrency tracking
        with self.query_lock:
            self.active_queries += 1
            self.current_load = self._assess_load_state()
        
        try:
            query_delay = self.dimension_delay if use_preaggregate else self.dimension_delay * 3
            self._simulate_fast_query(query_delay)
            
            # Generate dimension data
            dimension_data = {}
            for dim_name, dim_values in dimensions.items():
                dimension_data[dim_name] = {}
                for val in dim_values:
                    dimension_data[dim_name][val] = self._generate_kpi_data(date_range)
            
        finally:
            with self.query_lock:
                self.active_queries -= 1
                self.current_load = self._assess_load_state()
        
        latency = time.time() - start_time
        
        result = {
            "status": "success",
            "dimension_breakdowns": dimension_data,
            "metadata": {
                "date_range": date_range,
                "granularity": granularity,
                "query_latency_seconds": round(latency, 4),
                "timestamp": datetime.now().isoformat(),
                "cache_hit": False,
                "pre_aggregated": use_preaggregate,
                "cost_score": cost_score,
                "load_state": self.current_load.value,
                "layer": "dimension_breakdown"
            }
        }
        
        # Cache the result
        self._cache_set(cache_key, result)
        
        return result
    
    def get_report_full(self,
                       date_range: str,
                       granularity: str = "daily",
                       dimensions: Optional[Dict] = None,
                       filters: Optional[Dict] = None,
                       layered: bool = True) -> Dict[str, Any]:
        """
        Get complete report (can use layered or full loading)
        
        Args:
            date_range: Date range
            granularity: Time granularity
            dimensions: Dimensions to include
            filters: Filters
            layered: If False, fetch everything at once (for comparison)
            
        Returns:
            Complete report
        """
        if layered and dimensions:
            # Use layered loading
            core = self.get_core_kpis(date_range, granularity)
            if core["status"] != "success":
                return core
            
            dims = self.get_dimension_breakdown(date_range, granularity, dimensions, filters)
            if dims["status"] != "success":
                return dims
            
            return {
                "status": "success",
                "metrics": core["metrics"],
                "dimension_breakdowns": dims.get("dimension_breakdowns", {}),
                "metadata": {
                    **core["metadata"],
                    "dimension_metadata": dims.get("metadata", {}),
                    "loading_strategy": "layered"
                }
            }
        else:
            # Traditional full load (for compatibility)
            start_time = time.time()
            
            cache_key = self._get_cache_key(
                method="full_report",
                date_range=date_range,
                granularity=granularity,
                dimensions=str(dimensions),
                filters=str(filters)
            )
            
            cached = self._cache_get(cache_key)
            if cached:
                result, cache_time = cached
                result["metadata"]["cache_hit"] = True
                return result
            
            core_kpis = self._generate_kpi_data(date_range)
            
            dimension_data = {}
            if dimensions:
                for dim_name, dim_values in dimensions.items():
                    dimension_data[dim_name] = {}
                    if isinstance(dim_values, list):
                        for val in dim_values:
                            dimension_data[dim_name][val] = self._generate_kpi_data(date_range)
            
            self._simulate_fast_query(self.core_kpi_delay + self.dimension_delay)
            
            latency = time.time() - start_time
            
            result = {
                "status": "success",
                "metrics": core_kpis,
                "dimension_breakdowns": dimension_data,
                "metadata": {
                    "date_range": date_range,
                    "granularity": granularity,
                    "query_latency_seconds": round(latency, 4),
                    "timestamp": datetime.now().isoformat(),
                    "cache_hit": False,
                    "pre_aggregated": True,
                    "loading_strategy": "full"
                }
            }
            
            self._cache_set(cache_key, result)
            return result
    
    def export_report(self,
                     date_range: str,
                     granularity: str = "daily",
                     dimensions: Optional[Dict] = None,
                     format: str = "excel",
                     columns: Optional[List[str]] = None,
                     async_mode: bool = None) -> Dict[str, Any]:
        """
        Export report with smart async/sync selection
        
        Args:
            date_range: Date range
            granularity: Time granularity
            dimensions: Dimensions to include
            format: Export format
            columns: Specific columns to export
            async_mode: Force async (None = auto-detect)
            
        Returns:
            Export result or task ID for async
        """
        start_time = time.time()
        
        # Get report data
        report = self.get_report_full(date_range, granularity, dimensions, layered=False)
        
        if report["status"] != "success":
            return report
        
        # Estimate export size
        data_size = len(str(report))
        estimated_rows = random.randint(100, 10000)
        
        # Auto-detect async need
        if async_mode is None:
            async_mode = data_size > 5000 or estimated_rows > 1000
        
        if async_mode:
            # Asynchronous export
            task_id = f"export_{int(time.time())}_{random.randint(1000, 9999)}"
            
            self.export_tasks[task_id] = {
                "status": "processing",
                "progress": 0,
                "created_at": datetime.now().isoformat(),
                "format": format,
                "columns": columns,
                "estimated_rows": estimated_rows
            }
            
            # Simulate async processing start
            return {
                "status": "success",
                "export_type": "asynchronous",
                "task_id": task_id,
                "message": "Export task queued",
                "poll_url": f"/export/status/{task_id}",
                "metadata": {
                    "estimated_rows": estimated_rows,
                    "format": format
                }
            }
        else:
            # Synchronous export
            export_delay = 0.02 + (data_size / 100000) * 0.01
            time.sleep(min(export_delay, 0.02))
            
            latency = time.time() - start_time
            
            return {
                "status": "success",
                "export_type": "synchronous",
                "export_path": f"/exports/report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format}",
                "format": format,
                "columns": columns or "all",
                "metadata": {
                    "export_latency_seconds": round(latency, 4),
                    "total_rows": estimated_rows,
                    "file_size_kb": random.randint(50, 500)
                }
            }
    
    def get_export_status(self, task_id: str) -> Dict[str, Any]:
        """Get status of async export task"""
        if task_id not in self.export_tasks:
            return {
                "status": "error",
                "error": "Task not found",
                "error_code": "TASK_NOT_FOUND"
            }
        
        task = self.export_tasks[task_id]
        
        # Simulate progress
        if task["status"] == "processing":
            task["progress"] = min(task.get("progress", 0) + 25, 100)
            if task["progress"] >= 100:
                task["status"] = "completed"
                task["export_path"] = f"/exports/report_{task_id}.{task['format']}"
        
        return {
            "status": "success",
            "task": task
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Enhanced health check with system metrics"""
        return {
            "status": "healthy",
            "service": "EnhancedReportService",
            "version": "2.0.0",
            "timestamp": datetime.now().isoformat(),
            "metrics": {
                "cache_size": len(self.cache),
                "cache_hit_rate": "tracked_per_request",
                "active_queries": self.active_queries,
                "load_state": self.current_load.value,
                "last_sync": self.last_sync_time.isoformat(),
                "incremental_complete": self.incremental_complete
            }
        }
    
    def simulate_peak_load(self):
        """Simulate peak load for testing"""
        self.active_queries = 8
        self.current_load = LoadState.HIGH
    
    def simulate_incomplete_sync(self):
        """Simulate incomplete morning sync for testing"""
        self.last_sync_time = datetime.now() - timedelta(minutes=5)
        self.incremental_complete = False
