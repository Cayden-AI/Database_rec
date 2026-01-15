import json
import configparser
import pymysql
from pymysql.err import OperationalError, IntegrityError
from datetime import datetime

# ===================== 配置读取 =====================
def read_db_config():
    """读取数据库配置文件"""
    config = configparser.ConfigParser()
    config.read('02_database/db_config.ini', encoding='utf-8')
    return {
        'host': config['mysql']['host'],
        'port': int(config['mysql']['port']),
        'user': config['mysql']['user'],
        'password': config['mysql']['password'],
        'database': config['mysql']['database'],
        'charset': config['mysql']['charset']
    }

# ===================== 数据读取与清洗 =====================
def load_raw_data():
    """加载并初步清洗原始爬虫数据"""
    raw_data_path = '01_crawler/raw_data/raw_rating_data.json'
    try:
        with open(raw_data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 初步清洗：去重（user_name + movie_id 唯一）
        clean_data = []
        seen = set()
        for item in data:
            key = (item['user_name'], item['movie_id'])
            if key not in seen:
                seen.add(key)
                clean_data.append(item)
        
        print(f"📥 加载原始数据{len(data)}条，清洗后剩余{len(clean_data)}条")
        return clean_data
    except FileNotFoundError:
        print(f"❌ 原始数据文件不存在：{raw_data_path}")
        return []
    except Exception as e:
        print(f"❌ 加载原始数据失败：{str(e)}")
        return []

# ===================== 数据入库 =====================
def insert_data_to_mysql(clean_data):
    """将清洗后的数据插入MySQL"""
    if not clean_data:
        print("❌ 无清洗后的数据，入库终止")
        return
    
    # 读取数据库配置
    db_config = read_db_config()
    conn = None
    cursor = None
    
    try:
        # 连接数据库
        conn = pymysql.connect(**db_config)
        cursor = conn.cursor()
        print("✅ 成功连接MySQL数据库")
        
        # 1. 插入用户数据
        user_names = [item['user_name'] for item in clean_data]
        unique_users = list(set(user_names))
        user_insert_sql = "INSERT IGNORE INTO `user` (user_name) VALUES (%s)"
        cursor.executemany(user_insert_sql, [(name,) for name in unique_users])
        print(f"👤 插入/忽略用户数：{len(unique_users)}")
        
        # 2. 插入电影数据
        movies = [(item['movie_id'], item['movie_name']) for item in clean_data]
        unique_movies = list(set(movies))
        movie_insert_sql = "INSERT IGNORE INTO `movie` (movie_id, movie_name) VALUES (%s, %s)"
        cursor.executemany(movie_insert_sql, unique_movies)
        print(f"🎬 插入/忽略电影数：{len(unique_movies)}")
        
        # 3. 插入评分数据（需先查询user_id）
        # 先获取user_name -> user_id的映射
        cursor.execute("SELECT user_id, user_name FROM `user`")
        user_map = {name: uid for uid, name in cursor.fetchall()}
        
        rating_insert_sql = """
            INSERT IGNORE INTO `rating` (user_id, movie_id, rating_score, rating_time)
            VALUES (%s, %s, %s, %s)
        """
        rating_data = []
        for item in clean_data:
            user_id = user_map.get(item['user_name'])
            if not user_id:
                continue
            rating_data.append((
                user_id,
                item['movie_id'],
                item['rating_score'],
                item['rating_time']
            ))
        
        cursor.executemany(rating_insert_sql, rating_data)
        conn.commit()
        print(f"⭐ 插入评分数据数：{len(rating_data)}")
        
    except OperationalError as e:
        print(f"❌ 数据库连接失败：{str(e)}")
    except IntegrityError as e:
        print(f"❌ 数据插入违反约束：{str(e)}")
        conn.rollback()
    except Exception as e:
        print(f"❌ 数据入库失败：{str(e)}")
        conn.rollback()
    finally:
        # 关闭连接
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        print("🔌 数据库连接已关闭")

# ===================== 主函数 =====================
if __name__ == '__main__':
    start_time = datetime.now()
    print("===== 开始数据入库 =====")
    
    # 1. 加载并清洗原始数据
    clean_data = load_raw_data()
    
    # 2. 插入数据库
    insert_data_to_mysql(clean_data)
    
    end_time = datetime.now()
    print(f"===== 数据入库完成，耗时：{end_time - start_time} =====")