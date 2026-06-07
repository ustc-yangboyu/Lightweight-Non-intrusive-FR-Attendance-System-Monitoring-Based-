from facenet_pytorch import MTCNN, InceptionResnetV1
from torch.utils.data import DataLoader
from torchvision import datasets
from pathlib import Path
import torch
import json
import os

class SaveFace:
    def __init__(self, face_path, save_path, local_pt_path = './params/20180402-114759-vggface2.pt'):
        self.face_path = face_path
        self.save_path = save_path
        self.device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
        self.model = InceptionResnetV1(pretrained = None, classify = True, num_classes = 8631)
        state_dict = torch.load(local_pt_path, map_location = self.device)
        self.model.load_state_dict(state_dict)
        self.model.logits = torch.nn.Identity()
        self.model = self.model.to(self.device)
        self.model.eval()

    def ExtractFace(self):
        workers = 0 if os.name == 'nt' else 4

        device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
        print('在该设备上运行: {}'.format(device))

        mtcnn = MTCNN(
            image_size = 160, 
            margin = 0, 
            min_face_size = 20,
            thresholds = [0.6, 0.7, 0.7], 
            factor = 0.709, 
            post_process = True,
            device = device, 
            select_largest = True,
        )

        def collate_fn(x):
            return x[0]

        dataset = datasets.ImageFolder(self.face_path)
        dataset.idx_to_class = {i:c for c, i in dataset.class_to_idx.items()}
        loader = DataLoader(dataset, collate_fn = collate_fn, num_workers = workers)

        aligned, names, err_face = [], [], []
        for x, y in loader:
            x_aligned, prob = mtcnn(x, return_prob = True)
            if prob < 0.9:
                err_face.append(dataset.idx_to_class[y])
                continue
            aligned.append(x_aligned)
            names.append(dataset.idx_to_class[y])

        aligned = torch.stack(aligned).to(device).to(torch.float32)
        face_datas = {}
        for i in range(len(names)):
            feature = self.model(aligned[i].unsqueeze(0)).squeeze(0).detach().cpu().tolist()
            face_datas[names[i]] = feature

        with open(self.save_path / "face_data.json", "w", encoding = "utf-8") as f:
            json.dump(face_datas, f, ensure_ascii = False, indent = 2)
        
        print("保存人脸特征数据成功！")

if __name__ == '__main__':
    script_path = Path(__file__).resolve()
    parent_dir = script_path.parent.parent
    face_path = parent_dir / "data"  / "Face_data"
    save_path = parent_dir / "data"
    save_face = SaveFace(face_path = face_path, save_path = save_path)
    save_face.ExtractFace()