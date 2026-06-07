from typing import Optional, Dict, Any
from Database import SQLiteUtils
from datetime import datetime
import threading
import socket
import json
import time

MINDIS = 1000

with open('data/Monitor_Classroom.json', 'r', encoding='utf-8') as f:
    MonitorID2ClassroomID = json.load(f)

with open('data/Classroom_location.json', 'r', encoding='utf-8') as f:
    Classroom_location = json.load(f)

def distance(X1, Y1, X2, Y2) -> float:
    return ((X1 - X2) ** 2 + (Y1 - Y2) ** 2) ** 0.5

def Check_Schedule(Schedule : Dict[str, Any], MonitorData):
    print(f"检查 {Schedule['Checkin_time']} 时间")
    print(f"监控数据: {MonitorData}")
    if Schedule is None:
        return False
    if Schedule['Checkin_time'] is not None:
        return False
    if Schedule['Classroom'] != MonitorID2ClassroomID[str(MonitorData['MonitorID'])]:
        return False
    return True
    
checked_clients = {}
checked_clients_lock = threading.Lock()

def send_response(client_socket: socket.socket, response_data: Dict[str, Any]) -> bool:
    try:
        if client_socket.fileno() == -1:
            print("socket已关闭")
            return False
            
        json_response = json.dumps(response_data)
        client_socket.sendall((json_response + '\n').encode('utf-8'))
        print(f"已发送响应: {json_response}")
        return True
    except Exception as e:
        print(f"发送响应失败: {e}")
        return False

