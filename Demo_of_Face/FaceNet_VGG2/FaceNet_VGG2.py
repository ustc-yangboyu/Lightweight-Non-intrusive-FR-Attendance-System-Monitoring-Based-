from facenet_pytorch import InceptionResnetV1
import torch.nn.functional as F
import pycuda.driver as cuda
import onnxruntime as ort
import tensorrt as trt
import torch.nn as nn
import numpy as np
import torch
import os

sess_options = ort.SessionOptions()
sess_options.log_severity_level = 3

def _prepare_input(input_data):
    if isinstance(input_data, list):
        input_tensor = torch.tensor(input_data).float()
    elif isinstance(input_data, np.ndarray):
        input_tensor = torch.from_numpy(input_data).float()
    elif torch.is_tensor(input_data):
        input_tensor = input_data.float()
    else:
        raise TypeError(f"不支持的输入类型: {type(input_data)}")
    input_tensor = (input_tensor - 127.5) / 255.0
    input_tensor = input_tensor.permute(0, 3, 1, 2)
    return input_tensor

class ONNXFaceRecognizer:
    def __init__(self, model_params_path):
        self.device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
        self.session = ort.InferenceSession(model_params_path, providers = ['CUDAExecutionProvider', 'CPUExecutionProvider'], sess_options = sess_options)

    def recognize(self, input_data):
        with torch.no_grad():
            input_tensor = _prepare_input(input_data)
            input_name = self.session.get_inputs()[0].name
            output_name = self.session.get_outputs()[0].name
            try:
                input_dict = {input_name: input_tensor.cuda().numpy()}
            except:
                input_dict = {input_name: input_tensor.cpu().numpy()}

            outputs = self.session.run([output_name], input_dict)
            features = torch.tensor(outputs[0])
            return F.normalize(features, p = 2, dim = 1)

class FaceRecognizer:
    @staticmethod
    def create_recognizer(model_params_path): 
        if not os.path.exists(model_params_path):
            raise FileNotFoundError(f"模型文件不存在: {model_params_path}")
        return ONNXFaceRecognizer(model_params_path)