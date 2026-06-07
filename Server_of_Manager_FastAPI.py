from Demo_of_Face.Realtimeprocess import FaceRecognitionSystem
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi import FastAPI, Request, Form, Depends
from concurrent.futures import ThreadPoolExecutor
from fastapi.templating import Jinja2Templates
from datetime import datetime
import uvicorn
import atexit
import signal
import json
import time
import sys
import os

MONITORS_FILE = 'data/monitors.json'
RECORDS_FILE = 'data/records.json'

app = FastAPI(title = "人脸识别监控系统", description = "基于FastAPI的人脸识别监控管理系统", version = "1.0.0")

templates = Jinja2Templates(directory = "templates")
executor = ThreadPoolExecutor(max_workers=200)

monitors = []
Terminal = {}
task = {}

os.makedirs('data', exist_ok=True)

def shutdown_executor():
    print("正在关闭线程池...")
    executor.shutdown(wait=True)
    print("线程池已关闭")

atexit.register(shutdown_executor)

def make_new_recognizer(ID, monitor_name, monitor_port):
    print(f"正在新建Name:{monitor_name}; Port={monitor_port}")
    Terminal[ID] = FaceRecognitionSystem(monitor_name, monitor_port)
    for i in range(len(monitors)):
        if monitors[i]['name'] == monitor_name and monitors[i]['port'] == monitor_port:
            monitors[i]['init'] = True

def get_mex():
    mex = len(monitors)
    tag = [False] * len(monitors)
    for m in monitors:
        if 'Terminal_ID' in m and m['Terminal_ID'] < len(tag):
            tag[m['Terminal_ID']] = True
    for i in range(len(monitors)):
        if tag[i] == False:
            mex = i
            break
    return mex

def save_data(monitors_list):
    monitors_copy = []
    for monitor in monitors_list:
        monitor_copy = monitor.copy()
        if 'Terminal_ID' in monitor_copy:
            del monitor_copy['Terminal_ID']
        monitors_copy.append(monitor_copy)
    
    try:
        with open(MONITORS_FILE, 'w', encoding='utf-8') as f:
            json.dump(monitors_copy, f, indent=2, ensure_ascii=False)
        print("\n数据已成功保存到 monitors.json")
    except Exception as e:
        print(f"\n保存数据时出错: {e}")

def handle_sigint(signal_num, frame):
    print("\n收到 Ctrl+C 信号，正在保存数据...")
    save_data(monitors)
    for key in Terminal:
        Terminal[key].stop()
    shutdown_executor()
    sys.exit(0)

signal.signal(signal.SIGINT, handle_sigint)

def load_records():
    try:
        with open(RECORDS_FILE, 'r', encoding='utf-8') as f:
            records = json.load(f)
        print("\n操作记录已成功加载到 records.json")
        
        if not isinstance(records, list):
            print(f"警告: records.json 中存储的不是列表，而是 {type(records).__name__}")
            return []
            
        return records
    except FileNotFoundError:
        print(f"\nrecords.json 文件不存在，将创建新文件")
        return []
    except json.JSONDecodeError:
        print(f"\nrecords.json 文件格式错误，将重新创建")
        return []
    except Exception as e:
        print(f"\n加载操作记录时出错: {e}")
        return []

def save_records(records):
    try:
        if not isinstance(records, list):
            records = []
        
        with open(RECORDS_FILE, 'w', encoding='utf-8') as f:
            json.dump(records, f, indent=2, ensure_ascii=False)
        print("\n操作记录已成功保存到 records.json")
    except Exception as e:
        print(f"\n保存操作记录时出错: {e}")

def load_data():
    try:
        with open(MONITORS_FILE, 'r', encoding='utf-8') as f:
            monitors_data = json.load(f)
        print("\n数据已成功加载到 monitors.json")
        
        if not isinstance(monitors_data, list):
            print(f"警告: monitors.json 中存储的不是列表，而是 {type(monitors_data).__name__}")
            return []
            
        return monitors_data
    except FileNotFoundError:
        print(f"\nmonitors.json 文件不存在，将创建新文件")
        return []
    except json.JSONDecodeError:
        print(f"\nmonitors.json 文件格式错误，将重新创建")
        return []
    except Exception as e:
        print(f"\n加载数据时出错: {e}")
        return []

