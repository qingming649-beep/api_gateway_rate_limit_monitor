from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from models import RequestLog
import statistics

def get_interface_stats(
    db: Session,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    path: Optional[str] = None
) -> List[Dict[str, Any]]:
    query = db.query(RequestLog)
    
    if start_time:
        query = query.filter(RequestLog.request_time >= start_time)
    if end_time:
        query = query.filter(RequestLog.request_time <= end_time)
    if path:
        query = query.filter(RequestLog.path == path)
    
    paths = [r[0] for r in db.query(RequestLog.path).distinct().all()]
    if path:
        paths = [path]
    
    results = []
    for p in paths:
        path_query = query.filter(RequestLog.path == p)
        total = path_query.count()
        
        if total == 0:
            continue
        
        success_count = path_query.filter(RequestLog.status_code < 400).count()
        error_count = total - success_count
        error_rate = error_count / total if total > 0 else 0
        
        duration_list = [r.duration for r in path_query.all()]
        avg_duration = statistics.mean(duration_list) if duration_list else 0
        max_duration = max(duration_list) if duration_list else 0
        min_duration = min(duration_list) if duration_list else 0
        
        sorted_durations = sorted(duration_list)
        p95_index = int(len(sorted_durations) * 0.95)
        p95_duration = sorted_durations[p95_index] if sorted_durations and p95_index < len(sorted_durations) else 0
        
        rate_limited_count = path_query.filter(RequestLog.rate_limited == True).count()
        
        results.append({
            "path": p,
            "total_requests": total,
            "success_count": success_count,
            "error_count": error_count,
            "error_rate": round(error_rate, 4),
            "avg_duration": round(avg_duration, 2),
            "max_duration": round(max_duration, 2),
            "min_duration": round(min_duration, 2),
            "p95_duration": round(p95_duration, 2),
            "rate_limited_count": rate_limited_count
        })
    
    return sorted(results, key=lambda x: x["total_requests"], reverse=True)

