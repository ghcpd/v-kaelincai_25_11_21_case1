# Test Scenarios Documentation

This document provides detailed information about all test scenarios used in the evaluation.

## Overview

The test suite includes **15 comprehensive scenarios** designed to validate:
- Standard operational flows
- Performance optimizations
- Edge case handling
- Error handling robustness
- Enhancement feature implementation

## Test Scenario Categories

### 1. Standard Flow (3 scenarios)

These scenarios test normal operational usage patterns.

#### Scenario 01: Normal Flow - Daily KPI Core Request
- **Purpose**: Validate fast core KPI retrieval
- **Method**: `get_core_kpis`
- **Expected**: Quick response with pre-aggregated data
- **Key Validations**:
  - Latency < 0.5s
  - Pre-aggregation enabled
  - Freshness metadata present

#### Scenario 02: Normal Flow - Dimension Breakdown Request
- **Purpose**: Test dimension fetching with layered loading
- **Method**: `get_dimension_breakdown`
- **Expected**: Fast dimension query using pre-aggregated tables
- **Key Validations**:
  - Multiple dimensions (region, channel)
  - Cost score calculation
  - Load state tracking

#### Scenario 03: Cache Hit - Repeated Query
- **Purpose**: Validate caching effectiveness
- **Method**: `get_core_kpis` (repeated)
- **Backend State**: `cache_warm: true`
- **Expected**: Ultra-fast cache hit
- **Key Validations**:
  - Cache hit = true
  - Cache age tracking
  - Latency < 0.1s

### 2. Peak Load Flow (1 scenario)

Tests system behavior under high load.

#### Scenario 04: Peak Load - High-Cost Query Rejection
- **Purpose**: Validate circuit breaker during overload
- **Method**: `get_dimension_breakdown`
- **Backend State**: `peak_load: true`
- **Request**: Very complex (5 dimensions × 5 values + filters)
- **Expected**: Circuit breaker triggers, query rejected
- **Key Validations**:
  - Error code: CIRCUIT_BREAKER_TRIGGERED
  - Cost score > threshold
  - Helpful suggestion provided
  - Load state = HIGH/CRITICAL

### 3. Incomplete Data Flow (1 scenario)

Tests data freshness handling.

#### Scenario 05: Early Morning - Incomplete Data Scenario
- **Purpose**: Validate freshness tracking during incremental sync
- **Method**: `get_core_kpis`
- **Backend State**: `incomplete_sync: true`
- **Expected**: Partial data with clear metadata
- **Key Validations**:
  - `data_complete` field present
  - Last sync timestamp
  - Freshness lag in seconds
  - Incomplete data indicator

### 4. Complex Slicing (1 scenario)

Tests multi-dimensional filtering.

#### Scenario 06: Complex Slicing - Multi-Dimensional Filter
- **Purpose**: Validate complex dimension combinations
- **Method**: `get_dimension_breakdown`
- **Request**: 2 dimensions + 2 filters
- **Expected**: Correct handling with performance optimization
- **Key Validations**:
  - Weekly granularity
  - Pre-aggregation used
  - Cost score calculated
  - Proper dimension breakdown

### 5. Error Handling (5 scenarios)

These scenarios test robustness against malformed inputs.

#### Scenario 07: Malformed Input - Missing Date Range
- **Purpose**: Validate required parameter checking
- **Method**: `get_core_kpis`
- **Request**: Empty date_range
- **Expected**: Error with code MISSING_PARAMETER
- **Key Validations**:
  - Status = error
  - Clear error message
  - Appropriate error code

#### Scenario 08: Malformed Input - Invalid Granularity
- **Purpose**: Validate granularity enum checking
- **Method**: `get_core_kpis`
- **Request**: granularity = "hourly" (unsupported)
- **Expected**: Error with code INVALID_GRANULARITY
- **Key Validations**:
  - Status = error
  - Lists valid granularities

