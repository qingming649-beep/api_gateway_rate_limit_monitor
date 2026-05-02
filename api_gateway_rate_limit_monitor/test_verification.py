"""
验证测试脚本 - 使用固定小样本数据手算验证统计口径和风险规则
每个测试场景使用独立的数据库和隔离的数据
"""

import sys
import os
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import List, Dict, Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import RequestLog, Base as RequestLogBase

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
        print("测试结果汇总")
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

def create_isolated_db(db_name: str, logs: List[Dict[str, Any]]) -> Session:
    db_path = f"./{db_name}.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    RequestLogBase.metadata.create_all(bind=engine)
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    for log_data in logs:
        log = RequestLog(**log_data)
        db.add(log)
    
    db.commit()
    return db, db_path

def close_and_remove_db(db: Session, db_path: str):
    db.close()
    try:
        if os.path.exists(db_path):
            os.remove(db_path)
    except:
        pass

def float_equal(a: float, b: float, tolerance: float = 0.02) -> bool:
    return abs(a - b) < tolerance

# ========== 测试场景 1: 接口统计口径验证 ==========
def test_interface_stats(result: TestResult):
    print("\n【测试场景 1: 接口统计口径验证】")
    print("-" * 80)
    print("测试数据: 8 条 /api/users 请求")
    print("耗时: [100, 150, 200, 250, 300, 350, 400, 450]")
    print("状态码: 200×6, 404×1, 500×1")
    print("限流: rate_limited=True×2")
    print()
    
    logs = [
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=8), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.1", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=7), "status_code": 200, "duration": 150.0, "request_ip": "10.0.0.1", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=6), "status_code": 200, "duration": 200.0, "request_ip": "10.0.0.2", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=5), "status_code": 404, "duration": 250.0, "request_ip": "10.0.0.2", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=4), "status_code": 200, "duration": 300.0, "request_ip": "10.0.0.3", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=3), "status_code": 500, "duration": 350.0, "request_ip": "10.0.0.3", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=2), "status_code": 200, "duration": 400.0, "request_ip": "10.0.0.4", "rate_limited": True},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=1), "status_code": 200, "duration": 450.0, "request_ip": "10.0.0.4", "rate_limited": True},
    ]
    
    db, db_path = create_isolated_db("test_interface_stats", logs)
    
    from stats_service import get_interface_stats
    stats_list = get_interface_stats(db)
    
    if stats_list:
        stats = stats_list[0]
        
        # 1. 接口调用次数
        expected = 8
        actual = stats["total_requests"]
        result.add("接口调用次数", expected, actual, expected == actual)
        
        # 2. 平均耗时
        # (100+150+200+250+300+350+400+450) / 8 = 2200 / 8 = 275.0
        expected = 275.0
        actual = stats["avg_duration"]
        result.add("平均耗时", expected, actual, float_equal(expected, actual))
        
        # 3. P95 耗时
        # 排序后: [100, 150, 200, 250, 300, 350, 400, 450]
        # P95 位置: 8 * 0.95 = 7.6 -> int=7 -> 下标 7 -> 450.0
        expected = 450.0
        actual = stats["p95_duration"]
        result.add("P95 耗时", expected, actual, float_equal(expected, actual))
        
        # 4. 错误率
        # 错误: status_code >= 400: 404, 500 -> 2 条
        # 错误率 = 2/8 = 0.25
        expected = 0.25
        actual = stats["error_rate"]
        result.add("错误率", expected, actual, float_equal(expected, actual))
        
        # 5. 限流命中次数
        expected = 2
        actual = stats["rate_limited_count"]
        result.add("限流命中次数", expected, actual, expected == actual)
    else:
        result.add("接口统计 - 未找到数据", "有数据", "无数据", False)
    
    close_and_remove_db(db, db_path)

