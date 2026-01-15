import pandas as pd
import matplotlib.pyplot as plt
import json
from datetime import datetime

# ===================== 配置 =====================
CLEAN_DATA_PATH = '03_preprocess/processed_data/clean_rating_data.csv'
RECOMMEND_PATH = '04_recommend/recommend_results/user_recommend_list.csv'
PLOT_SAVE_DIR = '05_results/plots/'
# 解决中文显示问题
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# ===================== 可视化函数 =====================
def plot_rating_distribution(df):
    """绘制评分分布直方图"""
    plt.figure(figsize=(8, 5))
    counts = df['rating_score'].value_counts().sort_index()
    bars = plt.bar(counts.index, counts.values, color=['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7'])
    
    # 添加数值标签
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height + 1,
                 f'{height}', ha='center', va='bottom', fontsize=10)
    
    plt.title('豆瓣电影评分分布', fontsize=14, pad=20)
    plt.xlabel('评分（1-5分）', fontsize=12)
    plt.ylabel('评分记录数', fontsize=12)
    plt.xticks(counts.index)
    plt.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    plt.savefig(f'{PLOT_SAVE_DIR}rating_distribution.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"✅ 评分分布图表已保存：{PLOT_SAVE_DIR}rating_distribution.png")

def plot_movie_rating_count(df, top_n=10):
    """绘制电影被评分次数Top10柱状图"""
    movie_counts = df['movie_name'].value_counts().head(top_n)
    plt.figure(figsize=(10, 6))
    bars = plt.bar(movie_counts.index, movie_counts.values, color='#FF9F43')
    
    # 添加数值标签
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                 f'{height}', ha='center', va='bottom', fontsize=9)
    
    plt.title(f'电影被评分次数Top{top_n}', fontsize=14, pad=20)
    plt.xlabel('电影名称', fontsize=12)
    plt.ylabel('被评分次数', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    plt.savefig(f'{PLOT_SAVE_DIR}movie_rating_count.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"✅ 电影评分次数图表已保存：{PLOT_SAVE_DIR}movie_rating_count.png")

def plot_recommend_sample():
    """绘制推荐结果示例（可选）"""
    try:
        df_rec = pd.read_csv(RECOMMEND_PATH, encoding='utf-8-sig')
        # 取前5个用户的Top1推荐得分
        sample = df_rec.head(5)
        plt.figure(figsize=(8, 4))
        plt.bar(sample['user_name'], sample['top1_score'], color='#6C5CE7')
        plt.title('前5个用户Top1推荐得分', fontsize=14, pad=20)
        plt.xlabel('用户昵称', fontsize=12)
        plt.ylabel('推荐得分', fontsize=12)
        plt.xticks(rotation=45, ha='right')
        plt.grid(axis='y', alpha=0.3)
        plt.tight_layout()
        plt.savefig(f'{PLOT_SAVE_DIR}recommend_sample.png', dpi=300, bbox_inches='tight')
        plt.close()
        print(f"✅ 推荐结果示例图表已保存：{PLOT_SAVE_DIR}recommend_sample.png")
    except Exception as e:
        print(f"⚠️ 绘制推荐结果示例失败：{str(e)}")

# ===================== 主函数 =====================
if __name__ == '__main__':
    start_time = datetime.now()
    print("===== 开始结果可视化分析 =====")
    
    # 1. 加载清洗后的数据
    try:
        df = pd.read_csv(CLEAN_DATA_PATH, encoding='utf-8-sig')
        print(f"📊 加载数据条数：{len(df)}")
    except Exception as e:
        print(f"❌ 加载数据失败：{str(e)}")
        exit(1)
    
    # 2. 生成可视化图表
    plot_rating_distribution(df)
    plot_movie_rating_count(df)
    plot_recommend_sample()
    
    # 3. 输出统计摘要
    print("\n📋 数据统计摘要：")
    print(f"- 总评分记录数：{len(df)}")
    print(f"- 涉及用户数：{df['user_name'].nunique()}")
    print(f"- 涉及电影数：{df['movie_name'].nunique()}")
    print(f"- 平均评分：{df['rating_score'].mean():.2f}分")
    print(f"- 最高评分电影：{df.groupby('movie_name')['rating_score'].mean().idxmax()}（{df.groupby('movie_name')['rating_score'].mean().max():.2f}分）")
    
    end_time = datetime.now()
    print(f"===== 可视化分析完成，耗时：{end_time - start_time} =====")