#### Scenario 09: Malformed Input - Non-String Date Range
- **Purpose**: Validate type checking
- **Method**: `get_core_kpis`
- **Request**: date_range = 20251101 (integer)
- **Expected**: Error with code INVALID_TYPE
- **Key Validations**:
  - Type validation works
  - Clear error message

#### Scenario 10: Malformed Input - Invalid Dimension Structure
- **Purpose**: Validate dimension value type
- **Method**: `get_dimension_breakdown`
- **Request**: dimensions = {"region": "north"} (string, not list)
- **Expected**: Error with code INVALID_DIMENSION_STRUCTURE
- **Key Validations**:
  - Detects wrong value type
  - Explains expected structure

#### Scenario 11: Malformed Input - Non-Dict Dimensions
- **Purpose**: Validate dimensions parameter type
- **Method**: `get_dimension_breakdown`
- **Request**: dimensions = ["region", "channel"] (list, not dict)
- **Expected**: Error with code INVALID_TYPE
- **Key Validations**:
  - Type validation for dict
  - Clear error message

### 6. Export Flow (3 scenarios)

Tests export functionality with smart sync/async selection.

#### Scenario 12: Export - Small Synchronous Export
- **Purpose**: Validate synchronous export for small datasets
- **Method**: `export_report`
- **Request**: Simple daily report, async_mode=false
- **Expected**: Immediate synchronous export
- **Key Validations**:
  - Export type = synchronous
  - File path returned
  - Row count and file size metadata

#### Scenario 13: Export - Large Asynchronous Export
- **Purpose**: Validate async export for large datasets
- **Method**: `export_report`
- **Request**: Multiple dimensions, async_mode=true
- **Expected**: Task queued, task ID returned
- **Key Validations**:
  - Export type = asynchronous
  - Task ID provided
  - Poll URL available
  - Estimated rows metadata

#### Scenario 14: Export - Custom Column Selection
- **Purpose**: Validate column customization
- **Method**: `export_report`
- **Request**: columns = ["revenue", "orders", "conversion_rate"]
- **Expected**: Export with only specified columns
- **Key Validations**:
  - Column list respected
  - Synchronous for small data
  - Proper metadata

### 7. Layered Loading (1 scenario)

Tests the core enhancement feature.

#### Scenario 15: Layered Loading - Full Report with Layering
- **Purpose**: Validate layered loading strategy
- **Method**: `get_report_full`
- **Request**: layered=true with dimensions
- **Expected**: Two-stage load (core + dimensions)
- **Key Validations**:
  - Loading strategy = layered
  - Both core and dimension metadata
  - Combined latency < 1.0s
  - Proper data structure

## Backend State Simulation

Tests can configure backend state to simulate different conditions:

### Available State Options

```json
{
  "cache_warm": true/false,      // Pre-populate cache
  "freshness_lag": <seconds>,     // Seconds since last sync
  "peak_load": true/false,        // Simulate high concurrent load
  "incomplete_sync": true/false   // Morning batch incomplete
}
```

### State Effects

- **cache_warm**: Calls service before test to populate cache
- **peak_load**: Sets active_queries to trigger circuit breaker
- **incomplete_sync**: Sets freshness tracking to show partial data

## Expected Result Structure

### Success Response

```json
{
  "status": "success",
  "metrics": {
    "revenue": 250000,
    "orders": 2500,
    "conversion_rate": 0.045,
    "avg_order_value": 100.0,
    "customer_count": 2000
  },
  "dimension_breakdowns": {
    "region": {
      "north": { /* metrics */ },
      "south": { /* metrics */ }
    }
  },
  "metadata": {
    "date_range": "2025-11-01",
    "granularity": "daily",
    "query_latency_seconds": 0.08,
    "timestamp": "2025-11-21T10:00:00",
    "cache_hit": false,
    "pre_aggregated": true,
    "data_complete": true,
    "last_sync": "2025-11-21T09:45:00",
    "freshness_lag_seconds": 900,
    "layer": "core_kpis_only",
    "cost_score": 3.5,
    "load_state": "normal"
  }
}
```