def add_record(operation_type, monitor_name, monitor_port, status):
    records = load_records()
    timestamp = datetime.now().isoformat()
    record = {
        "type": operation_type,
        "monitor_name": monitor_name,
        "monitor_port": monitor_port,
        "timestamp": timestamp,
        "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": status
    }
    
    if not isinstance(records, list):
        records = []
    
    records.insert(0, record)
    if len(records) > 50:
        records = records[:50]
    save_records(records)

@app.get("/", response_class = HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("monitor_control_panel.html", {"request": request})

@app.get("/record", response_class = HTMLResponse)
async def record(request: Request):
    records = load_records()
    if not isinstance(records, list):
        records = []
    
    stats = {'start': 0, 'stop': 0, 'add': 0, 'delete': 0}
    for record in records:
        if record.get('type') == 'start':
            stats['start'] += 1
        elif record.get('type') == 'stop':
            stats['stop'] += 1
        elif record.get('type') == 'add':
            stats['add'] += 1
        elif record.get('type') == 'delete':
            stats['delete'] += 1
    
    monitor_status = {}
    for monitor in monitors:
        monitor_status[monitor['port']] = monitor['status']
    
    return templates.TemplateResponse("record.html", {
        "request": request,
        "records": records,
        "stats": stats,
        "monitor_status": monitor_status
    })

@app.get("/api/monitor/list")
async def list_monitors():
    running_count = sum(1 for monitor in monitors if monitor['status'] == 'running')
    standby_count = sum(1 for monitor in monitors if monitor['status'] == 'standby')
    
    return {
        'success': True, 
        'running_count': running_count, 
        'standby_count': standby_count, 
        'monitors': monitors
    }

@app.post("/api/monitor/start")
async def start_monitor(name: str = Form(...), port: int = Form(...)):
    if name == None or port == None:
        return JSONResponse({
            'success': False, 
            'message': '端口号和名称不能为空'
        }, status_code=400)
    
    monitor = None
    for m in monitors:
        if m['port'] == port and m['name'] == name:
            monitor = m
            break
    
    if not monitor:
        return JSONResponse({
            'success': False, 
            'message': '监控程序不存在'
        }, status_code=404)
    
    if monitor['status'] == 'running':
        return JSONResponse({
            'success': False, 
            'message': '监控程序已经在运行中'
        }, status_code=400)
    
    monitor['status'] = 'running'
    monitor['start_time'] = datetime.now().isoformat()
    if 'last_run' in monitor:
        del monitor['last_run']
    
    Terminal[monitor['Terminal_ID']].start()
    add_record('start', name, port, 'running')
    
    return {
        'success': True, 
        'message': '监控程序已激活', 
        'monitor': monitor
    }

@app.post("/api/monitor/stop")
async def stop_monitor(name: str = Form(...), port: int = Form(...)):
    if name == None or port == None:
        return JSONResponse({
            'success': False, 
            'message': '端口号和名称不能为空'
        }, status_code=400)
    
    monitor = None
    for m in monitors:
        if m['port'] == port and m['name'] == name:
            monitor = m
            break
    
    if not monitor:
        return JSONResponse({
            'success': False, 
            'message': '监控程序不存在'
        }, status_code=404)
    
    if monitor['status'] == 'standby':
        return JSONResponse({
            'success': False, 
            'message': '监控程序已经在待机中'
        }, status_code=400)
    
    monitor['status'] = 'standby'
    monitor['last_run'] = monitor['start_time']
    if 'start_time' in monitor:
        del monitor['start_time']
    
    Terminal[monitor['Terminal_ID']].stop()
    add_record('stop', name, port, 'standby')
    
    return {
        'success': True, 
        'message': '监控程序已停止', 
        'monitor': monitor
    }

@app.post("/api/monitor/delete")
async def delete_monitor(name: str = Form(...), port: int = Form(...)):
    if name == None or port == None:
        return JSONResponse({
            'success': False, 
            'message': '端口号和名称不能为空'
        }, status_code=400)
    
    delete_monitor = None
    index_to_delete = -1
    
    for i in range(len(monitors)):
        if monitors[i]['port'] == port and monitors[i]['name'] == name:
            delete_monitor = monitors[i]
            index_to_delete = i
            break
    
    if delete_monitor is None:
        return JSONResponse({
            'success': False, 
            'message': '监控程序不存在'
        }, status_code=404)
    
    Terminal[delete_monitor['Terminal_ID']].stop()
    add_record('delete', name, port, delete_monitor['status'])
    del monitors[index_to_delete]
    
    if port in task:
        del task[port]
    
    return {
        'success': True, 
        'message': '监控程序已删除', 
        'remaining': len(monitors)
    }

@app.post("/api/monitor/add")
async def add_monitor(name: str = Form(...), port: int = Form(...), description: str = Form("")):
    if name == None or port == None:
        return JSONResponse({
            'success': False, 
            'message': '监控名称和端口号不能为空'
        }, status_code=400)
    
    if port < 0 or port > 65535:
        return JSONResponse({
            'success': False, 
            'message': '端口号必须在1-65535之间'
        }, status_code=400)
    
    for monitor in monitors:
        if monitor['port'] == port:
            return JSONResponse({
                'success': False, 
                'message': f'端口号 {port} 已被使用'
            }, status_code=400)
        if monitor['name'] == name:
            return JSONResponse({
                'success': False, 
                'message': f'监控名称 "{name}" 已存在'
            }, status_code=400)
    
    new_monitor = {
        'name': name,
        'port': port,
        'status': 'standby',
        'last_run': datetime.now().isoformat(),
        'description': description,
        'Terminal_ID': get_mex(),
        'create_time': datetime.now().isoformat(),
        'init': False
    }

    monitors.append(new_monitor)
    task[port] = executor.submit(
        make_new_recognizer,
        new_monitor["Terminal_ID"], 
        name, 
        port,
    )
    
    print(f"新监控 {name} 已添加，初始化中... \n Terminal_ID 为 {monitors[-1]['Terminal_ID']}")
    add_record('add', name, port, 'standby')

    return {
        'success': True, 
        'message': '监控程序已添加', 
        'monitor': new_monitor, 
        'total': len(monitors)
    }

@app.post("/api/monitor/all/start")
async def start_all_monitors():
    count = 0
    
    for monitor in monitors:
        if monitor['status'] == 'standby':
            monitor['status'] = 'running'
            monitor['start_time'] = datetime.now().isoformat()
            if 'last_run' in monitor:
                del monitor['last_run']
            Terminal[monitor["Terminal_ID"]].start()
            count += 1
            add_record('start', monitor['name'], monitor['port'], 'running')
    
    return {
        'success': True, 
        'message': f'所有监控程序已激活', 
        'count': count
    }

@app.post("/api/monitor/all/stop")
async def stop_all_monitors():
    count = 0
    for monitor in monitors:
        if monitor['status'] == 'running':
            monitor['status'] = 'standby'
            monitor['last_run'] = monitor['start_time']
            if 'start_time' in monitor:
                del monitor['start_time']
            Terminal[monitor["Terminal_ID"]].stop()
            count += 1
            add_record('stop', monitor['name'], monitor['port'], 'standby')

    return {
        'success': True, 
        'message': f'所有监控程序已停止', 
        'count': count
    }

monitors = load_data()
for i in range(len(monitors)):
    monitors[i]['Terminal_ID'] = i
    monitors[i]['init'] = False
    monitors[i]['status'] = 'standby'
    monitors[i]['last_run'] = datetime.now().isoformat()
    monitors[i]['create_time'] = datetime.now().isoformat()
    task[monitors[i]['port']] = executor.submit(
        make_new_recognizer,
        monitors[i]["Terminal_ID"], 
        monitors[i]['name'], 
        monitors[i]['port']
    )

if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=8080)