def get_app_stats(
    db: Session,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    app_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    query = db.query(RequestLog)
    
    if start_time:
        query = query.filter(RequestLog.request_time >= start_time)
    if end_time:
        query = query.filter(RequestLog.request_time <= end_time)
    if app_id:
        query = query.filter(RequestLog.app_id == app_id)
    
    app_ids = [r[0] for r in db.query(RequestLog.app_id).distinct().all()]
    if app_id:
        app_ids = [app_id]
    
    results = []
    for aid in app_ids:
        app_query = query.filter(RequestLog.app_id == aid)
        total = app_query.count()
        
        if total == 0:
            continue
        
        success_count = app_query.filter(RequestLog.status_code < 400).count()
        error_count = total - success_count
        error_rate = error_count / total if total > 0 else 0
        
        duration_list = [r.duration for r in app_query.all()]
        avg_duration = statistics.mean(duration_list) if duration_list else 0
        
        rate_limited_count = app_query.filter(RequestLog.rate_limited == True).count()
        
        unique_ips = app_query.group_by(RequestLog.request_ip).count()
        
        results.append({
            "app_id": aid,
            "total_requests": total,
            "success_count": success_count,
            "error_count": error_count,
            "error_rate": round(error_rate, 4),
            "avg_duration": round(avg_duration, 2),
            "rate_limited_count": rate_limited_count,
            "unique_ips": unique_ips
        })
    
    return sorted(results, key=lambda x: x["total_requests"], reverse=True)

def get_error_rate_stats(
    db: Session,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    threshold: float = 0.05
) -> List[Dict[str, Any]]:
    query = db.query(RequestLog)
    
    if start_time:
        query = query.filter(RequestLog.request_time >= start_time)
    if end_time:
        query = query.filter(RequestLog.request_time <= end_time)
    
    paths = [r[0] for r in db.query(RequestLog.path).distinct().all()]
    
    results = []
    for p in paths:
        path_query = query.filter(RequestLog.path == p)
        total = path_query.count()
        
        if total == 0:
            continue
        
        error_count = path_query.filter(RequestLog.status_code >= 400).count()
        error_rate = error_count / total if total > 0 else 0
        
        if error_rate >= threshold:
            error_codes = {}
            for log in path_query.filter(RequestLog.status_code >= 400).all():
                code_str = str(log.status_code)
                if code_str not in error_codes:
                    error_codes[code_str] = 0
                error_codes[code_str] += 1
            
            results.append({
                "path": p,
                "total_requests": total,
                "error_count": error_count,
                "error_rate": round(error_rate, 4),
                "error_distribution": error_codes
            })
    
    return sorted(results, key=lambda x: x["error_rate"], reverse=True)

def get_slow_interfaces(
    db: Session,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    slow_threshold: float = 1000,
    top_n: int = 10
) -> List[Dict[str, Any]]:
    query = db.query(RequestLog)
    
    if start_time:
        query = query.filter(RequestLog.request_time >= start_time)
    if end_time:
        query = query.filter(RequestLog.request_time <= end_time)
    
    paths = [r[0] for r in db.query(RequestLog.path).distinct().all()]
    
    results = []
    for p in paths:
        path_query = query.filter(RequestLog.path == p)
        total = path_query.count()
        
        if total == 0:
            continue
        
        duration_list = [r.duration for r in path_query.all()]
        avg_duration = statistics.mean(duration_list) if duration_list else 0
        
        sorted_durations = sorted(duration_list)
        p95_index = int(len(sorted_durations) * 0.95)
        p95_duration = sorted_durations[p95_index] if sorted_durations and p95_index < len(sorted_durations) else 0
        
        slow_count = path_query.filter(RequestLog.duration >= slow_threshold).count()
        slow_rate = slow_count / total if total > 0 else 0
        
        results.append({
            "path": p,
            "total_requests": total,
            "avg_duration": round(avg_duration, 2),
            "p95_duration": round(p95_duration, 2),
            "slow_count": slow_count,
            "slow_rate": round(slow_rate, 4)
        })
    
    sorted_results = sorted(results, key=lambda x: x["p95_duration"], reverse=True)
    return sorted_results[:top_n]

def detect_risks(
    db: Session,
    current_time: Optional[datetime] = None
) -> Dict[str, List[Dict[str, Any]]]:
    if current_time is None:
        current_time = datetime.now()
    
    high_risks = []
    medium_risks = []
    low_risks = []
    
    burst_window_start = current_time - timedelta(minutes=30)
    normal_window_start = current_time - timedelta(hours=4)
    
    app_ids = [r[0] for r in db.query(RequestLog.app_id).distinct().all()]
    
    for aid in app_ids:
        burst_count = db.query(RequestLog).filter(
            RequestLog.app_id == aid,
            RequestLog.request_time >= burst_window_start
        ).count()
        
        normal_count = db.query(RequestLog).filter(
            RequestLog.app_id == aid,
            RequestLog.request_time >= normal_window_start,
            RequestLog.request_time < burst_window_start
        ).count()
        
        normal_rate = normal_count / (3.5 * 60) if normal_count > 0 else 0
        burst_rate = burst_count / 30 if burst_count > 0 else 0
        
        if normal_rate > 0 and burst_rate > normal_rate * 5:
            high_risks.append({
                "risk_type": "APP_BURST_REQUESTS",
                "risk_level": "high",
                "message": f"App {aid} 短时间请求暴增",
                "details": {
                    "app_id": aid,
                    "burst_count": burst_count,
                    "normal_count": normal_count,
                    "burst_rate": round(burst_rate, 2),
                    "normal_rate": round(normal_rate, 2),
                    "increase_ratio": round(burst_rate / normal_rate, 2) if normal_rate > 0 else None
                },
                "timestamp": current_time.isoformat()
            })
    
    ip_addresses = [r[0] for r in db.query(RequestLog.request_ip).distinct().all()]
    
    for ip in ip_addresses:
        ip_query = db.query(RequestLog).filter(
            RequestLog.request_ip == ip,
            RequestLog.request_time >= burst_window_start
        )
        ip_count = ip_query.count()
        
        if ip_count > 200:
            error_ratio = ip_query.filter(RequestLog.status_code >= 400).count() / ip_count if ip_count > 0 else 0
            
            risk_level = "high" if ip_count > 500 or error_ratio > 0.5 else "medium"
            
            risk_item = {
                "risk_type": "SUSPICIOUS_IP",
                "risk_level": risk_level,
                "message": f"IP {ip} 疑似刷接口",
                "details": {
                    "ip": ip,
                    "request_count": ip_count,
                    "error_ratio": round(error_ratio, 4),
                    "time_window_minutes": 30
                },
                "timestamp": current_time.isoformat()
            }
            
            if risk_level == "high":
                high_risks.append(risk_item)
            else:
                medium_risks.append(risk_item)
    
    error_window_start = current_time - timedelta(hours=2)
    paths = [r[0] for r in db.query(RequestLog.path).distinct().all()]
    
    for p in paths:
        error_query = db.query(RequestLog).filter(
            RequestLog.path == p,
            RequestLog.request_time >= error_window_start
        )
        total = error_query.count()
        
        if total == 0:
            continue
        
        error_count = error_query.filter(RequestLog.status_code >= 500).count()
        error_rate = error_count / total if total > 0 else 0
        
        if error_rate >= 0.1:
            risk_level = "high" if error_rate >= 0.3 else "medium"
            
            risk_item = {
                "risk_type": "HIGH_5XX_ERROR_RATE",
                "risk_level": risk_level,
                "message": f"接口 {p} 5xx 错误率升高",
                "details": {
                    "path": p,
                    "total_requests": total,
                    "error_count": error_count,
                    "error_rate": round(error_rate, 4),
                    "time_window_hours": 2
                },
                "timestamp": current_time.isoformat()
            }
            
            if risk_level == "high":
                high_risks.append(risk_item)
            else:
                medium_risks.append(risk_item)
    
    rate_limit_window_start = current_time - timedelta(hours=1)
    rate_limit_count = db.query(RequestLog).filter(
        RequestLog.rate_limited == True,
        RequestLog.request_time >= rate_limit_window_start
    ).count()
    
    total_recent = db.query(RequestLog).filter(
        RequestLog.request_time >= rate_limit_window_start
    ).count()
    
    rate_limit_ratio = rate_limit_count / total_recent if total_recent > 0 else 0
    
    if rate_limit_count >= 100 or rate_limit_ratio >= 0.05:
        risk_level = "high" if rate_limit_count >= 500 or rate_limit_ratio >= 0.15 else "medium"
        
        risk_item = {
            "risk_type": "EXCESSIVE_RATE_LIMIT",
            "risk_level": risk_level,
            "message": "限流规则命中过多",
            "details": {
                "rate_limited_count": rate_limit_count,
                "total_requests": total_recent,
                "rate_limit_ratio": round(rate_limit_ratio, 4),
                "time_window_hours": 1
            },
            "timestamp": current_time.isoformat()
        }
        
        if risk_level == "high":
            high_risks.append(risk_item)
        else:
            medium_risks.append(risk_item)
    
    return {
        "high": high_risks,
        "medium": medium_risks,
        "low": low_risks
    }
