### 项目说明
----------------------------------------


##### 快速启动
```bash
    cd lightweight-non-intrusive-fr-attendance-system
    pip install -r requirements.txt
```

##### 启动服务端Server
```bash
    python Server_of_Manager_Flask.py
```

##### 启动客户端Client
```bash
    python Server_of_Client.py
```

##### 重新写入数据库
```bash
    python Database.py
```

##### 重新生成人脸特征
```bash
    cd Demo_of_Face
    python SaveFace.py
```
注：服务器均为Ctrl+C关闭（非强制退出，有自动退出流程）

##### 项目目录结构
```
lightweight-non-intrusive-fr-attendance-system/
├── Database.py               - SQLite数据库操作工具类，处理学生、课程、人脸特征等数据
├── Server_of_Client.py       - 客户端服务器代码，包含服务器停止等功能实现
├── Server_of_Manager.py      - 管理员端Flask Web服务，处理监控增删改查及记录管理
├── Demo_of_Face/             - 人脸相关功能实现目录
│   ├── Realtimeprocess.py    - 实时人脸检测与识别系统主逻辑
│   ├── CenterFace/           - 人脸对齐相关实现
│   │   └── CenterFace.py     - 包含人脸对齐和非极大值抑制（NMS）等功能
│   ├── Ultra_Light_Fast/     - 轻量级人脸检测实现
│   │   └── Ultra_Light_Fast.py  - 包含人脸检测后处理（解码、NMS）等功能
│   ├── FaceNet_VGG2/         - 人脸识别模型实现
│   │   └── FaceNet_VGG2.py   - FaceNet模型加载与识别功能
│   ├── utils/                - 工具函数目录
│   │   ├── Monitor_memory.py - 内存监控工具
│   │   └── Compare.py        - 人脸特征比对工具
│   └── params/               - 模型参数文件目录（存放.onnx等模型文件）
│       ├── 20180402-114759-vggface2_onnx.onnx
│       ├── 20180402-114759-vggface2.pt
│       ├── version-RFB-640.onnx
│       └── centerface.onnx
├── databases/                - SQLite数据库文件目录
│   ├── db_stu.db             - 学生信息数据库
│   ├── db_course.db          - 课程-学生关系数据库
│   ├── db_face.db            - 人脸特征数据库
│   └── db_class.db           - 教室-课程关系数据库
├── data/                     - 数据存储目录
│   ├── stu_data.json         - 学生数据（学号、姓名、课程安排等）
│   ├── face_data.json        - 人脸特征数据（用于初始化数据库）
│   ├── Classroom_location.json  - 教室位置坐标信息
│   ├── Monitor_Classroom.json   - 监控器与教室的对应关系
│   ├── records.json          - 监控操作记录（启动、停止、增删等）
│   └── monitors.json         - 监控器配置信息
└── templates/                - Flask Web页面模板目录
    ├── record.html           - 监控操作记录页面
    └── monitor_control_panel.html  - 监控控制面板页面
```

----------------------------------------
### 🔐 隐私与数据初始化

> 本仓库 **不入库** 真实学生信息、人脸图片、特征向量、SQLite 数据库等 PII，
> 也不入库 Android 客户端本机 SDK 路径与服务端 IP。统一通过 `.gitignore` 排除，
> 协作者请按下列步骤在本地准备数据：

#### 1. 服务端数据（Python）

```bash
# 复制示例数据为运行时数据
cp data/stu_data.example.json            data/stu_data.json
cp data/face_data.example.json           data/face_data.json
cp data/monitors.example.json            data/monitors.json
cp data/records.example.json             data/records.json
cp data/face_records.example.json        data/face_records.json
cp data/Monitor_Classroom.example.json   data/Monitor_Classroom.json
cp data/Classroom_location.example.json  data/Classroom_location.json

# 按需修改 stu_data.json（学号、姓名、MD5 密码、课程表）
# 准备人脸照片：data/Face_data/<学号>/xxx.jpg
# 重新提取人脸特征：
cd Demo_of_Face && python SaveFace.py && cd ..

# 重建数据库
python Database.py
```

#### 2. 客户端服务器地址（Android）

```bash
cd Client
cp local.properties.example local.properties
# 编辑 local.properties，填入实际的 server.host / server.port
```

构建时 `app/build.gradle.kts` 会把上述值注入 `BuildConfig.SERVER_HOST` /
`BuildConfig.SERVER_PORT`，`SocketManager` 直接读取，源码中不再出现具体 IP。
也可在运行时调用 `SocketManager.setServerEndpoint(host, port)` 动态切换。

#### 3. 模型权重

`Demo_of_Face/params/*.onnx`、`*.pt` 体积 >200MB，不入库。请自行下载并放入该目录。
