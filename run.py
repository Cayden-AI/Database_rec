import subprocess
import sys
from datetime import datetime

def main():
    start_time = datetime.now()
    print("===== 开始执行「爬虫→清洗→入库」全流程 =====")
    
    # 1. 运行爬虫
    print("\n📌 第一步：运行豆瓣电影爬虫...")
    crawler_result = subprocess.run([sys.executable, '01_crawler/crawler_code.py'], capture_output=True, text=True)
    print(crawler_result.stdout)
    if crawler_result.returncode != 0:
        print(f"❌ 爬虫运行失败：{crawler_result.stderr}")
        return
    
    # 2. 运行数据入库
    print("\n📌 第二步：运行数据清洗+入库...")
    insert_result = subprocess.run([sys.executable, '02_database/data_insert.py'], capture_output=True, text=True)
    print(insert_result.stdout)
    if insert_result.returncode != 0:
        print(f"❌ 数据入库失败：{insert_result.stderr}")
        return
    
    end_time = datetime.now()
    print(f"\n===== 全流程执行完成！总耗时：{end_time - start_time} =====")

if __name__ == '__main__':
    main()