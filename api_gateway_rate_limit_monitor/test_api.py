import urllib.request
import json

def get_json(url):
    try:
        with urllib.request.urlopen(url) as response:
            return json.loads(response.read().decode('utf-8')), response.status
    except Exception as e:
        return str(e), 500

print('=== 测试根路径 ===')
result, status = get_json('http://127.0.0.1:8000/')
print(f'状态码: {status}')
print(f'响应: {result}')
print()

print('=== 测试接口统计 ===')
result, status = get_json('http://127.0.0.1:8000/api/stats/interface')
print(f'状态码: {status}')
if status == 200:
    print(f'接口数量: {len(result)}')
    if result:
        print(f'第一个接口: {result[0]}')
print()

print('=== 测试调用方统计 ===')
result, status = get_json('http://127.0.0.1:8000/api/stats/app')
print(f'状态码: {status}')
if status == 200:
    print(f'调用方数量: {len(result)}')
    if result:
        print(f'第一个调用方: {result[0]}')
print()

print('=== 测试错误率统计 ===')
result, status = get_json('http://127.0.0.1:8000/api/stats/error-rate')
print(f'状态码: {status}')
if status == 200:
    print(f'高错误率接口数量: {len(result)}')
    if result:
        print(f'第一个高错误率接口: {result[0]}')
print()

print('=== 测试慢接口排行 ===')
result, status = get_json('http://127.0.0.1:8000/api/stats/slow-interfaces')
print(f'状态码: {status}')
if status == 200:
    print(f'慢接口数量: {len(result)}')
    if result:
        print(f'最慢接口: {result[0]}')
print()

print('=== 测试风险识别 ===')
result, status = get_json('http://127.0.0.1:8000/api/risk/alerts')
print(f'状态码: {status}')
if status == 200:
    print(f'高风险: {len(result.get("high", []))} 个')
    print(f'中风险: {len(result.get("medium", []))} 个')
    print(f'低风险: {len(result.get("low", []))} 个')
    if result.get("high"):
        print(f'高风险详情: {result["high"][0]}')
print()

print('=== 测试请求日志 ===')
result, status = get_json('http://127.0.0.1:8000/api/logs?limit=5')
print(f'状态码: {status}')
if status == 200:
    print(f'返回日志数量: {len(result)}')
    if result:
        print(f'最新日志: {result[0]}')
