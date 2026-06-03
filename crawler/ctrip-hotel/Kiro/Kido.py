import time
import re
import json
import os
import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager


class CtripDeepSpider:
    def __init__(self):
        self.options = Options()
        # 设置用户数据文件夹（免登录）
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # 向上一级目录查找 Ctrip_Chrome_Profile
        parent_dir = os.path.dirname(current_dir)
        profile_path = os.path.join(parent_dir, "Ctrip_Chrome_Profile")
        
        # 如果不存在，则使用当前目录
        if not os.path.exists(profile_path):
            profile_path = os.path.join(current_dir, "Ctrip_Chrome_Profile")
        
        self.options.add_argument(f"--user-data-dir={profile_path}")

        self.options.add_argument('--disable-blink-features=AutomationControlled')
        self.options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.options.add_experimental_option("detach", True)

        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=self.options)
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        })

    def extract_price(self, text):
        if not text: return "0"
        matches = re.findall(r'¥\s*(\d+)', text)
        return matches[-1] if matches else "0"

    def is_valid_name(self, text):
        if not text or len(text) < 2: return False
        if '¥' in text or '起' in text: return False
        if re.sub(r'[\s\-]', '', text).isdigit(): return False
        blacklist = ["overview", "icon", "点评", "查看", "详情", "筛选", "位置"]
        for word in blacklist:
            if word in text.lower(): return False
        return True

    def extract_data_from_json(self, html):
        """
        【核心逻辑】直接从网页源码的 Script 标签中提取 JSON 数据
        提取酒店名称、坐标、开业时间、客房数等信息
        """
        data_list = []

        soup = BeautifulSoup(html, 'html.parser')
        scripts = soup.find_all('script')

        print(f"正在分析页面中的 {len(scripts)} 个脚本数据包...")

        for script in scripts:
            content = script.string
            if not content: continue

            # 寻找包含酒店信息的 JSON 片段
            if '"hotelName"' in content or '"lat"' in content:
                # 尝试提取完整的酒店信息块
                # 匹配包含多个字段的 JSON 对象
                hotel_blocks = re.findall(r'\{[^{}]*"hotelName"[^{}]*\}', content)

                for block in hotel_blocks:
                    try:
                        # 提取各个字段
                        name_match = re.search(r'"hotelName":"(.*?)"', block)
                        lat_match = re.search(r'"lat":([\d\.]+)', block)
                        lon_match = re.search(r'"lon":([\d\.]+)', block)
                        
                        # 提取开业时间（可能的字段名：openYear, openDate, openTime）
                        open_year = "N/A"
                        open_match = re.search(r'"openYear[^"]*":\s*"?(\d{4})"?', block)
                        if not open_match:
                            open_match = re.search(r'"openDate[^"]*":\s*"?([^"]+)"?', block)
                        if not open_match:
                            open_match = re.search(r'"开业[^"]*":\s*"?([^"]+)"?', block)
                        if open_match:
                            open_year = open_match.group(1)
                        
                        # 提取客房数（可能的字段名：roomNum, roomCount, totalRoom）
                        room_count = "N/A"
                        room_match = re.search(r'"roomNum[^"]*":\s*"?(\d+)"?', block)
                        if not room_match:
                            room_match = re.search(r'"roomCount[^"]*":\s*"?(\d+)"?', block)
                        if not room_match:
                            room_match = re.search(r'"totalRoom[^"]*":\s*"?(\d+)"?', block)
                        if room_match:
                            room_count = room_match.group(1)

                        if name_match:
                            data_list.append({
                                "酒店名称": name_match.group(1),
                                "纬度": lat_match.group(1) if lat_match else "N/A",
                                "经度": lon_match.group(1) if lon_match else "N/A",
                                "开业时间": open_year,
                                "客房数": room_count,
                                "数据源": "Script解析"
                            })
                    except:
                        pass

        return data_list

    def parse_dom_fallback(self, html):
        """DOM 解析兜底（用于抓取价格、评分、开业时间、客房数）"""
        soup = BeautifulSoup(html, 'html.parser')
        data_list = []
        cards = soup.find_all(['div', 'li'], class_=lambda x: x and ('card' in x or 'item' in x))

        for card in cards:
            text = card.get_text(strip=True)
            if "¥" not in text: continue

            # 提取名字
            name = "未知"
            lines = list(card.stripped_strings)
            for line in lines[:5]:
                if self.is_valid_name(line):
                    name = line
                    break

            # 提取价格
            price = self.extract_price(text)

            # 提取评分
            score = "N/A"
            sm = re.search(r'(\d\.\d)', text)
            if sm: score = sm.group(1)

            # 提取开业时间（从文本中查找年份）
            open_year = "N/A"
            year_match = re.search(r'(\d{4})年.*?开业|开业.*?(\d{4})', text)
            if year_match:
                open_year = year_match.group(1) or year_match.group(2)

            # 提取客房数
            room_count = "N/A"
            room_match = re.search(r'(\d+)\s*间.*?客房|客房.*?(\d+)\s*间', text)
            if room_match:
                room_count = room_match.group(1) or room_match.group(2)

            if name != "未知":
                data_list.append({
                    "酒店名称": name,
                    "酒店价格": price,
                    "评分": score,
                    "开业时间": open_year,
                    "客房数": room_count,
                    "纬度": "N/A",
                    "经度": "N/A"
                })
        return data_list

    def run(self, city_name=None):
        if city_name:
            target_city = city_name
        else:
            target_city = input("1. 城市名（如 '南平'）: ").strip()
            if not target_city: 
                target_city = "默认城市"
        
        # 固定查询日期为 2026-2-18
        target_date = "2026-02-18"

        print(f">>> 启动浏览器...")
        self.driver.get("https://hotels.ctrip.com/")

        print("=" * 60)
        print(f"【任务】爬取 {target_city} 的酒店信息")
        print(f"【日期】{target_date}")
        print("【关键】请务必点击右上角的【查看地图】按钮！")
        print("只有在地图模式下，所有酒店的坐标数据才会被完整加载到代码中。")
        print("=" * 60)

        input(">>> 切换到地图模式并加载出酒店后，按回车开始: ")

        # 简单的滚动
        for _ in range(3):
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

        print(">>> 正在提取全量数据...")
        html = self.driver.page_source

        # 1. 从 Script 中提取精准数据（包含坐标、开业时间、客房数）
        geo_data = self.extract_data_from_json(html)
        print(f"从后台数据包中提取到 {len(geo_data)} 条数据。")

        # 2. 从 DOM 中提取价格、评分、开业时间、客房数
        dom_data = self.parse_dom_fallback(html)
        print(f"从页面元素中提取到 {len(dom_data)} 条数据。")

        self.driver.quit()

        # 3. 数据合并 (Merge)
        # 将 geo_data 合并到 dom_data 中
        final_data = []
        geo_map = {item['酒店名称']: item for item in geo_data}

        for item in dom_data:
            name = item['酒店名称']
            # 尝试在 geo_map 中找名字相似的
            match = None
            if name in geo_map:
                match = geo_map[name]
            else:
                # 模糊匹配
                for g_name in geo_map:
                    if name in g_name or g_name in name:
                        match = geo_map[g_name]
                        break

            if match:
                item['纬度'] = match.get('纬度', 'N/A')
                item['经度'] = match.get('经度', 'N/A')
                # 如果 DOM 中没有提取到开业时间和客房数，使用 JSON 中的数据
                if item['开业时间'] == 'N/A':
                    item['开业时间'] = match.get('开业时间', 'N/A')
                if item['客房数'] == 'N/A':
                    item['客房数'] = match.get('客房数', 'N/A')

            # 添加查询日期
            item['查询日期'] = target_date
            final_data.append(item)

        # 保存
        if final_data:
            df = pd.DataFrame(final_data)
            df = df.drop_duplicates(subset=['酒店名称'])
            
            # 调整列顺序
            columns = ['酒店名称', '酒店价格', '开业时间', '客房数', '查询日期', '纬度', '经度', '评分']
            for col in columns:
                if col not in df.columns:
                    df[col] = 'N/A'
            df = df[columns]
            
            # 保存到 Kiro 文件夹
            script_dir = os.path.dirname(os.path.abspath(__file__))
            filename = os.path.join(script_dir, f"{target_city}_{target_date}_完整数据.csv")
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f"【成功】已保存至: {filename}")
            print(f"\n数据预览：")
            print(df[['酒店名称', '酒店价格', '开业时间', '客房数']].head(10))
        else:
            print("未提取到数据。")


if __name__ == "__main__":
    import sys
    spider = CtripDeepSpider()
    
    # 支持命令行参数传入城市名
    if len(sys.argv) > 1:
        city_name = sys.argv[1]
        spider.run(city_name)
    else:
        spider.run()