class JSONSocketServer_of_Clients:
    def __init__(self, host: str = '0.0.0.0', port: int = 8889, buffer_size: int = 4096, MAX_CONNECTIONS: int = 50):
        self.MAX_CONNECTIONS = MAX_CONNECTIONS
        self.host = host
        self.port = port
        self.buffer_size = buffer_size
        self.server_socket = None
        self.is_running = False
        self.thread: Optional[threading.Thread] = None
        self.client_thread = {}
        self.clean = threading.Thread(target = self._clean_checked_clients)

    def _clean_checked_clients(self) -> None:
        while self.is_running:
            time.sleep(10)
            cleanIDs = []
            print(f"当前的checked_clients: {checked_clients}")
            for user_id in checked_clients.keys():
                client_info = checked_clients[user_id]
                try:
                    if client_info['client_socket'].fileno() == -1:
                        cleanIDs.append(user_id)
                except:
                    cleanIDs.append(user_id)

            print(f"即将清理的用户: {cleanIDs}")
            for user_id in cleanIDs:
                print(f"清理已断开连接的用户: {user_id}")
                del checked_clients[user_id]

    def start(self) -> None:
        if self.is_running:
            print("服务器已经在运行中")
            return
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(self.MAX_CONNECTIONS)
            self.is_running = True
            print(f"JSON Socket服务器已启动，监听 {self.host}:{self.port}")
            self.thread = threading.Thread(target = self._accept_connections)
            self.thread.start()
            self.clean.start()
            
        except Exception as e:
            print(f"启动服务器失败: {e}")
            self.stop()

    def _accept_connections(self) -> None:
        while self.is_running and self.server_socket:
            try:
                client_socket, client_address = self.server_socket.accept()
                print(f"新连接来自: {client_address}")
                self.client_thread[client_address] = threading.Thread(
                    target = self._handle_client, 
                    args = (client_socket, client_address)
                )
                self.client_thread[client_address].start()
                print(f"client_thread数量: {len(self.client_thread)}")

            except Exception as e:
                if self.is_running:
                    print(f"接受连接时发生错误: {e}")
                break

    def _handle_client(self, client_socket: socket.socket, client_address: tuple) -> None:
        DataBase = SQLiteUtils()
        current_user_id = None
        try:
            while self.is_running:
                data = client_socket.recv(self.buffer_size)
                print(f"当前用户: {checked_clients}")
                if not data:
                    print(f"客户端 {client_address} 断开连接")
                    break
                try:
                    json_data = json.loads(data.decode('utf-8'))
                    print(f"收到来自 {client_address} 的JSON数据: {json_data}")

                    if json_data['type'] == 'login':
                        ID = json_data['ID']
                        Password_MD5, Password_len = DataBase.get_password_info(ID)
                        if Password_MD5 is None:
                            print(f"用户 {ID} 不存在")
                            response_data = {'type' : 'login_failed', 'reason': '用户不存在'}
                            send_response(client_socket, response_data)
                            
                        elif ID in checked_clients:
                            print(f"用户 {ID} 已登录")
                            response_data = {'type' : 'login_failed', 'reason': '用户已登录'}
                            send_response(client_socket, response_data)
                        
                        elif json_data['Password_MD5'] == Password_MD5 and json_data['Password_len'] == Password_len:
                            print(f"用户 {ID} 登录成功")
                            response_data = {'type' : 'login_success'}
                            send_response(client_socket, response_data)
                            checked_clients[ID] = {
                                'client_socket' : client_socket,
                                'client_address' : client_address,
                                'last_active' : time.time()
                            }
                            DataBase.update_course_checkin(ID, datetime.now().isoformat(), None)
                            print(f"当前的checked_clients: {checked_clients}")
                            current_user_id = ID
                            
                        else:
                            print(f"用户 {ID} 登录失败")
                            response_data = {'type' : 'login_failed', 'reason': '密码错误'}
                            send_response(client_socket, response_data)
                        
                        print(f"当前的checked_clients: {checked_clients}")

                    elif json_data['type'] == 'confirm':
                        ID = json_data['ID']
                        if ID not in checked_clients:
                            print(f"用户 {ID} 未登录")
                            print(checked_clients)
                            response_data = {'type' : 'confirm_failed', 'reason': '用户未登录'}
                            send_response(client_socket, response_data)
                            continue
                        
                        Now = datetime.now().isoformat()
                        Schdule = DataBase.get_course_info(ID, Now)
                        print(f"用户 {ID} 确认签到")
                        
                        if Schdule and Schdule['Checkin_time'] == 'Waiting for check-in' and \
                            distance(
                                Classroom_location[Schdule['Classroom']]['X'],
                                Classroom_location[Schdule['Classroom']]['Y'],
                                json_data['Location']['X'],
                                json_data['Location']['Y']
                            ) < MINDIS:
                            DataBase.update_course_checkin(ID, Now, Now)
                            response_data = {'type' : 'confirm_success'}
                            print(f"用户 {ID} 签到成功")
                            send_response(checked_clients[ID]['client_socket'], response_data)
                        else:
                            print(f"用户 {ID} 签到失败")
                            response_data = {'type' : 'confirm_failed', 'reason': '条件不满足'}
                            DataBase.update_course_checkin(ID, Now, None)
                            send_response(checked_clients[ID]['client_socket'], response_data)

                    elif json_data['type'] == 'request':
                        ID = json_data['ID']
                        if ID not in checked_clients:
                            print(f"用户 {ID} 未登录")
                            response_data = {'type' : 'request_failed', 'reason': '用户未登录'}
                            send_response(client_socket, response_data)
                            continue
                        
                        Now = datetime.now().isoformat()
                        info = DataBase.get_today_courses(ID, Now)
                        response_data = {'type' : 'info', 'info' : info}
                        send_response(checked_clients[ID]['client_socket'], response_data)

                    elif json_data['type'] == 'logout':
                        ID = json_data['ID']
                        if ID in checked_clients:
                            response_data = {'type' : 'logout_success'}
                            send_response(checked_clients[ID]['client_socket'], response_data)
                            DataBase.update_course_checkin(ID, Now, None)
                            del checked_clients[ID]
                            current_user_id = None
                        return
                    
                    print(f"当前的checked_clients: {checked_clients}")

                except json.JSONDecodeError as e:
                    print(f"JSON解析错误: {e}")
                    error_response = json.dumps({"error": "Invalid JSON format"})
                    client_socket.sendall(error_response.encode('utf-8'))
                    
                except Exception as e:
                    print(f"处理客户端数据时发生错误: {e}")
                    
        except Exception as e:
            print(f"客户端 {client_address} 连接错误: {e}")
            
        finally:
            try:
                if current_user_id and current_user_id in checked_clients:
                    if current_user_id in checked_clients:
                        del checked_clients[current_user_id]
                
                client_socket.close()
                print(f"客户端 {client_address} 连接已关闭")
                
                if client_address in self.client_thread:
                    del self.client_thread[client_address]
                    
            except Exception as e:
                print(f"关闭客户端连接时发生错误: {e}")

    def stop(self) -> None:
        if not self.is_running:
            return
        self.is_running = False
        if self.server_socket:
            try:
                self.server_socket.close()
                print("服务器socket已关闭")
            except Exception as e:
                print(f"关闭服务器socket时发生错误: {e}")
        
        if self.thread and self.thread.is_alive():
            self.thread.join()
            print("服务器线程已结束")
            
        if self.clean and self.clean.is_alive():
            self.clean.join()
            print("清理线程已结束")
        
        print("JSON Socket服务器已停止")

