from flask import Flask, request, jsonify
from flask_cors import CORS
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from database import get_db, init_db
from models import RequestLog
import stats_service
import json

init_db()

app = Flask(__name__)
CORS(app)

def parse_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    if not dt_str:
        return None
    try:
        return datetime.fromisoformat(dt_str)
    except ValueError:
        return None

@app.route('/')
def root():
    return jsonify({
        "message": "API Gateway Rate Limit Monitor",
        "version": "1.0.0",
        "docs": "Visit /api/stats/interface, /api/stats/app, /api/stats/error-rate, /api/stats/slow-interfaces, /api/risk/alerts",
        "endpoints": {
            "interface_stats": "/api/stats/interface",
            "app_stats": "/api/stats/app",
            "error_rate": "/api/stats/error-rate",
            "slow_interfaces": "/api/stats/slow-interfaces",
            "risk_alerts": "/api/risk/alerts",
            "logs": "/api/logs"
        }
    })

@app.route('/api/stats/interface')
def get_interface_statistics():
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    path = request.args.get('path')
    
    start = parse_datetime(start_time)
    end = parse_datetime(end_time)
    
    if not start:
        start = datetime.now() - timedelta(days=7)
    if not end:
        end = datetime.now()
    
    db = next(get_db())
    stats = stats_service.get_interface_stats(db, start, end, path)
    return jsonify(stats)

@app.route('/api/stats/app')
def get_app_statistics():
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    app_id = request.args.get('app_id')
    
    start = parse_datetime(start_time)
    end = parse_datetime(end_time)
    
    if not start:
        start = datetime.now() - timedelta(days=7)
    if not end:
        end = datetime.now()
    
    db = next(get_db())
    stats = stats_service.get_app_stats(db, start, end, app_id)
    return jsonify(stats)

@app.route('/api/stats/error-rate')
def get_error_rate_statistics():
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    threshold = request.args.get('threshold', 0.05, type=float)
    
    start = parse_datetime(start_time)
    end = parse_datetime(end_time)
    
    if not start:
        start = datetime.now() - timedelta(days=7)
    if not end:
        end = datetime.now()
    
    db = next(get_db())
    stats = stats_service.get_error_rate_stats(db, start, end, threshold)
    return jsonify(stats)

@app.route('/api/stats/slow-interfaces')
def get_slow_interfaces():
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    slow_threshold = request.args.get('slow_threshold', 1000, type=float)
    top_n = request.args.get('top_n', 10, type=int)
    
    start = parse_datetime(start_time)
    end = parse_datetime(end_time)
    
    if not start:
        start = datetime.now() - timedelta(days=7)
    if not end:
        end = datetime.now()
    
    db = next(get_db())
    stats = stats_service.get_slow_interfaces(db, start, end, slow_threshold, top_n)
    return jsonify(stats)

@app.route('/api/risk/alerts')
def get_risk_alerts():
    current_time = request.args.get('current_time')
    
    ct = parse_datetime(current_time)
    if not ct:
        ct = datetime.now()
    
    db = next(get_db())
    risks = stats_service.detect_risks(db, ct)
    
    return jsonify({
        "high": risks.get("high", []),
        "medium": risks.get("medium", []),
        "low": risks.get("low", [])
    })

@app.route('/api/logs')
def get_request_logs():
    path = request.args.get('path')
    app_id = request.args.get('app_id')
    status_code = request.args.get('status_code', type=int)
    rate_limited = request.args.get('rate_limited', type=lambda x: x.lower() == 'true' if x else None)
    limit = request.args.get('limit', 100, type=int)
    offset = request.args.get('offset', 0, type=int)
    
    db = next(get_db())
    query = db.query(RequestLog)
    
    if path:
        query = query.filter(RequestLog.path == path)
    if app_id:
        query = query.filter(RequestLog.app_id == app_id)
    if status_code:
        query = query.filter(RequestLog.status_code == status_code)
    if rate_limited is not None:
        query = query.filter(RequestLog.rate_limited == rate_limited)
    
    logs = query.order_by(RequestLog.request_time.desc()).offset(offset).limit(limit).all()
    
    result = []
    for log in logs:
        result.append(log.to_dict())
    
    return jsonify(result)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
