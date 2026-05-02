"""
API 接口层测试 - 使用 Flask test_client 验证真实 API 返回
验证内容：HTTP 状态码、返回字段名、核心数值
每个测试使用独立的数据库，确保数据隔离
"""

import sys
import os
import importlib
from datetime import datetime, timedelta
from typing import List, Dict, Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CURRENT_TIME = datetime(2026, 5, 2, 15, 0, 0)

class TestResult:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.results = []
    
    def add(self, test_name: str, expected, actual, passed: bool):
        status = "PASS" if passed else "FAIL"
        self.results.append({
            "name": test_name,
            "expected": expected,
            "actual": actual,
            "status": status
        })
        if passed:
            self.passed += 1
        else:
            self.failed += 1
    
    def print_summary(self):
        print("\n" + "=" * 80)
        print("API 接口层测试结果汇总")
        print("=" * 80)
        for r in self.results:
            status_mark = "✅" if r["status"] == "PASS" else "❌"
            print(f"{status_mark} {r['name']}")
            print(f"   预期值: {r['expected']}")
            print(f"   实际值: {r['actual']}")
            print(f"   状态: {r['status']}")
            print()
        
        print("=" * 80)
        print(f"总计: {self.passed + self.failed} 项")
        print(f"通过: {self.passed} 项")
        print(f"失败: {self.failed} 项")
        
        if self.failed > 0:
            print(f"\n❌ {self.failed} 项测试失败!")
        else:
            print(f"\n✅ 所有 {self.passed} 项测试通过!")
        print("=" * 80)
        
        return self.passed, self.failed

def float_equal(a: float, b: float, tolerance: float = 0.02) -> bool:
    return abs(a - b) < tolerance

def setup_isolated_test_environment(db_name: str):
    db_path = f"./{db_name}.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    db_url = f"sqlite:///{db_path}"
    
    import database
    database.set_database_url(db_url)
    
    import main
    importlib.reload(main)
    
    return main.app, db_path

def insert_test_data(db, logs: List[Dict[str, Any]]):
    from models import RequestLog
    
    for log_data in logs:
        log = RequestLog(**log_data)
        db.add(log)
    
    db.commit()

def cleanup_test_environment(db_path: str):
    try:
        if os.path.exists(db_path):
            os.remove(db_path)
    except:
        pass

# ========== 测试数据定义 ==========

TEST_DATA_INTERFACE_STATS = [
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=8), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.1", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=7), "status_code": 200, "duration": 150.0, "request_ip": "10.0.0.1", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=6), "status_code": 200, "duration": 200.0, "request_ip": "10.0.0.2", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=5), "status_code": 404, "duration": 250.0, "request_ip": "10.0.0.2", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=4), "status_code": 200, "duration": 300.0, "request_ip": "10.0.0.3", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=3), "status_code": 500, "duration": 350.0, "request_ip": "10.0.0.3", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=2), "status_code": 200, "duration": 400.0, "request_ip": "10.0.0.4", "rate_limited": True},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=1), "status_code": 200, "duration": 450.0, "request_ip": "10.0.0.4", "rate_limited": True},
]

TEST_DATA_APP_STATS = [
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=5), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.1", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=4), "status_code": 200, "duration": 150.0, "request_ip": "10.0.0.1", "rate_limited": False},
    {"path": "/api/orders", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=3), "status_code": 201, "duration": 200.0, "request_ip": "10.0.0.2", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=2), "status_code": 500, "duration": 250.0, "request_ip": "10.0.0.3", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=1), "status_code": 429, "duration": 50.0, "request_ip": "10.0.0.4", "rate_limited": True},
    {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=1), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.5", "rate_limited": False},
]