class JSONSocketServer_of_Monitors:

    def __init__(self, host: str = '127.0.0.1', port: int = 8888, buffer_size: int = 4096, MAX_CONNECTIONS: int = 50):
        self.MAX_CONNECTIONS = MAX_CONNECTIONS
        self.host = host
        self.port = port
        self.buffer_size = buffer_size
        self.server_socket = None
        self.is_running = False
        self.thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self.is_running:
            print("服务器已经在运行中")
            return

        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(self.MAX_CONNECTIONS)
            self.is_running = True
            print(f"JSON Socket服务器已启动，监听 {self.host}:{self.port}")
            self.thread = threading.Thread(target = self._accept_connections)
            self.thread.start()
            
        except Exception as e:
            print(f"启动服务器失败: {e}")
            self.stop()

    def _accept_connections(self) -> None:
        while self.is_running and self.server_socket:
            try:
                client_socket, client_address = self.server_socket.accept()
                print(f"新连接来自: {client_address}")
                client_thread = threading.Thread(target = self._handle_client, args = (client_socket, client_address))
                client_thread.start()
                
            except Exception as e:
                if self.is_running:
                    print(f"接受连接时发生错误: {e}")
                break

    def _handle_client(self, client_socket: socket.socket, client_address: tuple) -> None:
        DataBase = SQLiteUtils()
        try:
            while self.is_running:
                data = client_socket.recv(self.buffer_size)
                if not data:
                    print(f"客户端 {client_address} 断开连接")
                    break

                try:
                    json_data = json.loads(data.decode('utf-8'))
                    print(f"收到来自 {client_address} 的JSON数据: {json_data}")
                    
                    for ID in json_data.keys():
                        client_data = json_data[ID]
                        if ID not in checked_clients:
                            print(f"用户 {ID} 未登录")
                            continue
                        
                        Now = client_data['Time']
                        Schedule = DataBase.get_course_info(ID, Now)
                        
                        if Schedule and Check_Schedule(Schedule, client_data):
                            response_data = {'type' : 'confirm'}
                            DataBase.update_course_checkin(ID, Now, "Waiting for check-in")
                            try:
                                if send_response(checked_clients[ID]['client_socket'], response_data):
                                    print(f"已向用户 {ID} 发送确认请求")
                                else:
                                    print(f"向用户 {ID} 发送确认请求失败，用户可能已断开连接")
                                    del checked_clients[ID]
                            except Exception as e:
                                print(f"发送确认失败: {e}")
                                del checked_clients[ID]
                        else:
                            print("无需确认")

                except json.JSONDecodeError as e:
                    print(f"JSON解析错误: {e}")
                    error_response = json.dumps({"error": "Invalid JSON format"})
                    client_socket.sendall(error_response.encode('utf-8'))
                    
                except Exception as e:
                    print(f"处理客户端数据时发生错误: {e}")
                    
        except Exception as e:
            print(f"客户端 {client_address} 连接错误: {e}")
            
        finally:
            try:
                client_socket.close()
                print(f"客户端 {client_address} 连接已关闭")
            except Exception as e:
                print(f"关闭客户端连接时发生错误: {e}")

    def stop(self) -> None:
        if not self.is_running:
            return
        self.is_running = False
        if self.server_socket:
            try:
                self.server_socket.close()
                print("服务器socket已关闭")
            except Exception as e:
                print(f"关闭服务器socket时发生错误: {e}")
        
        if self.thread and self.thread.is_alive():
            self.thread.join()
            print("服务器线程已结束")
        
        print("JSON Socket服务器已停止")

if __name__ == '__main__':
    Server_of_Monitors = JSONSocketServer_of_Monitors(
        host = '127.0.0.1',
        port = 8888,
        buffer_size = 4096,
        MAX_CONNECTIONS = 50
    )

    Server_of_Clients = JSONSocketServer_of_Clients(
        host = '0.0.0.0',
        port = 8889,
        buffer_size = 4096,
        MAX_CONNECTIONS = 50
    )

    try:
        Server_of_Monitors.start()
        Server_of_Clients.start()
        
        while Server_of_Monitors.is_running and Server_of_Clients.is_running:
            time.sleep(1)
    
    except KeyboardInterrupt:
        print("\n正在停止程序...")
        Server_of_Monitors.stop()
        Server_of_Clients.stop()
        print("程序已停止")
    
    except Exception as e:
        print(f"程序异常：{e}")
        Server_of_Monitors.stop()
        Server_of_Clients.stop()