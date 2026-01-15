import requests
from bs4 import BeautifulSoup
import time
import random
import json
import logging
from datetime import datetime
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import os
import gzip
from io import BytesIO

# ===================== 日志配置（保留原文件名/路径） =====================
os.makedirs('01_crawler/logs', exist_ok=True)
os.makedirs('01_crawler/raw_data', exist_ok=True)

logging.basicConfig(
    filename='01_crawler/logs/crawler_log.txt',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

# ===================== 爬虫核心配置（解决403+乱码+抓取列表） =====================
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
    'Referer': 'https://movie.douban.com/',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate, br',  # 声明支持压缩，但代码会自动解码
    'Cache-Control': 'max-age=0',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-Fetch-User': '?1',
    'Upgrade-Insecure-Requests': '1',
    'Connection': 'keep-alive'
}

# 你的豆瓣Cookie（解决403核心）
COOKIES = {
    'viewed': '36237498',
    'bid': 'Ndom6gzKbzU',
    '_vwo_uuid_v2': 'D42A2C086CBC25001561D3FA920A929DB|47f163688118248f2bd057aeb58d8c95',
    'dbcl2': '293168495:bXPo1Nqb684',
    'ck': 'l3Pv',
    '_pk_ref.100001.4cf6': '%5B%22%22%2C%22%22%2C1768398763%2C%22https%3A%2F%2Faccounts.douban.com%2F%22%5D',
    '_pk_id.100001.4cf6': '1b3232e266e13e4c.1768398763.',
    '_pk_ses.100001.4cf6': '1',
    '__utma': '30149280.1801805099.1748263704.1748263704.1768398763.2',
    '__utmb': '30149280.0.10.1768398763',
    '__utmc': '30149280',
    '__utmz': '30149280.1768398763.2.1.utmcsr=accounts.douban.com|utmccn=(referral)|utmcmd=referral|utmcct=/',
    '__utma': '223695111.150051069.1768398763.1768398763.1768398763.1',
    '__utmb': '223695111.0.10.1768398763',
    '__utmc': '223695111',
    '__utmz': '223695111.1768398763.1.1.utmcsr=accounts.douban.com|utmccn=(referral)|utmcmd=referral|utmcct=/',
    'push_noty_num': '0',
    'push_doumail_num': '0'
}

# 调整参数（30部电影×10页=1000条量级）
MOVIE_NUM = 30
COMMENT_PAGES = 10
RAW_DATA_PATH = '01_crawler/raw_data/raw_rating_data.json'

# ===================== 工具函数：解码压缩响应（解决乱码） =====================
def decode_response(response):
    """解码Gzip/Deflate压缩的响应内容，返回UTF-8文本"""
    content = response.content
    # 处理Gzip压缩
    if response.headers.get('Content-Encoding') == 'gzip':
        with gzip.GzipFile(fileobj=BytesIO(content)) as f:
            content = f.read()
    # 处理Deflate压缩
    elif response.headers.get('Content-Encoding') == 'deflate':
        content = response.raw.read(decode_content=True)
    # 解码为UTF-8文本
    return content.decode('utf-8', errors='ignore')

# ===================== 初始化Session =====================
def init_session():
    session = requests.Session()
    session.headers.update(headers)
    session.cookies.update(COOKIES)
    # 强制关闭压缩（也可以保留，靠上面的解码函数处理）
    session.headers['Accept-Encoding'] = 'identity'  # 禁用压缩，避免乱码
    
    retry_strategy = Retry(
        total=3,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504]
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session

# ===================== 核心修复：电影列表抓取（解决乱码+确保抓到数据） =====================
def crawl_movie_list(session):
    """抓取热门电影列表（解决乱码+通用化提取）"""
    logging.info("开始抓取热门电影列表...")
    movie_list = []
    try:
        # 1. 访问首页预热
        session.get('https://movie.douban.com/', timeout=10)
        time.sleep(random.uniform(1, 3))
        
        # 2. 获取排行榜页面（禁用压缩，避免乱码）
        response = session.get('https://movie.douban.com/chart', timeout=10)
        response.raise_for_status()
        
        # 3. 解码响应内容（解决乱码核心）
        page_html = decode_response(response)
        # 保存解码后的页面源码（不再乱码）
        with open('01_crawler/logs/chart_page.html', 'w', encoding='utf-8') as f:
            f.write(page_html)
        logging.info("已保存解码后的排行榜页面源码（无乱码）：01_crawler/logs/chart_page.html")
        
        # 4. 解析页面（确保能找到电影链接）
        soup = BeautifulSoup(page_html, 'lxml')
        
        # 5. 多维度提取电影链接（兜底方案）
        movie_links = []
        # 优先级1：豆瓣电影排行榜核心选择器
        movie_links = soup.select('div[class*="item"] h2 a') or \
                      soup.select('a[href*="/subject/"]')  # 所有带电影ID的链接
        
        logging.info(f"页面中找到{len(movie_links)}个电影相关链接")
        
        # 6. 去重+提取ID和名称
        movie_dict = {}
        for link in movie_links:
            href = link.get('href', '')
            if not href or '/subject/' not in href:
                continue
            # 提取纯数字的电影ID
            movie_id = ''.join([c for c in href.split('/subject/')[-1].split('/')[0] if c.isdigit()])
            if not movie_id:
                continue
            # 提取电影名称
            movie_name = link.get('title', '').strip() or link.get_text(strip=True).replace('/', '').replace(' ', '')
            if not movie_name:
                continue
            # 去重
            if movie_id not in movie_dict:
                movie_dict[movie_id] = movie_name
        
        # 7. 转换为列表
        movie_list = [{'movie_id': mid, 'movie_name': mname} for mid, mname in list(movie_dict.items())[:MOVIE_NUM]]
        logging.info(f"最终抓取到{len(movie_list)}部电影（目标{MOVIE_NUM}部）")
        
        # 调试输出
        if movie_list:
            logging.info(f"抓取到的前3部电影：{movie_list[:3]}")
        else:
            logging.warning("未抓取到任何电影！请检查页面源码是否为正常的豆瓣电影排行榜")
        
        return movie_list
    
    except Exception as e:
        logging.error(f"抓取电影列表失败：{str(e)}")
        return []

