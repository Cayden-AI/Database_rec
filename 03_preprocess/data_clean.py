import json
import pandas as pd
from datetime import datetime

# ===================== 配置 =====================
RAW_DATA_PATH = '01_crawler/raw_data/raw_rating_data.json'
CLEAN_DATA_PATH = '03_preprocess/processed_data/clean_rating_data.csv'

# ===================== 数据清洗核心逻辑 =====================
def clean_data():
    """深度清洗：去重+过滤无效数据+格式标准化"""
    # 1. 加载原始数据
    try:
        with open(RAW_DATA_PATH, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        df = pd.DataFrame(raw_data)
        print(f"📊 原始数据形状：{df.shape}")
    except Exception as e:
        print(f"❌ 加载原始数据失败：{str(e)}")
        return
    
    # 2. 过滤无效数据
    # 过滤条件1：评分必须在1-5之间
    df = df[(df['rating_score'] >= 1) & (df['rating_score'] <= 5)]
    # 过滤条件2：关键字段不能为空
    df = df.dropna(subset=['user_name', 'movie_id', 'movie_name', 'rating_time'])
    # 过滤条件3：用户昵称/电影名长度合理（避免异常值）
    df = df[df['user_name'].str.len() <= 50]
    df = df[df['movie_name'].str.len() <= 100]
    
    # 3. 去重：按user_name+movie_id去重，保留最新的rating_time
    df['rating_time'] = pd.to_datetime(df['rating_time'])
    df = df.sort_values('rating_time').drop_duplicates(subset=['user_name', 'movie_id'], keep='last')
    
    # 4. 格式标准化
    df['rating_time'] = df['rating_time'].dt.strftime('%Y-%m-%d')  # 统一日期格式
    df['movie_name'] = df['movie_name'].str.strip()  # 去除首尾空格
    
    # 5. 保存清洗后的数据
    df.to_csv(CLEAN_DATA_PATH, index=False, encoding='utf-8-sig')
    print(f"✅ 清洗后数据形状：{df.shape}")
    print(f"📁 清洗后数据保存路径：{CLEAN_DATA_PATH}")
    
    # 输出清洗摘要
    print("\n📋 清洗摘要：")
    print(f"- 原始数据条数：{len(raw_data)}")
    print(f"- 清洗后数据条数：{len(df)}")
    print(f"- 过滤无效数据条数：{len(raw_data) - len(df)}")

# ===================== 主函数 =====================
if __name__ == '__main__':
    start_time = datetime.now()
    print("===== 开始数据清洗 =====")
    clean_data()
    end_time = datetime.now()
    print(f"===== 数据清洗完成，耗时：{end_time - start_time} =====")