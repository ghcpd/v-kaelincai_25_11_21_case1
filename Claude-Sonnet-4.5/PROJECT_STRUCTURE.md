# Project Structure Overview

```
sonnet/
│
├── README.md                                    # Main project documentation
├── QUICKSTART.md                                # Quick start guide (5 min setup)
├── TEST_SCENARIOS_DOCUMENTATION.md              # Detailed test scenario docs
├── .gitignore                                   # Git ignore rules
│
├── test_scenarios.json                          # 15+ test scenarios (shared)
├── generate_comparison_report.py                # Report generator script
├── run_all.sh                                   # Master execution script (Linux/Mac)
├── run_all.bat                                  # Master execution script (Windows)
│
├── results/                                     # Aggregated results (generated)
│   ├── README.md                                # Results documentation
│   ├── results_pre.json                         # Baseline results
│   ├── results_post.json                        # Enhanced results
│   ├── log_pre.txt                              # Baseline logs
│   ├── log_post.txt                             # Enhanced logs
│   └── compare_report.md                        # Comparison report
│
├── Project_A_BaselineReportService/             # Baseline implementation
│   ├── README.md                                # Project A documentation
│   ├── requirements.txt                         # Python dependencies
│   ├── setup.sh / setup.bat                     # Environment setup scripts
│   ├── run_tests.sh / run_tests.bat             # Test execution scripts
│   │
│   ├── src/                                     # Source code
│   │   ├── __init__.py                          # Package init
│   │   └── baseline_service.py                  # Baseline service implementation
│   │                                            #   - Single heavy endpoint
│   │                                            #   - No layered loading
│   │                                            #   - No pre-aggregation
│   │                                            #   - No caching
│   │                                            #   - Synchronous only
│   │
│   ├── tests/                                   # Test suite
│   │   └── test_baseline.py                     # Baseline test runner
│   │                                            #   - Loads scenarios
│   │                                            #   - Executes tests
│   │                                            #   - Validates results
│   │                                            #   - Generates summary
│   │
│   ├── results/                                 # Test results (generated)
│   │   └── results_pre.json                     # Baseline test results
│   │
│   ├── logs/                                    # Test logs (generated)
│   │   └── log_pre.txt                          # Baseline execution logs
│   │
│   └── venv/                                    # Virtual environment (generated)
│
└── Project_B_EnhancedReportService/             # Enhanced implementation
    ├── README.md                                # Project B documentation
    ├── requirements.txt                         # Python dependencies
    ├── setup.sh / setup.bat                     # Environment setup scripts
    ├── run_tests.sh / run_tests.bat             # Test execution scripts
    │
    ├── src/                                     # Source code
    │   ├── __init__.py                          # Package init
    │   └── enhanced_service.py                  # Enhanced service implementation
    │                                            #   - Layered data loading
    │                                            #   - Pre-aggregated OLAP
    │                                            #   - In-memory caching (LRU)
    │                                            #   - Incremental freshness
    │                                            #   - Smart column config
    │                                            #   - Concurrency control
    │                                            #   - Circuit breaker
    │                                            #   - Async export queue
    │                                            #   - Enhanced error handling
    │
    ├── tests/                                   # Test suite
    │   └── test_enhanced.py                     # Enhanced test runner
    │                                            #   - Loads scenarios
    │                                            #   - Sets backend state
    │                                            #   - Executes tests
    │                                            #   - Validates enhancements
    │                                            #   - Generates summary
    │
    ├── results/                                 # Test results (generated)
    │   └── results_post.json                    # Enhanced test results
    │
    ├── logs/                                    # Test logs (generated)
    │   └── log_post.txt                         # Enhanced execution logs
    │
    └── venv/                                    # Virtual environment (generated)
```

## File Descriptions

### Root Level

| File | Purpose | Size |
|------|---------|------|
| `README.md` | Comprehensive project documentation | ~10 KB |
| `QUICKSTART.md` | 5-minute setup guide | ~5 KB |
| `TEST_SCENARIOS_DOCUMENTATION.md` | Test scenario details | ~15 KB |
| `test_scenarios.json` | 15 test scenario definitions | ~8 KB |
| `generate_comparison_report.py` | Report generation script | ~15 KB |
| `run_all.sh` | Linux/Mac master script | ~2 KB |
| `run_all.bat` | Windows master script | ~2 KB |
| `.gitignore` | Git ignore rules | ~1 KB |

### Project A Files

| File | Purpose | Lines of Code |
|------|---------|---------------|
| `src/baseline_service.py` | Baseline service implementation | ~150 |
| `tests/test_baseline.py` | Test runner for baseline | ~200 |
| `requirements.txt` | Python dependencies | ~5 |
| `README.md` | Project documentation | ~100 |