# ===================== 评分数据抓取（保留原逻辑） =====================
def crawl_rating_data(session, movie_list):
    logging.info("开始抓取用户评分数据（目标1000条量级）...")
    rating_data = []
    for idx, movie in enumerate(movie_list):
        movie_id = movie['movie_id']
        movie_name = movie['movie_name']
        logging.info(f"正在抓取第{idx+1}/{len(movie_list)}部电影：{movie_name}")
        
        for page in range(1, COMMENT_PAGES + 1):
            try:
                comment_url = f'https://movie.douban.com/subject/{movie_id}/comments?status=P&page={page}'
                response = session.get(comment_url, timeout=10)
                response.raise_for_status()
                # 解码响应（避免解析乱码）
                page_html = decode_response(response)
                soup = BeautifulSoup(page_html, 'lxml')
                comment_items = soup.select('.comment-item')
                
                if not comment_items:
                    logging.info(f"电影{movie_name}第{page}页无短评，停止抓取")
                    break
                
                for item in comment_items:
                    user_name_tag = item.select_one('.comment-info a')
                    if not user_name_tag:
                        continue
                    user_name = user_name_tag.get_text(strip=True)
                    
                    rating_tag = item.select_one('.rating')
                    if not rating_tag:
                        continue
                    rating_score = int(rating_tag['class'][0].replace('allstar', '')) // 10
                    
                    rating_time_tag = item.select_one('.comment-time')
                    if not rating_time_tag:
                        continue
                    rating_time = rating_time_tag['title'].split(' ')[0]
                    
                    rating_data.append({
                        'user_name': user_name,
                        'movie_id': movie_id,
                        'movie_name': movie_name,
                        'rating_score': rating_score,
                        'rating_time': rating_time
                    })
                
                time.sleep(random.uniform(3, 7))
                
                # 达到10000条提前终止
                if len(rating_data) >= 10000:
                    logging.info(f"已抓取{len(rating_data)}条数据，达到目标量级，提前终止")
                    return rating_data
            except Exception as e:
                logging.error(f"抓取电影{movie_name}第{page}页评分失败：{str(e)}")
                continue
    
    logging.info(f"共抓取{len(rating_data)}条评分数据")
    return rating_data

# ===================== 保存数据（保留原路径） =====================
def save_raw_data(data):
    try:
        with open(RAW_DATA_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        logging.info(f"原始数据已保存到：{RAW_DATA_PATH}")
    except Exception as e:
        logging.error(f"保存原始数据失败：{str(e)}")

# ===================== 主函数 =====================
if __name__ == '__main__':
    start_time = datetime.now()
    logging.info("===== 豆瓣电影评分爬虫开始运行 =====")
    
    session = init_session()
    movie_list = crawl_movie_list(session)
    
    if not movie_list:
        logging.error("电影列表为空，爬虫终止")
        print("❌ 电影列表抓取失败！请按以下步骤排查：")
        print("1. 打开 01_crawler/logs/chart_page.html 文件（现在无乱码），确认是否是豆瓣电影排行榜；")
        print("2. 若页面是登录/验证页，重新获取最新Cookie替换到代码中；")
        print("3. 若页面正常但无电影，检查网络是否能正常访问豆瓣。")
        exit(1)
    
    rating_data = crawl_rating_data(session, movie_list)
    
    if rating_data:
        save_raw_data(rating_data)
    else:
        logging.warning("未抓取到任何评分数据")
    
    end_time = datetime.now()
    logging.info(f"===== 爬虫运行结束，耗时：{end_time - start_time} =====")
    
    print(f"✅ 爬虫运行完成！")
    print(f"📊 抓取到{len(rating_data)}条评分数据（目标1000条量级）")
    print(f"📁 原始数据保存路径：{RAW_DATA_PATH}")
    print(f"📜 日志文件路径：01_crawler/logs/crawler_log.txt")
    print(f"⏱️  总耗时：{end_time - start_time}")