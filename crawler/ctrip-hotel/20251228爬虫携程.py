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
        这是绕过 HTML 结构变化的最强手段
        """
        data_list = []

        # 1. 尝试匹配携程常见的 JSON 数据结构
        # 模式：{"hotelName":"xxx",...,"lat":27.12,"lon":118.34}
        # 这是一个非常宽泛的正则，旨在捕获所有包含坐标的片段

        # 策略：先提取页面里所有的脚本内容
        soup = BeautifulSoup(html, 'html.parser')
        scripts = soup.find_all('script')

        print(f"正在分析页面中的 {len(scripts)} 个脚本数据包...")

        for script in scripts:
            content = script.string
            if not content: continue

            # 寻找包含 lat/lon 的 JSON 片段
            if '"lat"' in content and '"lon"' in content:
                # 尝试通过正则提取 "hotelName" 和对应的 "lat","lon"
                # 注意：这需要假设 hotelName 和 lat/lon 在 JSON 中距离较近

                # 提取所有酒店信息的块
                # 这种正则匹配 {"hotelId" ... } 这样的对象
                hotel_blocks = re.findall(r'\{[^{}]*"hotelName"[^{}]*"lat"[^{}]*\}', content)

                if not hotel_blocks:
                    # 尝试更宽松的匹配
                    hotel_blocks = re.findall(r'\{.*?"hotelName":".*?".*?"lat":[\d\.]+.*?"lon":[\d\.]+.*?\}', content)

                for block in hotel_blocks:
                    try:
                        name_match = re.search(r'"hotelName":"(.*?)"', block)
                        lat_match = re.search(r'"lat":([\d\.]+)', block)
                        lon_match = re.search(r'"lon":([\d\.]+)', block)

                        if name_match and lat_match and lon_match:
                            data_list.append({
                                "酒店名称": name_match.group(1),
                                "纬度": lat_match.group(1),
                                "经度": lon_match.group(1),
                                "数据源": "Script解析"
                            })
                    except:
                        pass

        return data_list

    def parse_dom_fallback(self, html):
        """DOM 解析兜底（保留之前的逻辑，用于抓取价格和评分）"""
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
                    name = line;
                    break

            # 提取价格
            price = self.extract_price(text)

            # 提取评分
            score = "N/A"
            sm = re.search(r'(\d\.\d)', text)
            if sm: score = sm.group(1)

            if name != "未知":
                data_list.append({
                    "酒店名称": name,
                    "最低价格": price,
                    "评分": score,
                    "纬度": "N/A",  # 稍后合并
                    "经度": "N/A"
                })
        return data_list

    def run(self):
        target_city = input("1. 城市名（如 '南平'）: ").strip()
        target_date = input("2. 日期（留空为今日）: ").strip()
        if not target_city: target_city = "默认城市"

        print(f">>> 启动浏览器...")
        self.driver.get("https://hotels.ctrip.com/")

        print("=" * 60)
        print(f"【任务】爬取 {target_city}")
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

        # 1. 从 Script 中提取精准坐标
        geo_data = self.extract_data_from_json(html)
        print(f"从后台数据包中提取到 {len(geo_data)} 条带坐标的数据。")

        # 2. 从 DOM 中提取价格和评分
        dom_data = self.parse_dom_fallback(html)
        print(f"从页面元素中提取到 {len(dom_data)} 条带价格的数据。")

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
                item['纬度'] = match['纬度']
                item['经度'] = match['经度']

            final_data.append(item)

        # 保存
        if final_data:
            df = pd.DataFrame(final_data)
            df = df.drop_duplicates(subset=['酒店名称'])
            filename = f"{target_city}_最终修复版.csv"
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f"【成功】已保存至: {filename}")
            print(df[['酒店名称', '最低价格', '纬度', '经度']].head())
        else:
            print("未提取到数据。")


if __name__ == "__main__":
    spider = CtripDeepSpider()
    spider.run()