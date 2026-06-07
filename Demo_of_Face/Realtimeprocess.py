from Demo_of_Face.Ultra_Light_Fast.Ultra_Light_Fast import UltraFaceDetector
from Demo_of_Face.FaceNet_VGG2.FaceNet_VGG2 import FaceRecognizer
from Demo_of_Face.utils.Monitor_memory import monitor_memory
from Demo_of_Face.CenterFace.CenterFace import AlignFace
from Demo_of_Face.utils.Compare import Compare
from Database import SQLiteUtils
from PIL import Image, ImageDraw
from datetime import datetime
from pathlib import Path
import numpy as np
import threading
import socket
import torch
import queue
import json
import time
import cv2

class FaceRecognitionSystem:
    def __init__(self, monitor_name = None, camera_index = 0, queue_size = 3):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.monitor_name = monitor_name
        self.camera_index = camera_index
        self.queue_size = queue_size
        self._init_finished = False
        script_path = Path(__file__).resolve()
        parent_dir = script_path.parent.parent
        with open(parent_dir / 'data' / 'Monitor_Classroom.json', 'r', encoding='utf-8') as f:
            self.classroom_data = json.load(f)
        self.ClassroomID = self.classroom_data[str(self.camera_index)]
        self._init_models()
        self.stopped = False
        self._init_queues()
        self._init_threads()

        self.SERVER_HOST = '127.0.0.1'
        self.SERVER_PORT = 8888
        self.socket_timeout = 5
        self.s = None
        self.socket_connected = False
    
    def get_face_feature(self):
        Now_time = datetime.now().isoformat()
        DataBase = SQLiteUtils()
        stu = DataBase.get_current_course_students(self.ClassroomID, Now_time)
        face_feature = {}
        for stu_id in stu:
            face_feature[stu_id] = DataBase.get_face_feature(stu_id)
        return face_feature

    def _init_models(self):
        threading.Thread(target = monitor_memory, args = (10240,), daemon = True).start()
        self.model_recognize = FaceRecognizer.create_recognizer(model_params_path = "Demo_of_Face/params/20180402-114759-vggface2_onnx.onnx")
        self.model_detect = UltraFaceDetector(model_path = "Demo_of_Face/params/version-RFB-640.onnx")
        self.model_align = AlignFace(centerface_model_path = "Demo_of_Face/params/centerface.onnx")
        self.cmp = Compare(self.get_face_feature())
        self._init_finished = True

    def _init_queues(self):
        self.input_queue = queue.Queue(maxsize = self.queue_size)
        self.detected_queue = queue.Queue(maxsize = self.queue_size)
        self.output_queue = queue.Queue(maxsize = self.queue_size)
        self.show_queue = queue.Queue(maxsize = self.queue_size)
        self.socket_queue = queue.Queue(maxsize = 10)
    
    def _init_threads(self):
        self.face_data_thread = threading.Thread(target = self._face_data_update)
        self.capture_thread = threading.Thread(target = self._capture_frames)
        self.detected_thread = threading.Thread(target = self._detect_frames)
        self.recognize_thread = threading.Thread(target = self._recognize_frames)
        self.output_thread = threading.Thread(target = self._output_frames)
        self.show_thread = threading.Thread(target = self._show_frames)
        self.socket_thread = threading.Thread(target = self._socket_communication)

    def _face_data_update(self):
        while not self.stopped:
            try:
                self.cmp = Compare(self.get_face_feature())
                time.sleep(120)
            except Exception as e:
                print(f"人脸数据更新线程异常: {e}")
    
    def _detect(self, frame):
        return self.model_detect.detect(frame, return_cropped = True)
    
    def _recognize(self, frame):
        with torch.no_grad():
            result = self.model_recognize.recognize(frame)
        return self.cmp.compare(result)
    
    def _create_socket_connection(self):
        try:
            self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.s.settimeout(self.socket_timeout)
            self.s.connect((self.SERVER_HOST, self.SERVER_PORT))
            self.socket_connected = True
            print(f"成功连接到服务器 {self.SERVER_HOST}:{self.SERVER_PORT}")
            return True
        except socket.timeout:
            print(f"连接服务器超时（{self.socket_timeout}秒）")
        except ConnectionRefusedError:
            print(f"连接被拒绝，请确保服务器 {self.SERVER_HOST}:{self.SERVER_PORT} 已启动")
        except Exception as e:
            print(f"创建socket连接失败：{type(e).__name__}: {e}")
        return False
    
    def _socket_communication(self):
        while not self.stopped and not self.socket_connected:
            if self._create_socket_connection():
                break
            print("重试连接...")
            time.sleep(3)
        
        while not self.stopped and self.socket_connected:
            try:
                if not self.socket_queue.empty():
                    message = self.socket_queue.get()
                    try:
                        json_data = json.dumps(message)
                        self.s.sendall(json_data.encode('utf-8'))
                        print(f"已发送数据: {json_data}")
                        
                        self.s.settimeout(1)
                        try:
                            response = self.s.recv(4096)
                            if response:
                                response_data = json.loads(response.decode('utf-8'))
                                print(f"服务器响应: {response_data}")
                            else:
                                print("服务器关闭了连接")
                                self.socket_connected = False
                        except socket.timeout:
                            print("发送成功，但未收到响应（超时）")
                        except json.JSONDecodeError:
                            print(f"收到无效的JSON响应: {response}")
                        
                    except Exception as e:
                        print(f"发送消息时出错: {e}")
                        self.socket_connected = False
                
                self.s.settimeout(0.1)
                try:
                    data = self.s.recv(4096)
                    if data:
                        try:
                            received_data = json.loads(data.decode('utf-8'))
                            print(f"收到服务器主动发送的数据: {received_data}")
                        except json.JSONDecodeError:
                            print(f"收到无效的JSON数据: {data}")
                except socket.timeout:
                    pass
                except Exception as e:
                    print(f"接收数据时出错: {e}")
                    self.socket_connected = False
                
                time.sleep(0.001)
                
            except Exception as e:
                print(f"Socket通信线程异常: {e}")
                self.socket_connected = False
    
        if self.s:
            try:
                self.s.close()
                print("Socket连接已关闭")
            except Exception as e:
                print(f"关闭socket时出错: {e}")
        self.s = None
        self.socket_connected = False
    
    def _capture_frames(self):
        cap = cv2.VideoCapture(self.camera_index)
        
        while not self.stopped:
            ret, frame = cap.read()
            if not ret:
                self.stop()
                break

            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            if not self.input_queue.full():
                self.input_queue.put(frame)
            else:
                self.input_queue.get()
                self.input_queue.put(frame)
            
            if not self.show_queue.full():
                self.show_queue.put(frame)
            else:
                self.show_queue.get()
                self.show_queue.put(frame)
            
            time.sleep(0.0001)

        cap.release()
    
    def _detect_frames(self):
        while not self.stopped:
            if not self.input_queue.empty():
                frame = self.input_queue.get()
                
                detected_faces = self._detect(frame)
                aligned_faces = []
                
                for face in detected_faces:
                    aligned = self.model_align.align_face(face)
                    if aligned is not None:
                        aligned_faces.append(aligned)
                
                if not self.detected_queue.full():
                    self.detected_queue.put(aligned_faces)
                else:
                    self.detected_queue.get()
                    self.detected_queue.put(aligned_faces)
            
            time.sleep(0.0001)
    
    def _recognize_frames(self):
        while not self.stopped:
            if not self.detected_queue.empty():
                faces = self.detected_queue.get()
                
                if len(faces) == 0:
                    continue
                
                start_time = time.time()
                result = self._recognize(faces)
                end_time = time.time()
                
                print(f"识别耗时：{end_time - start_time:.3f}s")
                
                if result is not None:
                    if not self.output_queue.full():
                        self.output_queue.put(result)
                    else:
                        self.output_queue.get()
                        self.output_queue.put(result)
            
            time.sleep(0.0001)
    
    def _output_frames(self):
        while not self.stopped:
            if not self.output_queue.empty():
                result = self.output_queue.get()
                print(f"识别到：{result}")
                
                try:
                    send_data = {}
                    valid_names = []
                    for ID in result:
                        if ID is not None:
                            send_data[ID] = {
                                "ID": ID,
                                "MonitorID": self.camera_index,
                                "Time": datetime.now().isoformat()
                            }
                            valid_names.append(ID)
                    
                    if valid_names and not self.socket_queue.full():
                        self.socket_queue.put(send_data)
                        
                except Exception as e:
                    print(f"准备发送数据时出错：{e}")
                
            time.sleep(0.001)
    
    def _show_frames(self):
        while not self.stopped:
            if not self.show_queue.empty():
                frame = self.show_queue.get()
                frame_pil = Image.fromarray(frame)
                draw = ImageDraw.Draw(frame_pil)
                boxes = self.model_detect.detect(frame, return_cropped=False)
                for box in boxes:
                    draw.rectangle(box[0:4], outline=(255, 0, 0), width=6)
                frame_draw = cv2.cvtColor(np.array(frame_pil), cv2.COLOR_RGB2BGR)
                cv2.imshow("Realtime Video", frame_draw)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    self.stop()
            time.sleep(0.001)
    
    def start(self):
        while not self._init_finished:
            time.sleep(0.0001)
        
        self.stopped = False
        self._init_threads()
        self.face_data_thread.start()
        self.capture_thread.start()
        self.detected_thread.start()
        self.recognize_thread.start()
        self.output_thread.start()
        self.show_thread.start()
        self.socket_thread.start()
        
        print("人脸识别系统已启动")
        return self
    
    def stop(self):
        if self.stopped:
            return
            
        print("正在停止人脸识别系统...")
        self.stopped = True
        
        if self.face_data_thread.is_alive():
            self.face_data_thread.join(timeout = 1)
        if self.capture_thread.is_alive():
            self.capture_thread.join(timeout = 1)
        if self.detected_thread.is_alive():
            self.detected_thread.join(timeout = 1)
        if self.recognize_thread.is_alive():
            self.recognize_thread.join(timeout = 1)
        if self.output_thread.is_alive():
            self.output_thread.join(timeout = 1)
        if self.show_thread.is_alive():
            self.show_thread.join(timeout = 1)
        if self.socket_thread.is_alive():
            self.socket_thread.join(timeout = 1)
        
        if self.socket_connected and self.s:
            try:
                self.s.shutdown(socket.SHUT_WR)
                time.sleep(0.1)
            except Exception as e:
                print(f"关闭写端失败：{e}")
        
        if self.s:
            try:
                self.s.close()
            except:
                pass
        
        cv2.destroyAllWindows()
        print("人脸识别系统已停止")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='人脸识别系统')
    parser.add_argument("--camera_index", type=int, default=0, help="摄像头索引")
    parser.add_argument("--monitor_name", type=str, default=None, help="监控器名称")
    parser.add_argument("--queue_size", type=int, default=3, help="队列大小")
    parser.add_argument("--server_host", type=str, default='127.0.0.1', help="服务器主机地址")
    parser.add_argument("--server_port", type=int, default=8888, help="服务器端口")
    
    args = parser.parse_args()
    
    print("程序已启动，按Ctrl+C或在窗口中按'q'键退出")
    
    face_system = FaceRecognitionSystem(
        monitor_name=args.monitor_name,
        camera_index=args.camera_index,
        queue_size=args.queue_size
    )
    
    face_system.SERVER_HOST = args.server_host
    face_system.SERVER_PORT = args.server_port
    
    print(f"人脸识别系统配置：")
    print(f"  摄像头索引: {face_system.camera_index}")
    print(f"  监控器名称: {face_system.monitor_name}")
    print(f"  服务器地址: {face_system.SERVER_HOST}:{face_system.SERVER_PORT}")
    print(f"  设备: {face_system.device}")
    
    try:
        face_system.start()
        
        while not face_system.stopped:
            time.sleep(1)
    
    except KeyboardInterrupt:
        print("\n正在停止程序...")
        face_system.stop()
        print("程序已停止")
    
    except Exception as e:
        print(f"程序异常：{e}")
        import traceback
        traceback.print_exc()
        face_system.stop()