TEST_DATA_ERROR_RATE = [
    {"path": "/api/payments", "app_id": "app_003", "request_time": CURRENT_TIME - timedelta(minutes=30), "status_code": 500, "duration": 1500.0, "request_ip": "10.0.0.5", "rate_limited": False},
    {"path": "/api/payments", "app_id": "app_003", "request_time": CURRENT_TIME - timedelta(minutes=25), "status_code": 502, "duration": 2000.0, "request_ip": "10.0.0.5", "rate_limited": False},
    {"path": "/api/payments", "app_id": "app_003", "request_time": CURRENT_TIME - timedelta(minutes=20), "status_code": 503, "duration": 1800.0, "request_ip": "10.0.0.5", "rate_limited": False},
    {"path": "/api/payments", "app_id": "app_003", "request_time": CURRENT_TIME - timedelta(minutes=15), "status_code": 200, "duration": 300.0, "request_ip": "10.0.0.5", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=10), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.1", "rate_limited": False},
]

TEST_DATA_SLOW_INTERFACES = [
    {"path": "/api/orders", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=10), "status_code": 200, "duration": 800.0, "request_ip": "10.0.0.1", "rate_limited": False},
    {"path": "/api/orders", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=9), "status_code": 200, "duration": 900.0, "request_ip": "10.0.0.1", "rate_limited": False},
    {"path": "/api/orders", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=8), "status_code": 200, "duration": 1200.0, "request_ip": "10.0.0.2", "rate_limited": False},
    {"path": "/api/orders", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=7), "status_code": 201, "duration": 2500.0, "request_ip": "10.0.0.2", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=6), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.1", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=5), "status_code": 200, "duration": 200.0, "request_ip": "10.0.0.1", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=4), "status_code": 200, "duration": 300.0, "request_ip": "10.0.0.2", "rate_limited": False},
    {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=3), "status_code": 200, "duration": 400.0, "request_ip": "10.0.0.2", "rate_limited": False},
]

TEST_DATA_RISK_ALERTS = []
for i in range(7):
    TEST_DATA_RISK_ALERTS.append({
        "path": "/api/users",
        "app_id": "app_burst",
        "request_time": CURRENT_TIME - timedelta(hours=3, minutes=30 - i * 10),
        "status_code": 200,
        "duration": 100.0,
        "request_ip": "192.168.1.10",
        "rate_limited": False
    })
