from Demo_of_Face.Realtimeprocess import FaceRecognitionSystem
from flask import request, render_template, jsonify, Flask
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import atexit
import signal
import json
import time
import copy
import sys

MONITORS_FILE = 'data/monitors.json'
RECORDS_FILE = 'data/records.json'

app = Flask(__name__)
monitors = []
Terminal = {}
task = {}

executor = ThreadPoolExecutor(max_workers = 200)
@atexit.register
def shutdown_executor():
    print("正在关闭线程池...")
    executor.shutdown(wait = True)
    print("线程池已关闭")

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
        tag[m['Terminal_ID']] = True
    for i in range(len(monitors)):
        if tag[i] == False:
            mex = i
            break
    return mex

def save_data(monitors):
    for monitor in monitors:
        if 'Terminal_ID' in monitor:
            del monitor['Terminal_ID']
    try:
        with open(MONITORS_FILE, 'w', encoding = 'utf-8') as f:
            json.dump(monitors, f, indent = 2)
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
        with open(RECORDS_FILE, 'r', encoding = 'utf-8') as f:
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
        
        with open(RECORDS_FILE, 'w', encoding = 'utf-8') as f:
            json.dump(records, f, indent = 2)
        print("\n操作记录已成功保存到 records.json")
    except Exception as e:
        print(f"\n保存操作记录时出错: {e}")

def load_data():
    try:
        with open(MONITORS_FILE, 'r', encoding = 'utf-8') as f:
            monitors = json.load(f)
        print("\n数据已成功加载到 monitors.json")
        
        if not isinstance(monitors, list):
            print(f"警告: monitors.json 中存储的不是列表，而是 {type(monitors).__name__}")
            return []
            
        return monitors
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

@app.route('/')
def index():
    return render_template('monitor_control_panel.html')

@app.route('/record')
def record():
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
    
    return render_template('record.html', records = records, stats = stats, monitor_status = monitor_status)

@app.route('/api/monitor/list', methods=['GET'])
def list_monitors():
    running_count = sum(1 for monitor in monitors if monitor['status'] == 'running')
    standby_count = sum(1 for monitor in monitors if monitor['status'] == 'standby')
    
    return jsonify({'success': True, 'running_count': running_count, 'standby_count': standby_count, 'monitors': monitors})

@app.route('/api/monitor/start', methods = ['POST'])
def start_monitor():
    port = int(request.form.get('port'))
    name = request.form.get('name')
    
    if port == None or name == None:
        return jsonify({'success': False, 'message': '端口号和名称不能为空'})
    
    monitor = None
    for m in monitors:
        if m['port'] == port and m['name'] == name:
            monitor = m
            break
    
    if not monitor:
        return jsonify({'success': False, 'message': '监控程序不存在'})
    if monitor['status'] == 'running':
        return jsonify({'success': False, 'message': '监控程序已经在运行中'})
    
    monitor['status'] = 'running'
    monitor['start_time'] = datetime.now().isoformat()
    if 'last_run' in monitor:
        del monitor['last_run']
    Terminal[monitor['Terminal_ID']].start()
    add_record('start', name, port, 'running')

    return jsonify({'success': True, 'message': '监控程序已激活', 'monitor': monitor})

@app.route('/api/monitor/stop', methods = ['POST'])
def stop_monitor():
    port = int(request.form.get('port'))
    name = request.form.get('name')
    
    if port == None or name == None:
        return jsonify({'success': False, 'message': '端口号和名称不能为空'})
    
    monitor = None
    
    for m in monitors:
        if m['port'] == port and m['name'] == name:
            monitor = m
            break
    
    if not monitor:
        return jsonify({'success': False, 'message': '监控程序不存在'})
    if monitor['status'] == 'standby':
        return jsonify({'success': False, 'message': '监控程序已经在待机中'})
    
    monitor['status'] = 'standby'
    monitor['last_run'] = monitor['start_time']
    if 'start_time' in monitor:
        del monitor['start_time']
    Terminal[monitor['Terminal_ID']].stop()
    add_record('stop', name, port, 'standby')

    return jsonify({'success': True, 'message': '监控程序已停止', 'monitor': monitor})

@app.route('/api/monitor/delete', methods=['POST'])
def delete_monitor():
    port = int(request.form.get('port'))
    name = request.form.get('name')
    
    if port == None or name == None:
        return jsonify({'success': False, 'message': '端口号和名称不能为空'})
    
    delete_monitor = None
    
    for i in range(len(monitors)):
        if monitors[i]['port'] == port and monitors[i]['name'] == name:
            delete_monitor = monitors[i]
            Terminal[monitors[i]['Terminal_ID']].stop()
            add_record('delete', name, port, monitors[i]['status'])
            del monitors[i]
            del task[port]
            break
    
    if delete_monitor is None:  
        return jsonify({'success': False, 'message': '监控程序不存在'})

    return jsonify({'success': True, 'message': '监控程序已删除', 'remaining': len(monitors)})

@app.route('/api/monitor/add', methods=['POST'])
def add_monitor():
    name = request.form.get('name')
    port = request.form.get('port')
    description = request.form.get('description', '')
    
    if not name or not port:
        return jsonify({'success': False, 'message': '监控名称和端口号不能为空'})
    
    try:
        port = int(port)
        if port < 0 or port > 65535:
            return jsonify({'success': False, 'message': '端口号必须在1-65535之间'})
    except ValueError:
        return jsonify({'success': False, 'message': '端口号必须是数字'})
    
    for monitor in monitors:
        if monitor['port'] == port:
            return jsonify({'success': False, 'message': f'端口号 {port} 已被使用'})
        if monitor['name'] == name:
            return jsonify({'success': False, 'message': f'监控名称 "{name}" 已存在'})
    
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

    return jsonify({'success': True, 'message': '监控程序已添加', 'monitor': new_monitor, 'total': len(monitors)})

@app.route('/api/monitor/all/start', methods=['POST'])
def start_all_monitors():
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
    
    return jsonify({'success': True, 'message': f'所有监控程序已激活', 'count': count})

@app.route('/api/monitor/all/stop', methods=['POST'])
def stop_all_monitors():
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

    return jsonify({'success': True, 'message': f'所有监控程序已停止', 'count': count})

if __name__ == '__main__':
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

    app.run(host = '127.0.0.1', port = '8080', debug = True)