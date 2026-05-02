import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models import RequestLog
from database import get_session_local, get_engine, Base, init_db

PATHS = [
    "/api/users",
    "/api/users/{id}",
    "/api/orders",
    "/api/orders/{id}",
    "/api/products",
    "/api/products/{id}",
    "/api/payments",
    "/api/auth/login",
    "/api/auth/logout",
    "/api/notifications",
]

APP_IDS = [
    "app_001",
    "app_002",
    "app_003",
    "app_004",
    "app_005",
    "app_006",
]

STATUS_CODES = [
    200, 200, 200, 200, 200, 201, 204,
    400, 401, 403, 404,
    500, 502, 503
]

def generate_random_ip():
    return f"{random.randint(1, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 255)}"

def generate_duration():
    base_duration = random.uniform(50, 500)
    if random.random() < 0.05:
        return random.uniform(1000, 5000)
    return base_duration

def generate_status_code():
    r = random.random()
    if r < 0.85:
        return random.choice([200, 201, 204])
    elif r < 0.95:
        return random.choice([400, 401, 403, 404])
    else:
        return random.choice([500, 502, 503])

def is_rate_limited():
    return random.random() < 0.02

def generate_mock_data():
    init_db()
    db = get_session_local()()
    
    try:
        end_time = datetime.now()
        start_time = end_time - timedelta(days=7)
        
        normal_ips = [generate_random_ip() for _ in range(50)]
        suspicious_ip = "192.168.1.100"
        
        normal_apps = APP_IDS[:5]
        burst_app = "app_006"
        
        normal_paths = PATHS[:-1]
        error_path = "/api/notifications"
        
        log_entries = []
        
        for _ in range(8000):
            path = random.choice(normal_paths)
            app_id = random.choice(normal_apps)
            request_time = start_time + timedelta(
                seconds=random.randint(0, int((end_time - start_time).total_seconds()))
            )
            status_code = generate_status_code()
            duration = generate_duration()
            request_ip = random.choice(normal_ips)
            rate_limited = is_rate_limited()
            
            log_entries.append(RequestLog(
                path=path,
                app_id=app_id,
                request_time=request_time,
                status_code=status_code,
                duration=duration,
                request_ip=request_ip,
                rate_limited=rate_limited
            ))
        
        burst_start = end_time - timedelta(minutes=30)
        for _ in range(500):
            path = random.choice(PATHS)
            request_time = burst_start + timedelta(
                seconds=random.randint(0, 1800)
            )
            status_code = random.choice([200, 200, 200, 429])
            duration = generate_duration()
            request_ip = random.choice(normal_ips)
            rate_limited = status_code == 429 or random.random() < 0.3
            
            log_entries.append(RequestLog(
                path=path,
                app_id=burst_app,
                request_time=request_time,
                status_code=status_code,
                duration=duration,
                request_ip=request_ip,
                rate_limited=rate_limited
            ))
        
        suspicious_start = end_time - timedelta(hours=2)
        for _ in range(800):
            path = random.choice(PATHS)
            app_id = random.choice(normal_apps)
            request_time = suspicious_start + timedelta(
                seconds=random.randint(0, 7200)
            )
            status_code = random.choice([200, 404, 403])
            duration = random.uniform(10, 100)
            rate_limited = random.random() < 0.4
            
            log_entries.append(RequestLog(
                path=path,
                app_id=app_id,
                request_time=request_time,
                status_code=status_code,
                duration=duration,
                request_ip=suspicious_ip,
                rate_limited=rate_limited
            ))
        
        error_start = end_time - timedelta(hours=4)
        for _ in range(400):
            app_id = random.choice(normal_apps)
            request_time = error_start + timedelta(
                seconds=random.randint(0, 14400)
            )
            status_code = random.choice([500, 502, 503, 500, 500])
            duration = random.uniform(500, 3000)
            request_ip = random.choice(normal_ips)
            rate_limited = False
            
            log_entries.append(RequestLog(
                path=error_path,
                app_id=app_id,
                request_time=request_time,
                status_code=status_code,
                duration=duration,
                request_ip=request_ip,
                rate_limited=rate_limited
            ))
        
        db.bulk_save_objects(log_entries)
        db.commit()
        
        print(f"Generated {len(log_entries)} mock request logs")
        
    except Exception as e:
        db.rollback()
        print(f"Error generating mock data: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    generate_mock_data()
