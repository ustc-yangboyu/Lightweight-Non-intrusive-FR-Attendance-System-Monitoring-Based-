# data/Face_data/ — 人脸原图目录（不入库）

本目录用于存放每位学生的人脸采集照片，被 `.gitignore` 排除。

## 目录结构

```
data/Face_data/
├── <学号A>/
│   ├── photo_001.jpg
│   ├── photo_002.jpg
│   └── ...
├── <学号B>/
│   ├── photo_001.jpg
│   └── ...
└── ...
```

- 每个学生一个独立子目录，目录名 = 学号（与 `data/stu_data.json` 的 key 一致）
- 子目录内放 1~N 张该学生的清晰正脸图，建议 ≥160×160 像素
- 支持 JPG / PNG，文件名任意

## 如何从这些图片生成 `data/face_data.json`

```bash
cd Demo_of_Face
python SaveFace.py
```

脚本会：
1. 调用 `MTCNN` 对每张图做人脸检测并对齐
2. 用 `InceptionResnetV1 (VGGFace2 权重)` 提取 512 维特征向量
3. 把 `{学号: [512 维向量]}` 写入 `../data/face_data.json`

> ⚠️ **隐私警告**：人脸图片属于 GDPR / 个人信息保护法定义下的"生物识别信息"，
> 采集前必须获得学生书面同意，使用结束后请按约定周期销毁。
