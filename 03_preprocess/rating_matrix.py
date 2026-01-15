import pandas as pd
import numpy as np
import json  # ✅ 新增：导入json模块（修复NameError）
from datetime import datetime

# ===================== 配置 =====================
CLEAN_DATA_PATH = '03_preprocess/processed_data/clean_rating_data.csv'
MATRIX_SAVE_PATH = '03_preprocess/processed_data/rating_matrix.npy'
MAP_SAVE_PATH = '03_preprocess/processed_data/map_info.json'  # 保存ID映射关系

# ===================== 构建评分矩阵 =====================
def build_rating_matrix():
    """构建用户-物品评分矩阵，并保存映射关系"""
    # 1. 加载清洗后的数据
    try:
        df = pd.read_csv(CLEAN_DATA_PATH, encoding='utf-8-sig')
        print(f"📊 清洗后数据形状：{df.shape}")
    except FileNotFoundError:
        print(f"❌ 清洗后数据文件不存在：{CLEAN_DATA_PATH}")
        print("⚠️ 请先运行 03_preprocess/data_clean.py")
        return
    except Exception as e:
        print(f"❌ 加载清洗后数据失败：{str(e)}")
        return
    
    # 2. 创建ID映射（字符串→整数索引）
    # 用户映射
    user_list = df['user_name'].unique().tolist()
    user2idx = {name: idx for idx, name in enumerate(user_list)}
    idx2user = {idx: name for name, idx in user2idx.items()}
    # 电影映射
    movie_list = df['movie_name'].unique().tolist()
    movie2idx = {name: idx for idx, name in enumerate(movie_list)}
    idx2movie = {idx: name for name, idx in movie2idx.items()}
    
    # 3. 新增索引列
    df['user_idx'] = df['user_name'].map(user2idx)
    df['movie_idx'] = df['movie_name'].map(movie2idx)
    
    # 4. 过滤稀疏数据（可选：仅保留评分≥2部电影的用户）
    user_rating_count = df.groupby('user_idx')['movie_idx'].count()
    valid_users = user_rating_count[user_rating_count >= 2].index.tolist()
    df = df[df['user_idx'].isin(valid_users)]
    # 更新用户列表和映射（过滤后）
    user_list = [idx2user[idx] for idx in valid_users]
    user2idx = {name: idx for idx, name in enumerate(user_list)}
    idx2user = {idx: name for name, idx in user2idx.items()}
    df['user_idx'] = df['user_name'].map(user2idx)  # 重新映射用户索引
    
    # 5. 构建评分矩阵（用户数 × 电影数）
    n_users = len(user_list)
    n_movies = len(movie_list)
    rating_matrix = np.zeros((n_users, n_movies), dtype=np.int8)
    
    # 填充评分矩阵
    for _, row in df.iterrows():
        user_idx = row['user_idx']
        movie_idx = row['movie_idx']
        rating_matrix[user_idx, movie_idx] = row['rating_score']
    
    # 6. 保存评分矩阵和映射关系
    np.save(MATRIX_SAVE_PATH, rating_matrix)
    map_info = {
        'user2idx': user2idx,
        'idx2user': idx2user,
        'movie2idx': movie2idx,
        'idx2movie': idx2movie
    }
    with open(MAP_SAVE_PATH, 'w', encoding='utf-8') as f:
        json.dump(map_info, f, ensure_ascii=False, indent=4)
    
    # 输出结果
    print(f"✅ 评分矩阵构建完成！")
    print(f"📏 矩阵维度：{n_users} 用户 × {n_movies} 电影")
    print(f"📁 评分矩阵保存路径：{MATRIX_SAVE_PATH}")
    print(f"📁 映射关系保存路径：{MAP_SAVE_PATH}")
    print(f"📈 有效评分占比：{np.count_nonzero(rating_matrix) / (n_users * n_movies):.2%}")

# ===================== 主函数 =====================
if __name__ == '__main__':
    start_time = datetime.now()
    print("===== 开始构建评分矩阵 =====")
    build_rating_matrix()
    end_time = datetime.now()
    print(f"===== 评分矩阵构建完成，耗时：{end_time - start_time} =====")