for i in range(50):
    TEST_DATA_RISK_ALERTS.append({
        "path": "/api/users" if i % 2 == 0 else "/api/orders",
        "app_id": "app_burst",
        "request_time": CURRENT_TIME - timedelta(minutes=29 - (i // 3)),
        "status_code": 200,
        "duration": 100.0,
        "request_ip": f"192.168.1.{20 + (i % 5)}",
        "rate_limited": False
    })

# ========== 接口测试函数 ==========

def test_api_interface_stats(result: TestResult):
    print("\n【接口层测试 1: /api/stats/interface】")
    print("-" * 80)
    print("测试数据: 8 条 /api/users 请求")
    print()
    
    app, db_path = setup_isolated_test_environment("test_api_interface")
    
    import database
    db = next(database.get_db())
    insert_test_data(db, TEST_DATA_INTERFACE_STATS)
    
    client = app.test_client()
    
    start_time_str = (CURRENT_TIME - timedelta(hours=1)).isoformat()
    end_time_str = (CURRENT_TIME + timedelta(hours=1)).isoformat()
    
    response = client.get(f'/api/stats/interface?start_time={start_time_str}&end_time={end_time_str}')
    
    result.add(
        "接口状态码 - /api/stats/interface",
        200,
        response.status_code,
        response.status_code == 200
    )
    
    data = response.json
    
    result.add(
        "返回类型 - 应为列表",
        "list",
        type(data).__name__,
        isinstance(data, list)
    )
    
    if isinstance(data, list) and len(data) > 0:
        stats = data[0]
        
        expected_fields = ['path', 'total_requests', 'success_count', 'error_count', 'error_rate', 
                          'avg_duration', 'max_duration', 'min_duration', 'p95_duration', 'rate_limited_count']
        missing_fields = [f for f in expected_fields if f not in stats]
        
        result.add(
            "返回字段完整性",
            f"包含所有字段",
            f"缺失: {missing_fields}" if missing_fields else "所有字段都存在",
            len(missing_fields) == 0
        )
        
        result.add(
            "接口路径",
            "/api/users",
            stats.get('path'),
            stats.get('path') == "/api/users"
        )
        
        result.add(
            "接口调用次数",
            8,
            stats.get('total_requests'),
            stats.get('total_requests') == 8
        )
        
        result.add(
            "平均耗时",
            275.0,
            stats.get('avg_duration'),
            float_equal(stats.get('avg_duration', 0), 275.0)
        )
        
        result.add(
            "P95 耗时",
            450.0,
            stats.get('p95_duration'),
            float_equal(stats.get('p95_duration', 0), 450.0)
        )
        
        result.add(
            "错误率",
            0.25,
            stats.get('error_rate'),
            float_equal(stats.get('error_rate', 0), 0.25)
        )
        
        result.add(
            "限流命中次数",
            2,
            stats.get('rate_limited_count'),
            stats.get('rate_limited_count') == 2
        )
    
    db.close()
    cleanup_test_environment(db_path)

def test_api_app_stats(result: TestResult):
    print("\n【接口层测试 2: /api/stats/app】")
    print("-" * 80)
    print("测试数据: app_001 有 5 条请求")
    print()
    
    app, db_path = setup_isolated_test_environment("test_api_app")
    
    import database
    db = next(database.get_db())
    insert_test_data(db, TEST_DATA_APP_STATS)
    
    client = app.test_client()
    
    start_time_str = (CURRENT_TIME - timedelta(hours=1)).isoformat()
    end_time_str = (CURRENT_TIME + timedelta(hours=1)).isoformat()
    
    response = client.get(f'/api/stats/app?start_time={start_time_str}&end_time={end_time_str}&app_id=app_001')
    
    result.add(
        "接口状态码 - /api/stats/app",
        200,
        response.status_code,
        response.status_code == 200
    )
    
    data = response.json
    
    if isinstance(data, list) and len(data) > 0:
        stats = data[0]
        
        result.add(
            "调用方 ID",
            "app_001",
            stats.get('app_id'),
            stats.get('app_id') == "app_001"
        )
        
        result.add(
            "调用方请求量",
            5,
            stats.get('total_requests'),
            stats.get('total_requests') == 5
        )
        
        result.add(
            "调用方唯一 IP 数",
            4,
            stats.get('unique_ips'),
            stats.get('unique_ips') == 4
        )
    
    db.close()
    cleanup_test_environment(db_path)

def test_api_error_rate(result: TestResult):
    print("\n【接口层测试 3: /api/stats/error-rate】")
    print("-" * 80)
    print("测试数据: /api/payments 有 75% 的 5xx 错误率")
    print()
    
    app, db_path = setup_isolated_test_environment("test_api_error")
    
    import database
    db = next(database.get_db())
    insert_test_data(db, TEST_DATA_ERROR_RATE)
    
    client = app.test_client()
    
    start_time_str = (CURRENT_TIME - timedelta(hours=1)).isoformat()
    end_time_str = (CURRENT_TIME + timedelta(hours=1)).isoformat()
    
    response = client.get(f'/api/stats/error-rate?start_time={start_time_str}&end_time={end_time_str}&threshold=0.5')
    
    result.add(
        "接口状态码 - /api/stats/error-rate",
        200,
        response.status_code,
        response.status_code == 200
    )
    
    data = response.json
    
    if isinstance(data, list) and len(data) > 0:
        stats = data[0]
        
        result.add(
            "高错误率接口路径",
            "/api/payments",
            stats.get('path'),
            stats.get('path') == "/api/payments"
        )
        
        result.add(
            "错误率 (>=50% 阈值)",
            0.75,
            stats.get('error_rate'),
            float_equal(stats.get('error_rate', 0), 0.75)
        )
        
        result.add(
            "error_distribution 字段存在",
            "存在",
            "存在" if 'error_distribution' in stats else "不存在",
            'error_distribution' in stats
        )
    
    db.close()
    cleanup_test_environment(db_path)

def test_api_slow_interfaces(result: TestResult):
    print("\n【接口层测试 4: /api/stats/slow-interfaces】")
    print("-" * 80)
    print("测试数据: /api/orders 是最慢接口 (P95=2500ms)")
    print()
    
    app, db_path = setup_isolated_test_environment("test_api_slow")
    
    import database
    db = next(database.get_db())
    insert_test_data(db, TEST_DATA_SLOW_INTERFACES)
    
    client = app.test_client()
    
    start_time_str = (CURRENT_TIME - timedelta(hours=1)).isoformat()
    end_time_str = (CURRENT_TIME + timedelta(hours=1)).isoformat()
    
    response = client.get(f'/api/stats/slow-interfaces?start_time={start_time_str}&end_time={end_time_str}&top_n=5')
    
    result.add(
        "接口状态码 - /api/stats/slow-interfaces",
        200,
        response.status_code,
        response.status_code == 200
    )
    
    data = response.json
    
    if isinstance(data, list) and len(data) > 0:
        first = data[0]
        
        result.add(
            "慢接口第一名路径",
            "/api/orders",
            first.get('path'),
            first.get('path') == "/api/orders"
        )
        
        result.add(
            "慢接口第一名 P95",
            2500.0,
            first.get('p95_duration'),
            float_equal(first.get('p95_duration', 0), 2500.0)
        )
        
        result.add(
            "返回数量不超过 top_n",
            "<= 5",
            len(data),
            len(data) <= 5
        )
    
    db.close()
    cleanup_test_environment(db_path)

def test_api_risk_alerts(result: TestResult):
    print("\n【接口层测试 5: /api/risk/alerts】")
    print("-" * 80)
    print("测试数据: app_burst 有请求暴增场景")
    print()
    
    app, db_path = setup_isolated_test_environment("test_api_risk")
    
    import database
    db = next(database.get_db())
    insert_test_data(db, TEST_DATA_RISK_ALERTS)
    
    client = app.test_client()
    
    current_time_str = CURRENT_TIME.isoformat()
    
    response = client.get(f'/api/risk/alerts?current_time={current_time_str}')
    
    result.add(
        "接口状态码 - /api/risk/alerts",
        200,
        response.status_code,
        response.status_code == 200
    )
    
    data = response.json
    
    result.add(
        "返回包含 high/medium/low 字段",
        "包含 high, medium, low",
        f"字段: {list(data.keys())}",
        all(k in data for k in ['high', 'medium', 'low'])
    )
    
    high_risks = data.get('high', [])
    
    app_burst_risk = next((r for r in high_risks if r.get('risk_type') == 'APP_BURST_REQUESTS'), None)
    
    result.add(
        "app_burst 请求暴增风险是否触发",
        "应触发",
        "触发" if app_burst_risk else "未触发",
        app_burst_risk is not None
    )
    
    if app_burst_risk:
        result.add(
            "风险等级",
            "high",
            app_burst_risk.get('risk_level'),
            app_burst_risk.get('risk_level') == "high"
        )
        
        result.add(
            "风险详情包含 burst_count",
            "存在",
            "存在" if 'burst_count' in app_burst_risk.get('details', {}) else "不存在",
            'burst_count' in app_burst_risk.get('details', {})
        )
    
    db.close()
    cleanup_test_environment(db_path)

def run_api_layer_tests():
    print("=" * 80)
    print("API 网关限流监控 - 接口层测试")
    print("=" * 80)
    print(f"测试时间基准: {CURRENT_TIME}")
    print()
    
    result = TestResult()
    
    test_api_interface_stats(result)
    test_api_app_stats(result)
    test_api_error_rate(result)
    test_api_slow_interfaces(result)
    test_api_risk_alerts(result)
    
    passed, failed = result.print_summary()
    
    return passed, failed

if __name__ == "__main__":
    run_api_layer_tests()