# ========== 测试场景 2: 调用方维度统计验证 ==========
def test_app_stats(result: TestResult):
    print("\n【测试场景 2: 调用方维度统计验证】")
    print("-" * 80)
    print("测试数据: app_001 有 5 条请求")
    print()
    
    logs = [
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=5), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.1", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=4), "status_code": 200, "duration": 150.0, "request_ip": "10.0.0.1", "rate_limited": False},
        {"path": "/api/orders", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=3), "status_code": 201, "duration": 200.0, "request_ip": "10.0.0.2", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=2), "status_code": 500, "duration": 250.0, "request_ip": "10.0.0.3", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=1), "status_code": 429, "duration": 50.0, "request_ip": "10.0.0.4", "rate_limited": True},
        {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=1), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.5", "rate_limited": False},
    ]
    
    db, db_path = create_isolated_db("test_app_stats", logs)
    
    from stats_service import get_app_stats
    stats_list = get_app_stats(db, app_id="app_001")
    
    if stats_list:
        stats = stats_list[0]
        
        # app_001 请求量
        expected = 5
        actual = stats["total_requests"]
        result.add("调用方请求量 - app_001", expected, actual, expected == actual)
        
        # 成功数: status_code < 400
        # 200,200,201 -> 3 条成功
        # 500,429 -> 2 条错误
        expected_success = 3
        actual_success = stats["success_count"]
        result.add("调用方成功数 - app_001", expected_success, actual_success, expected_success == actual_success)
        
        # 唯一 IP 数: 10.0.0.1, 10.0.0.2, 10.0.0.3, 10.0.0.4 -> 4 个
        expected_ips = 4
        actual_ips = stats["unique_ips"]
        result.add("调用方唯一 IP 数", expected_ips, actual_ips, expected_ips == actual_ips)
    else:
        result.add("调用方统计 - 未找到 app_001", "有数据", "无数据", False)
    
    close_and_remove_db(db, db_path)

# ========== 测试场景 3: 慢接口排行验证 ==========
def test_slow_interfaces(result: TestResult):
    print("\n【测试场景 3: 慢接口排行验证】")
    print("-" * 80)
    print("测试数据:")
    print("  /api/orders: [800, 900, 1200, 2500] ms")
    print("  /api/users: [100, 200, 300, 400] ms")
    print()
    
    logs = [
        {"path": "/api/orders", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=10), "status_code": 200, "duration": 800.0, "request_ip": "10.0.0.1", "rate_limited": False},
        {"path": "/api/orders", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=9), "status_code": 200, "duration": 900.0, "request_ip": "10.0.0.1", "rate_limited": False},
        {"path": "/api/orders", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=8), "status_code": 200, "duration": 1200.0, "request_ip": "10.0.0.2", "rate_limited": False},
        {"path": "/api/orders", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=7), "status_code": 201, "duration": 2500.0, "request_ip": "10.0.0.2", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=6), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.1", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=5), "status_code": 200, "duration": 200.0, "request_ip": "10.0.0.1", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=4), "status_code": 200, "duration": 300.0, "request_ip": "10.0.0.2", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_002", "request_time": CURRENT_TIME - timedelta(minutes=3), "status_code": 200, "duration": 400.0, "request_ip": "10.0.0.2", "rate_limited": False},
    ]
    
    db, db_path = create_isolated_db("test_slow_interfaces", logs)
    
    from stats_service import get_slow_interfaces
    slow_list = get_slow_interfaces(db)
    
    if slow_list:
        first = slow_list[0]
        
        # 慢接口第一名应该是 /api/orders
        # /api/orders P95: [800,900,1200,2500] 排序后
        # P95 = 4 * 0.95 = 3.8 -> int=3 -> 2500
        expected_path = "/api/orders"
        expected_p95 = 2500.0
        
        result.add("慢接口排行 - 第一名路径", expected_path, first["path"], expected_path == first["path"])
        result.add("慢接口排行 - 第一名 P95", expected_p95, first["p95_duration"], float_equal(expected_p95, first["p95_duration"]))
    else:
        result.add("慢接口排行 - 无数据", "有数据", "无数据", False)
    
    close_and_remove_db(db, db_path)

