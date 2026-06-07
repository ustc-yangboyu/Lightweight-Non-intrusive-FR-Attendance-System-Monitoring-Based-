import torch.nn.functional as F
import torch
import json

class Compare:
    def __init__(self, face_feature, device="cuda", threshold = 0.6):
        self.device = device
        self.threshold = threshold
        self.features = []
        self.labels = []
        for key in face_feature.keys():
            feat = torch.tensor(face_feature[key], dtype=torch.float32)
            self.features.append(feat)
            self.labels.append(key)
        
        if self.features!= []:
            self.features = torch.stack(self.features).to(device)
        else:
            self.features = torch.tensor([], dtype=torch.float32).to(device)
        self.label_indices = {label: i for i, label in enumerate(self.labels)}

    def cos_sim(self, A, B, eps=1e-8):
        dot_product = torch.matmul(A, B.t())
        norm_A = torch.norm(A, p=2, dim=1, keepdim=True)
        norm_B = torch.norm(B, p=2, dim=1, keepdim=True)
        norm_product = torch.matmul(norm_A, norm_B.t())
        return dot_product / (norm_product + eps)

    def compare(self, face_feature):
        if self.features.shape[0] == 0:
            return []
        
        face_feature = face_feature.to(self.device)
        
        if face_feature.dim() == 1:
            face_feature = face_feature.unsqueeze(0)
        cos_sim = self.cos_sim(self.features, face_feature)

        max_sim, idx = cos_sim.max(dim = 0)
        results = [self.labels[i] if sim.item() >= self.threshold else None 
                  for i, sim in zip(idx.cpu().numpy(), max_sim)]
        
        return results
    
if __name__ == "__main__":
    face_feature = {
        "stu1": [0.1, 0.2, 0.3, 0.4],
        "stu2": [0.5, 0.6, 0.7, 0.8],
        "stu3": [0.9, 0.1, 0.2, 0.3],
        "stu4": [0.4, 0.5, 0.6, 0.7],
        "stu5": [0.8, 0.9, 0.1, 0.2],
    }
    cmp = Compare(face_feature)
        