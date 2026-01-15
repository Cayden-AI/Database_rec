import numpy as np
import json
import pandas as pd
from datetime import datetime

# ===================== 配置 =====================
MATRIX_PATH = '03_preprocess/processed_data/rating_matrix.npy'
MAP_PATH = '03_preprocess/processed_data/map_info.json'
RECOMMEND_SAVE_PATH = '04_recommend/recommend_results/user_recommend_list.csv'
TOP_N = 5  # 推荐Top5电影

# ===================== 核心函数 =====================
def load_data():
    """加载评分矩阵和映射关系"""
    try:
        # 加载评分矩阵
        rating_matrix = np.load(MATRIX_PATH)
        # 加载映射关系
        with open(MAP_PATH, 'r', encoding='utf-8') as f:
            map_info = json.load(f)
        return rating_matrix, map_info
    except FileNotFoundError as e:
        print(f"❌ 数据文件不存在：{str(e)}")
        print("⚠️ 请先运行 03_preprocess/rating_matrix.py")
        return None, None
    except Exception as e:
        print(f"❌ 加载数据失败：{str(e)}")
        return None, None

def calculate_item_similarity(rating_matrix):
    """计算物品相似度（余弦相似度）- 修复轴维度错误"""
    print("🔢 开始计算电影相似度矩阵...")
    n_movies = rating_matrix.shape[1]
    similarity_matrix = np.zeros((n_movies, n_movies), dtype=np.float32)
    
    # ✅ 修复：正确计算每个用户的平均评分（忽略0值）
    # 步骤1：将0值替换为nan（避免计算均值时包含未评分项）
    rating_matrix_nan = np.where(rating_matrix == 0, np.nan, rating_matrix)
    # 步骤2：计算每个用户的平均评分（axis=1：按行计算，即每个用户）
    user_means = np.nanmean(rating_matrix_nan, axis=1, keepdims=True)
    # 步骤3：归一化评分矩阵（减去用户均值，消除用户评分偏置）
    rating_matrix_norm = rating_matrix - user_means
    # 把nan还原为0（未评分项不参与相似度计算）
    rating_matrix_norm = np.nan_to_num(rating_matrix_norm)
    
    # 计算每部电影的相似度
    for i in range(n_movies):
        vec_i = rating_matrix_norm[:, i]
        norm_i = np.linalg.norm(vec_i)
        if norm_i == 0:
            continue  # 无评分的电影，相似度为0
        
        for j in range(i + 1, n_movies):
            vec_j = rating_matrix_norm[:, j]
            norm_j = np.linalg.norm(vec_j)
            if norm_j == 0:
                continue
            
            # 余弦相似度
            similarity = np.dot(vec_i, vec_j) / (norm_i * norm_j)
            similarity_matrix[i][j] = similarity
            similarity_matrix[j][i] = similarity
    
    print("✅ 电影相似度矩阵计算完成！")
    return similarity_matrix

def generate_recommendation(rating_matrix, similarity_matrix, map_info):
    """为每个用户生成Top-N推荐"""
    user2idx = map_info['user2idx']
    idx2user = map_info['idx2user']
    idx2movie = map_info['idx2movie']
    n_users = rating_matrix.shape[0]
    
    recommend_results = []
    print(f"🎯 开始为{ n_users }个用户生成推荐...")
    
    for user_idx in range(n_users):
        user_name = idx2user[str(user_idx)]  # json保存的是字符串key
        # 1. 找到用户已评分的电影和未评分的电影
        rated_movies = np.where(rating_matrix[user_idx] > 0)[0]
        unrated_movies = np.where(rating_matrix[user_idx] == 0)[0]
        
        if len(rated_movies) == 0:
            continue  # 无评分的用户跳过
        
        # 2. 计算未评分电影的推荐得分
        scores = {}
        for unrated_movie in unrated_movies:
            score = 0.0
            for rated_movie in rated_movies:
                # 得分 = 相似度 × 用户对该电影的评分
                score += similarity_matrix[rated_movie][unrated_movie] * rating_matrix[user_idx][rated_movie]
            scores[unrated_movie] = score
        
        # 3. 按得分排序，取Top-N
        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:TOP_N]
        top_movies = [idx2movie[str(movie_idx)] for movie_idx, _ in sorted_scores]
        top_scores = [round(score, 2) for _, score in sorted_scores]
        
        # 4. 记录推荐结果
        recommend_results.append({
            'user_name': user_name,
            'top1_movie': top_movies[0] if len(top_movies) >=1 else '',
            'top1_score': top_scores[0] if len(top_scores)>=1 else 0.0,
            'top2_movie': top_movies[1] if len(top_movies)>=2 else '',
            'top2_score': top_scores[1] if len(top_scores)>=2 else 0.0,
            'top3_movie': top_movies[2] if len(top_movies)>=3 else '',
            'top3_score': top_scores[2] if len(top_scores)>=3 else 0.0,
            'top4_movie': top_movies[3] if len(top_movies)>=4 else '',
            'top4_score': top_scores[3] if len(top_scores)>=4 else 0.0,
            'top5_movie': top_movies[4] if len(top_movies)>=5 else '',
            'top5_score': top_scores[4] if len(top_scores)>=5 else 0.0,
        })
    
    # 5. 保存推荐结果
    df = pd.DataFrame(recommend_results)
    df.to_csv(RECOMMEND_SAVE_PATH, index=False, encoding='utf-8-sig')
    print(f"✅ 推荐结果已保存：{RECOMMEND_SAVE_PATH}")
    
    # 输出示例（方便验证）
    if len(recommend_results) > 0:
        print("\n📌 推荐结果示例（第一个用户）：")
        sample = recommend_results[0]
        print(f"用户：{sample['user_name']}")
        print(f"Top1推荐：{sample['top1_movie']}（得分：{sample['top1_score']}）")
        print(f"Top2推荐：{sample['top2_movie']}（得分：{sample['top2_score']}）")

# ===================== 主函数 =====================
if __name__ == '__main__':
    start_time = datetime.now()
    print("===== 开始运行ItemCF协同过滤 =====")
    
    # 1. 加载数据
    rating_matrix, map_info = load_data()
    if rating_matrix is None:
        exit(1)
    
    # 2. 计算物品相似度
    similarity_matrix = calculate_item_similarity(rating_matrix)
    
    # 3. 生成推荐
    generate_recommendation(rating_matrix, similarity_matrix, map_info)
    
    end_time = datetime.now()
    print(f"===== ItemCF运行完成，耗时：{end_time - start_time} =====")