# ========== 测试场景 4: app_id 短时间请求暴增风险 ==========
def test_risk_app_burst(result: TestResult):
    print("\n【测试场景 4: app_id 短时间请求暴增风险】")
    print("-" * 80)
    print("规则说明:")
    print("  - 暴增窗口: 最近 30 分钟")
    print("  - 正常参考窗口: 前 3.5 小时 (4小时 - 30分钟)")
    print("  - 触发条件: 暴增速率 > 正常速率 × 5")
    print()
    print("测试数据:")
    print("  - 正常期 (4小时前 ~ 30分钟前): 7 条请求")
    print("  - 暴增期 (最近 30 分钟): 50 条请求")
    print("  - 计算: 正常速率 = 7/(3.5×60) ≈ 0.033 条/分钟")
    print("  -      暴增速率 = 50/30 ≈ 1.67 条/分钟")
    print("  -      1.67 > 0.033 × 5 (0.165) => 触发风险")
    print()
    
    logs = []
    
    # 正常期: 4小时前 ~ 30分钟前
    for i in range(7):
        logs.append({
            "path": "/api/users",
            "app_id": "app_burst",
            "request_time": CURRENT_TIME - timedelta(hours=3, minutes=30 - i * 10),
            "status_code": 200,
            "duration": 100.0,
            "request_ip": "192.168.1.10",
            "rate_limited": False
        })
    
    # 暴增期: 最近 30 分钟
    for i in range(50):
        logs.append({
            "path": "/api/users" if i % 2 == 0 else "/api/orders",
            "app_id": "app_burst",
            "request_time": CURRENT_TIME - timedelta(minutes=29 - (i // 3)),
            "status_code": 200,
            "duration": 100.0,
            "request_ip": f"192.168.1.{20 + (i % 5)}",
            "rate_limited": False
        })
    
    # 其他 app 的正常数据
    for i in range(10):
        logs.append({
            "path": "/api/users",
            "app_id": "app_normal",
            "request_time": CURRENT_TIME - timedelta(minutes=25 - i),
            "status_code": 200,
            "duration": 100.0,
            "request_ip": "10.0.0.1",
            "rate_limited": False
        })
    
    db, db_path = create_isolated_db("test_risk_app_burst", logs)
    
    from stats_service import detect_risks
    risks = detect_risks(db, CURRENT_TIME)
    high_risks = risks.get("high", [])
    
    app_burst_risk = next((r for r in high_risks if r["risk_type"] == "APP_BURST_REQUESTS" and r["details"]["app_id"] == "app_burst"), None)
    
    result.add(
        "风险规则 - app_id 短时间请求暴增",
        "应触发高风险",
        "触发高风险" if app_burst_risk else "未触发",
        app_burst_risk is not None
    )
    
    if app_burst_risk:
        result.add(
            "风险规则 - 暴增请求数验证",
            50,
            app_burst_risk["details"]["burst_count"],
            app_burst_risk["details"]["burst_count"] == 50
        )
    
    close_and_remove_db(db, db_path)

# ========== 测试场景 5: 单 IP 疑似刷接口风险 ==========
def test_risk_suspicious_ip(result: TestResult):
    print("\n【测试场景 5: 单 IP 疑似刷接口风险】")
    print("-" * 80)
    print("规则说明:")
    print("  - 时间窗口: 最近 30 分钟")
    print("  - 触发阈值: 请求数 > 200")
    print("  - 高风险条件: 请求数 > 500 或 错误率 > 50%")
    print()
    print("测试数据:")
    print("  - IP 192.168.200.1: 600 次请求 (>500 => 高风险)")
    print()
    
    logs = []
    
    # 疑似刷接口的 IP: 600 次请求
    for i in range(600):
        logs.append({
            "path": f"/api/resource_{i % 3}",
            "app_id": f"app_00{(i % 3) + 1}",
            "request_time": CURRENT_TIME - timedelta(minutes=29 - (i // 25)),
            "status_code": 200 if i % 3 == 0 else 404,
            "duration": 50.0,
            "request_ip": "192.168.200.1",
            "rate_limited": False
        })
    
    # 其他正常 IP 的数据
    for i in range(50):
        logs.append({
            "path": "/api/users",
            "app_id": "app_001",
            "request_time": CURRENT_TIME - timedelta(minutes=20 - i),
            "status_code": 200,
            "duration": 100.0,
            "request_ip": f"10.0.0.{i % 20}",
            "rate_limited": False
        })
    
    db, db_path = create_isolated_db("test_risk_suspicious_ip", logs)
    
    from stats_service import detect_risks
    risks = detect_risks(db, CURRENT_TIME)
    high_risks = risks.get("high", [])
    
    suspicious_ip_risk = next((r for r in high_risks if r["risk_type"] == "SUSPICIOUS_IP" and r["details"]["ip"] == "192.168.200.1"), None)
    
    result.add(
        "风险规则 - 单 IP 疑似刷接口",
        "应触发高风险",
        "触发高风险" if suspicious_ip_risk else "未触发",
        suspicious_ip_risk is not None
    )
    
    if suspicious_ip_risk:
        result.add(
            "风险规则 - 可疑 IP 请求数",
            600,
            suspicious_ip_risk["details"]["request_count"],
            suspicious_ip_risk["details"]["request_count"] == 600
        )
    
    close_and_remove_db(db, db_path)

# ========== 测试场景 6: 接口 5xx 错误率升高风险 ==========
def test_risk_high_5xx(result: TestResult):
    print("\n【测试场景 6: 接口 5xx 错误率升高风险】")
    print("-" * 80)
    print("规则说明:")
    print("  - 时间窗口: 最近 2 小时")
    print("  - 触发阈值: 5xx 错误率 >= 10%")
    print("  - 高风险条件: 5xx 错误率 >= 30%")
    print()
    print("测试数据:")
    print("  - /api/payments: 4 条请求, 3 条 5xx")
    print("  - 5xx 错误率 = 3/4 = 75% >= 30% => 高风险")
    print()
    
    logs = [
        {"path": "/api/payments", "app_id": "app_003", "request_time": CURRENT_TIME - timedelta(minutes=90), "status_code": 500, "duration": 1500.0, "request_ip": "10.0.0.5", "rate_limited": False},
        {"path": "/api/payments", "app_id": "app_003", "request_time": CURRENT_TIME - timedelta(minutes=80), "status_code": 502, "duration": 2000.0, "request_ip": "10.0.0.5", "rate_limited": False},
        {"path": "/api/payments", "app_id": "app_003", "request_time": CURRENT_TIME - timedelta(minutes=70), "status_code": 503, "duration": 1800.0, "request_ip": "10.0.0.5", "rate_limited": False},
        {"path": "/api/payments", "app_id": "app_003", "request_time": CURRENT_TIME - timedelta(minutes=60), "status_code": 200, "duration": 300.0, "request_ip": "10.0.0.5", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=30), "status_code": 200, "duration": 100.0, "request_ip": "10.0.0.1", "rate_limited": False},
        {"path": "/api/users", "app_id": "app_001", "request_time": CURRENT_TIME - timedelta(minutes=20), "status_code": 404, "duration": 150.0, "request_ip": "10.0.0.1", "rate_limited": False},
    ]
    
    db, db_path = create_isolated_db("test_risk_high_5xx", logs)
    
    from stats_service import detect_risks
    risks = detect_risks(db, CURRENT_TIME)
    high_risks = risks.get("high", [])
    
    high_5xx_risk = next((r for r in high_risks if r["risk_type"] == "HIGH_5XX_ERROR_RATE" and r["details"]["path"] == "/api/payments"), None)
    
    result.add(
        "风险规则 - 接口 5xx 错误率升高",
        "应触发高风险",
        "触发高风险" if high_5xx_risk else "未触发",
        high_5xx_risk is not None
    )
    
    if high_5xx_risk:
        expected_error_rate = 0.75  # 3/4
        actual_error_rate = high_5xx_risk["details"]["error_rate"]
        result.add(
            "风险规则 - 5xx 错误率",
            expected_error_rate,
            actual_error_rate,
            float_equal(expected_error_rate, actual_error_rate, 0.01)
        )
    
    close_and_remove_db(db, db_path)

# ========== 测试场景 7: 限流规则命中过多风险 ==========
def test_risk_excessive_rate_limit(result: TestResult):
    print("\n【测试场景 7: 限流规则命中过多风险】")
    print("-" * 80)
    print("规则说明:")
    print("  - 时间窗口: 最近 1 小时")
    print("  - 触发条件: 限流命中数 >= 100 或 限流比例 >= 5%")
    print("  - 高风险条件: 限流命中数 >= 500 或 限流比例 >= 15%")
    print()
    print("测试数据:")
    print("  - 正常请求: 2000 条")
    print("  - 限流命中: 150 条 (>=100 => 触发)")
    print("  - 限流比例 = 150/(2000+150) ≈ 6.98%")
    print("  - 150 < 500 且 6.98% < 15% => 中风险")
    print()
    
    logs = []
    
    # 正常请求: 2000 条
    for i in range(2000):
        logs.append({
            "path": "/api/auth/login",
            "app_id": "app_005",
            "request_time": CURRENT_TIME - timedelta(minutes=59 - (i // 40)),
            "status_code": 200,
            "duration": 100.0,
            "request_ip": f"10.0.1.{i % 50}",
            "rate_limited": False
        })
    
    # 限流命中: 150 条
    for i in range(150):
        logs.append({
            "path": "/api/auth/login",
            "app_id": "app_005",
            "request_time": CURRENT_TIME - timedelta(minutes=29 - (i // 6)),
            "status_code": 429,
            "duration": 50.0,
            "request_ip": f"10.0.2.{i % 20}",
            "rate_limited": True
        })
    
    db, db_path = create_isolated_db("test_risk_rate_limit", logs)
    
    from stats_service import detect_risks
    risks = detect_risks(db, CURRENT_TIME)
    high_risks = risks.get("high", [])
    medium_risks = risks.get("medium", [])
    
    all_risks = high_risks + medium_risks
    rate_limit_risk = next((r for r in all_risks if r["risk_type"] == "EXCESSIVE_RATE_LIMIT"), None)
    
    result.add(
        "风险规则 - 限流规则命中过多",
        "应触发风险",
        "触发风险" if rate_limit_risk else "未触发",
        rate_limit_risk is not None
    )
    
    if rate_limit_risk:
        result.add(
            "风险规则 - 限流命中数量",
            150,
            rate_limit_risk["details"]["rate_limited_count"],
            rate_limit_risk["details"]["rate_limited_count"] == 150
        )
        
        # 验证是中风险 (不是高风险)
        is_medium_risk = any(r["risk_type"] == "EXCESSIVE_RATE_LIMIT" for r in medium_risks)
        result.add(
            "风险规则 - 限流风险等级",
            "中风险 (medium)",
            "中风险" if is_medium_risk else "高风险",
            is_medium_risk
        )
    
    close_and_remove_db(db, db_path)

def run_tests():
    print("=" * 80)
    print("API 网关限流监控 - 统计口径与风险规则验证测试")
    print("=" * 80)
    print(f"测试时间基准: {CURRENT_TIME}")
    
    result = TestResult()
    
    test_interface_stats(result)
    test_app_stats(result)
    test_slow_interfaces(result)
    test_risk_app_burst(result)
    test_risk_suspicious_ip(result)
    test_risk_high_5xx(result)
    test_risk_excessive_rate_limit(result)
    
    passed, failed = result.print_summary()
    
    return passed, failed

if __name__ == "__main__":
    run_tests()
