from typing import List, Tuple, Union
from PIL import Image, ImageDraw
from IPython import display
import onnxruntime as ort
import numpy as np
import time
import cv2
import os

sess_options = ort.SessionOptions()
sess_options.log_severity_level = 3

class UltraFaceDetector:
    def __init__(
        self, 
        model_path: str, 
        input_size: Tuple[int, int] = (640, 480),
        score_threshold: float = 0.7, 
        iou_threshold: float = 0.3
    ):
        self.input_size = input_size
        self.score_threshold = score_threshold
        self.iou_threshold = iou_threshold
        self.mean_vals = np.array([127, 127, 127], dtype=np.float32)
        self.norm_vals = np.array([1/128, 1/128, 1/128], dtype=np.float32)
        
        self.session = ort.InferenceSession(model_path, providers = ['CUDAExecutionProvider', 'CPUExecutionProvider'], sess_options = sess_options)
        self.input_name = self.session.get_inputs()[0].name
        
        self.priors = self._generate_priors()

    def _generate_priors(self) -> np.ndarray:
        strides = [8.0, 16.0, 32.0, 64.0]
        min_boxes = [
            [10.0, 16.0, 24.0],
            [32.0, 48.0],
            [64.0, 96.0],
            [128.0, 192.0, 256.0]
        ]
        featuremap_size = []
        for size in self.input_size:
            fm_item = [np.ceil(size / s) for s in strides]
            featuremap_size.append(fm_item)
        
        priors = []
        for index in range(4):
            scale_w = self.input_size[0] / strides[index]
            scale_h = self.input_size[1] / strides[index]
            for j in range(int(featuremap_size[1][index])):
                for i in range(int(featuremap_size[0][index])):
                    x_center = (i + 0.5) / scale_w
                    y_center = (j + 0.5) / scale_h
                    for k in min_boxes[index]:
                        w = k / self.input_size[0]
                        h = k / self.input_size[1]
                        priors.append([x_center, y_center, w, h])
        return np.array(priors, dtype=np.float32)

    def _preprocess(self, img: np.ndarray) -> np.ndarray:
        img_resized = cv2.resize(img, self.input_size)
        img_norm = (img_resized - self.mean_vals) * self.norm_vals
        img_transposed = np.transpose(img_norm, (2, 0, 1))
        return np.expand_dims(img_transposed, axis=0).astype(np.float32)

    def _postprocess(
        self, 
        scores: np.ndarray, 
        boxes: np.ndarray, 
        img_width: int, 
        img_height: int
    ) -> List[Tuple[float, float, float, float, float]]:
        center_variance = 0.1
        size_variance = 0.2
        decoded_boxes = []
        for i in range(len(self.priors)):
            score = scores[0, i, 1]  
            if score < self.score_threshold:
                continue
            prior = self.priors[i]
            x_center = boxes[0, i, 0] * center_variance * prior[2] + prior[0]
            y_center = boxes[0, i, 1] * center_variance * prior[3] + prior[1]
            w = np.exp(boxes[0, i, 2] * size_variance) * prior[2]
            h = np.exp(boxes[0, i, 3] * size_variance) * prior[3]
            
            x1 = (x_center - w/2) * img_width
            y1 = (y_center - h/2) * img_height
            x2 = (x_center + w/2) * img_width
            y2 = (y_center + h/2) * img_height
            
            x1 = np.clip(x1, 0, img_width)
            y1 = np.clip(y1, 0, img_height)
            x2 = np.clip(x2, 0, img_width)
            y2 = np.clip(y2, 0, img_height)
            
            decoded_boxes.append((x1, y1, x2, y2, score))
        
        return self._nms(decoded_boxes)

    def _nms(self, boxes: List[Tuple[float, float, float, float, float]]) -> List[Tuple[float, float, float, float, float]]:
        if not boxes:
            return []
        
        boxes.sort(key=lambda x: x[4], reverse=True)
        keep = []
        while boxes:
            current = boxes.pop(0)
            keep.append(current)
            boxes = [box for box in boxes if self._iou(current, box) < self.iou_threshold]
        return keep

    def _iou(self, box1: Tuple[float, float, float, float, float], 
             box2: Tuple[float, float, float, float, float]) -> float:
        x1, y1, x2, y2, _ = box1
        x1_, y1_, x2_, y2_, _ = box2
        inter_x1 = max(x1, x1_)
        inter_y1 = max(y1, y1_)
        inter_x2 = min(x2, x2_)
        inter_y2 = min(y2, y2_)
        
        inter_area = max(0, inter_x2 - inter_x1) * max(0, inter_y2 - inter_y1)
        area1 = (x2 - x1) * (y2 - y1)
        area2 = (x2_ - x1_) * (y2_ - y1_)
        return inter_area / (area1 + area2 - inter_area + 1e-6)

    def detect(self, img, img_size = 160, return_cropped: bool = False) -> Union[List[Tuple[float, float, float, float, float]], List[List[int]]]:
        img_height, img_width = img.shape[:2]
        input_tensor = self._preprocess(img)
        scores, boxes = self.session.run(None, {self.input_name: input_tensor})
        results = self._postprocess(scores, boxes, img_width, img_height)
        
        if return_cropped:
            cropped_faces = []
            for (x1, y1, x2, y2, _) in results:
                x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])
                cropped = img[y1:y2, x1:x2]
                if cropped.size > 0:
                    cropped = cv2.resize(cropped, (img_size, img_size))
                    cropped_faces.append(cropped)
            return cropped_faces
        else:
            return results