### Error Response

```json
{
  "status": "error",
  "error": "date_range is required",
  "error_code": "MISSING_PARAMETER",
  "suggestion": "Provide date_range parameter",
  "metadata": {
    "cost_score": 8.5,
    "load_state": "high"
  }
}
```

## Validation Rules

### Status Validation
- Check `status` field matches expected ("success" or "error")

### Error Validation
- When `has_error: true`, verify `error_code` matches
- Check error message is present and helpful

### Metadata Validation
- All required fields present in `metadata`
- Field types are correct (numbers, strings, booleans)

### Performance Validation
- `query_latency_seconds` < `max_latency` threshold
- Cache hits have significantly lower latency

### Enhancement Validation
- `cache_hit` tracked correctly
- `pre_aggregated` indicates optimization
- `layer` shows loading strategy
- Freshness fields present when needed

## Performance Expectations

| Scenario Type | Baseline Expected | Enhanced Expected | Improvement |
|--------------|------------------|-------------------|-------------|
| Core KPI (cold) | ~0.5s | ~0.05s | 90% |
| Core KPI (cached) | N/A | ~0.01s | 98% |
| Dimensions | ~2.0s | ~0.05s | 97% |
| Complex slice | ~3.0s | ~0.1s | 97% |
| Export small | ~0.5s | ~0.02s | 96% |
| Export large | ~3.0s | ~0.05s (task queue) | 98% |

## Edge Cases Covered

### Input Validation
- ✓ Missing required parameters
- ✓ Invalid enum values
- ✓ Type mismatches (int vs string, list vs dict)
- ✓ Invalid nested structures

### System State
- ✓ High load conditions
- ✓ Cache cold/warm states
- ✓ Incomplete data scenarios
- ✓ Peak hour simulations

### Business Logic
- ✓ Circuit breaker triggering
- ✓ Cost-based throttling
- ✓ Freshness tracking
- ✓ Layered vs full loading

### Export Logic
- ✓ Sync vs async selection
- ✓ Column customization
- ✓ Format options
- ✓ Size-based routing

## Adding New Scenarios

To add a new test scenario:

1. Add entry to `test_scenarios.json`:

```json
{
  "id": "scenario_XX",
  "test_name": "Descriptive Name",
  "category": "category_name",
  "description": "What this validates",
  "backend_state": {
    "cache_warm": false
  },
  "request": {
    "method": "method_name",
    "date_range": "2025-11-01",
    "granularity": "daily"
  },
  "expected": {
    "status": "success",
    "metadata_fields": ["field1", "field2"],
    "max_latency": 0.5
  }
}
```

2. Run tests to validate new scenario
3. Update this documentation with scenario details

## Troubleshooting Test Failures

### High Latency Failures
- Check simulated delays in service code
- Verify test machine performance
- Consider adjusting `max_latency` thresholds

### Cache Hit Failures
- Ensure `cache_warm` state is set correctly
- Check cache TTL hasn't expired
- Verify cache key generation

### Error Code Mismatches
- Verify service returns correct error codes
- Check error code constants match expectations
- Ensure validation logic is correct

### Missing Metadata
- Verify all expected fields are populated
- Check metadata structure in service code
- Ensure enhancement features are implemented

## Success Criteria

A test scenario passes when:
1. ✓ Status matches expected
2. ✓ Error code matches (if error expected)
3. ✓ All required metadata fields present
4. ✓ Latency within threshold
5. ✓ Enhancement features working (cache, pre-agg, etc.)
6. ✓ Edge case flags validated correctly

## Test Execution Flow

1. Load test scenarios from JSON
2. For each scenario:
   - Setup backend state
   - Execute service method
   - Validate response
   - Record results
3. Generate summary statistics
4. Save results to JSON
5. Generate comparison report

---

*For more information, see the main README.md*
