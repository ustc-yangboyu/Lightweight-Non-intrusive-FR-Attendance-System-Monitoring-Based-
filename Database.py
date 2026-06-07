from datetime import datetime
import sqlite3
import json
import os

class SQLiteUtils:
    def __init__(self, clear = False, base_dir='./databases'):
        """
        初始化SQLite工具类
        
        Args:
            base_dir: 数据库文件存储目录
        """
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)
        
        # 数据库连接
        self.db_stu_conn = None
        self.db_course_conn = None
        self.db_face_conn = None
        self.db_class_conn = None
        
        # 初始化数据库连接
        self._init_connections(clear)
    
    def _clear_database(self, conn):
        """
        清空数据库连接中的所有用户表（保留系统表）
        :param conn: sqlite3 连接对象
        """
        try:
            cursor = conn.cursor()
            # 查询所有用户创建的表（排除系统表）
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name != 'sqlite_master';
            """)
            tables = cursor.fetchall()

            # 逐个删除表（使用 DROP TABLE IF EXISTS 避免不存在报错）
            for table in tables:
                table_name = table["name"]
                cursor.execute(f"DROP TABLE IF EXISTS {table_name};")
            
            conn.commit()  # 提交删除操作
            print(f"成功清空数据库，共删除 {len(tables)} 张表")
        except Exception as e:
            print(f"清空数据库失败: {e}")
            conn.rollback()  # 出错回滚
        finally:
            cursor.close()  # 确保游标关闭

    def _init_connections(self, clear = False):
        """初始化数据库连接（创建文件+清空表）"""
        # 1. 学生数据库
        self.db_stu_conn = sqlite3.connect(f'{self.base_dir}/db_stu.db')
        self.db_stu_conn.row_factory = sqlite3.Row  # 支持按列名取值
        if clear:
            self._clear_database(self.db_stu_conn)

        # 2. 课程-学生关系数据库
        self.db_course_conn = sqlite3.connect(f'{self.base_dir}/db_course.db')
        self.db_course_conn.row_factory = sqlite3.Row
        if clear:
            self._clear_database(self.db_course_conn)

        # 3. 人脸特征数据库
        self.db_face_conn = sqlite3.connect(f'{self.base_dir}/db_face.db')
        self.db_face_conn.row_factory = sqlite3.Row
        if clear:
            self._clear_database(self.db_face_conn)

        # 4. 教室数据库
        self.db_class_conn = sqlite3.connect(f'{self.base_dir}/db_class.db')
        self.db_class_conn.row_factory = sqlite3.Row
        if clear:
            self._clear_database(self.db_class_conn)

    
    def create_databases_from_json(self, stu_data, face_data):
        """
        根据JSON数据创建所有数据库
        
        Args:
            json_data: 包含学生信息的JSON数据
        """
        # 创建学生数据库
        self._create_student_database(stu_data)
        
        # 创建课程-学生关系数据库
        self._create_course_database(stu_data)
        
        # 创建人脸特征数据库
        self._create_face_database(face_data)
        
        # 创建教室数据库
        self._create_class_database(stu_data)
        
        print("所有数据库创建完成！")
    
    def _create_student_database(self, json_data):
        """创建学生数据库"""
        cursor = self.db_stu_conn.cursor()
        
        # 创建学生表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            password_md5 TEXT NOT NULL,
            password_len INTEGER NOT NULL
        )
        ''')
        
        # 创建课程表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            course_id TEXT,
            student_id TEXT,
            classroom TEXT NOT NULL,
            class_name TEXT NOT NULL,
            time_start TEXT NOT NULL,
            time_end TEXT NOT NULL,
            checkin_time TEXT,
            PRIMARY KEY (course_id, student_id),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
        ''')
        
        # 插入学生数据
        for student_id, student_info in json_data.items():
            cursor.execute('''
            INSERT OR REPLACE INTO students 
            (student_id, name, password_md5, password_len)
            VALUES (?, ?, ?, ?)
            ''', (
                student_id,
                student_info['Name'],
                student_info['Password_MD5'],
                student_info['Password_len']
            ))
            
            # 插入课程数据
            for course in student_info['Schedule']:
                cursor.execute('''
                INSERT OR REPLACE INTO courses 
                (course_id, student_id, classroom, class_name, time_start, time_end, checkin_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    course['Class_ID'],
                    student_id,
                    course['Classroom'],
                    course['Class_name'],
                    course['Time_start'],
                    course['Time_end'],
                    course['Checkin_time']
                ))
        
        self.db_stu_conn.commit()
        print("学生数据库创建完成！")
    
    def _create_course_database(self, json_data):
        """创建课程-学生关系数据库"""
        cursor = self.db_course_conn.cursor()
        
        # 创建课程-学生关系表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS course_students (
            course_id TEXT,
            student_id TEXT,
            PRIMARY KEY (course_id, student_id)
        )
        ''')
        
        # 插入课程-学生关系数据
        for student_id, student_info in json_data.items():
            for course in student_info['Schedule']:
                cursor.execute('''
                INSERT OR REPLACE INTO course_students 
                (course_id, student_id)
                VALUES (?, ?)
                ''', (
                    course['Class_ID'],
                    student_id
                ))
        
        self.db_course_conn.commit()
        print("课程-学生关系数据库创建完成！")
    
    def _create_face_database(self, face_data):
        """创建人脸特征数据库并从face_data.json导入特征数据"""
        cursor = self.db_face_conn.cursor()
        
        # 创建人脸特征表 - 完整定义512个特征列
        feature_columns = ",\n            ".join([f"feature_{i} REAL" for i in range(512)])
        
        create_table_sql = f'''
        CREATE TABLE IF NOT EXISTS face_features (
            student_id TEXT PRIMARY KEY,
            {feature_columns},
            CHECK (student_id IS NOT NULL)
        )
        '''
        
        cursor.execute(create_table_sql)
        
        # 插入人脸特征数据到数据库
        inserted_count = 0
        for student_id, features in face_data.items():
            # 验证特征维度是否为512
            if len(features) != 512:
                raise ValueError(f"学号{student_id}的人脸特征维度错误，要求512维，实际{len(features)}维")
            
            # 构建插入语句
            columns = ['student_id'] + [f'feature_{i}' for i in range(512)]
            placeholders = ', '.join(['?'] * (512 + 1))
            
            insert_sql = f'''
            INSERT OR REPLACE INTO face_features 
            ({', '.join(columns)})
            VALUES ({placeholders})
            '''
            
            # 组装插入值（学号 + 512个特征值）
            values = [student_id] + features
            cursor.execute(insert_sql, values)
            inserted_count += 1
        
        self.db_face_conn.commit()
        print(f"人脸特征数据库创建完成！共导入{inserted_count}条人脸特征数据")
    
    def _create_class_database(self, json_data):
        """创建教室数据库"""
        cursor = self.db_class_conn.cursor()
        
        # 创建教室课程表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS class_courses (
            classroom TEXT,
            course_id TEXT,
            class_name TEXT NOT NULL,
            time_start TEXT NOT NULL,
            time_end TEXT NOT NULL,
            PRIMARY KEY (classroom, course_id)
        )
        ''')
        
        # 插入教室课程数据
        course_map = {}  # 用于去重
        for student_id, student_info in json_data.items():
            for course in student_info['Schedule']:
                key = (course['Classroom'], course['Class_ID'])
                if key not in course_map:
                    course_map[key] = course
                    cursor.execute('''
                    INSERT OR REPLACE INTO class_courses 
                    (classroom, course_id, class_name, time_start, time_end)
                    VALUES (?, ?, ?, ?, ?)
                    ''', (
                        course['Classroom'],
                        course['Class_ID'],
                        course['Class_name'],
                        course['Time_start'],
                        course['Time_end']
                    ))
        
        self.db_class_conn.commit()
        print("教室数据库创建完成！")
    
    def get_password_info(self, student_id):
        cursor = self.db_stu_conn.cursor()
        cursor.execute(
            '''
                SELECT password_md5, password_len FROM students 
                WHERE student_id = ?
            ''', 
            (
                student_id,
            )
        )
        
        result = cursor.fetchone()
        if result:
            return (result['password_md5'], result['password_len'])
        return (None, None)
    
    def get_course_info(self, student_id, NowTime):
        cursor = self.db_stu_conn.cursor()
        cursor.execute(
            '''
                SELECT * FROM courses 
                WHERE student_id = ? AND time_start <= ? AND time_end >= ?
            ''', 
            (
                student_id, 
                NowTime, 
                NowTime
            )
        )
        
        result = cursor.fetchone()
        if result:
            return {'Checkin_time': result['checkin_time'], 'Classroom': result['classroom']}
        return None
    
    def update_course_checkin(self, student_id, NowTime, checkin_time = None):
        cursor = self.db_stu_conn.cursor()
        cursor.execute(
            '''
                UPDATE courses SET checkin_time = ? 
                WHERE student_id = ? AND time_start <= ? AND time_end >= ? AND (checkin_time IS NULL OR checkin_time == ?)
            ''', 
            (
                checkin_time, 
                student_id, 
                NowTime, 
                NowTime,
                "Waiting for check-in"
            )
        )
        
        self.db_stu_conn.commit()
        return cursor.rowcount > 0
    
    def get_today_courses(self, student_id, date=None):
        if date is None:
            date = datetime.now().isoformat()
        
        cursor = self.db_stu_conn.cursor()
        cursor.execute(
            '''
                SELECT * FROM courses 
                WHERE student_id = ? AND substr(time_start, 1, 10) = ?
                ORDER BY time_start
            ''', 
            (
                student_id, 
                date[: 10]
            )
        )
        
        courses = []
        for row in cursor.fetchall():
            courses.append({
                'Course_id': row['course_id'],
                'Classroom': row['classroom'],
                'Class_name': row['class_name'],
                'Time_start': row['time_start'],
                'Time_end': row['time_end'],
                'Checkin_time': row['checkin_time']
            })
        
        return courses
    
    def get_current_course_students(self, classroom, current_time=None):
        if current_time is None:
            current_time = datetime.now().isoformat()
        
        class_cursor = self.db_class_conn.cursor()
        class_cursor.execute(
            '''
                SELECT course_id FROM class_courses 
                WHERE classroom = ? AND time_start <= ? AND time_end >= ?
            ''', 
            (
                classroom, 
                current_time, 
                current_time
            )
        )
        
        course_result = class_cursor.fetchone()
        if not course_result:
            return []
        
        course_id = course_result['course_id']
        
        course_cursor = self.db_course_conn.cursor()
        course_cursor.execute(
            '''
                SELECT student_id FROM course_students 
                WHERE course_id = ?
            ''', 
            (
                course_id,
            )
        )
        
        students = [row['student_id'] for row in course_cursor.fetchall()]
        return students
    
    def add_face_feature(self, student_id, features):
        cursor = self.db_face_conn.cursor()
        
        columns = ['student_id'] + [f'feature_{i}' for i in range(512)]
        placeholders = ', '.join(['?'] * (512 + 1))
        
        sql = f'''
            INSERT OR REPLACE INTO face_features 
            ({', '.join(columns)})
            VALUES ({placeholders})
        '''
        
        values = [student_id] + features
        cursor.execute(sql, values)
        
        self.db_face_conn.commit()
        return cursor.rowcount > 0
    
    def get_face_feature(self, student_id):
        cursor = self.db_face_conn.cursor()
        
        columns = [f'feature_{i}' for i in range(512)]
        sql = f'''
            SELECT {', '.join(columns)} FROM face_features 
            WHERE student_id = ?
        '''
        
        cursor.execute(sql, (student_id,))
        result = cursor.fetchone()
        
        if result:
            return [result[f'feature_{i}'] for i in range(512)]
        return None
    
    def close(self):
        if self.db_stu_conn:
            self.db_stu_conn.close()
        if self.db_course_conn:
            self.db_course_conn.close()
        if self.db_face_conn:
            self.db_face_conn.close()
        if self.db_class_conn:
            self.db_class_conn.close()
        print("所有数据库连接已关闭！")


if __name__ == '__main__':
    with open('data/stu_data.json', 'r', encoding = 'utf-8') as f:
        stu_data = json.load(f)
    with open("data/face_data.json", 'r', encoding='utf-8') as f:
        face_data = json.load(f)

    db_utils = SQLiteUtils(clear = True)
    db_utils.create_databases_from_json(stu_data, face_data)