### Project B Files

| File | Purpose | Lines of Code |
|------|---------|---------------|
| `src/enhanced_service.py` | Enhanced service with optimizations | ~650 |
| `tests/test_enhanced.py` | Test runner for enhanced | ~350 |
| `requirements.txt` | Python dependencies | ~5 |
| `README.md` | Project documentation | ~200 |

## Key Implementation Details

### Baseline Service (Project A)

**Class**: `BaselineReportService`

**Methods**:
- `get_report()` - Single monolithic endpoint
- `export_report()` - Synchronous export only
- `health_check()` - Basic health check

**Characteristics**:
- All data fetched in one heavy call
- No caching mechanism
- No layered loading
- Simulated delay: 0.5s base + complexity

### Enhanced Service (Project B)

**Class**: `EnhancedReportService`

**Methods**:
- `get_core_kpis()` - Fast core KPI retrieval (layer 1)
- `get_dimension_breakdown()` - Dimension details (layer 2)
- `get_report_full()` - Complete report (layered or full)
- `export_report()` - Smart sync/async export
- `get_export_status()` - Async task status
- `health_check()` - Enhanced health check with metrics

**Characteristics**:
- LRU cache with 5-minute TTL
- Pre-aggregation table simulation
- Circuit breaker with load states
- Cost-based query scoring
- Freshness tracking
- Simulated delay: 0.05s core + 0.02s dimensions

## Test Flow

1. **Master Script** (`run_all.sh/.bat`)
   - Executes Project A setup and tests
   - Executes Project B setup and tests
   - Aggregates results
   - Generates comparison report

2. **Project Test Scripts** (`run_tests.sh/.bat`)
   - Activates virtual environment
   - Runs test suite
   - Saves results to JSON
   - Logs output

3. **Test Runners** (`test_baseline.py`, `test_enhanced.py`)
   - Load scenarios from JSON
   - Execute each scenario
   - Validate responses
   - Calculate metrics
   - Generate summary

4. **Comparison Generator** (`generate_comparison_report.py`)
   - Loads both result files
   - Calculates improvements
   - Generates markdown report
   - Saves to `results/compare_report.md`

## Data Flow

```
test_scenarios.json
        ↓
    Test Runner
        ↓
   Service Implementation
        ↓
   Validation Logic
        ↓
   results_*.json
        ↓
  Comparison Generator
        ↓
  compare_report.md
```

## Execution Time

| Phase | Time |
|-------|------|
| Setup (first time) | 2-3 min |
| Project A tests | 5-10 sec |
| Project B tests | 5-10 sec |
| Report generation | <1 sec |
| **Total (first run)** | **3-5 min** |
| **Subsequent runs** | **<30 sec** |

## Output Files

### Generated During Execution

```
results/
├── results_pre.json      (~50 KB)    Baseline detailed results
├── results_post.json     (~60 KB)    Enhanced detailed results  
├── log_pre.txt          (~10 KB)    Baseline execution log
├── log_post.txt         (~12 KB)    Enhanced execution log
└── compare_report.md    (~20 KB)    Markdown comparison report

Project_A_BaselineReportService/
├── venv/                (~100 MB)    Virtual environment
├── results/
│   └── results_pre.json
└── logs/
    └── log_pre.txt

Project_B_EnhancedReportService/
├── venv/                (~100 MB)    Virtual environment
├── results/
│   └── results_post.json
└── logs/
    └── log_post.txt
```

## Dependencies

### Python Packages (Both Projects)

- `Flask==3.0.0` - Web framework (for potential API expansion)
- `pytest==7.4.3` - Testing framework
- `pytest-json-report==1.5.0` - JSON result output
- `requests==2.31.0` - HTTP library
- `Werkzeug==3.0.1` - WSGI utilities

### System Requirements

- Python 3.8+
- pip
- ~250 MB disk space (including venvs)
- ~100 MB RAM during execution

## Extension Points

### Adding New Features

1. **New Service Method**: Add to `*_service.py`
2. **New Test Scenario**: Add to `test_scenarios.json`
3. **New Validation Rule**: Modify `_validate_result()` in test runners
4. **New Report Section**: Modify `generate_comparison_report.py`

### Customization

- **Adjust delays**: Modify `simulated_db_delay` constants
- **Change thresholds**: Modify `max_concurrent`, `cache_ttl` values
- **Add dimensions**: Extend `dimensions` in scenarios
- **Custom metrics**: Add to `_generate_kpi_data()`

---

*For more details, see individual README files in each project directory.*
