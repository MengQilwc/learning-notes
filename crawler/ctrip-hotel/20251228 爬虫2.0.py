import time
import re
import os
import pandas as pd
import requests
import urllib.parse
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ================= 配置区域 =================

# 1. 您的百度地图 API Key
BAIDU_AK = os.getenv("BAIDU_AK", "YOUR_BAIDU_AK")

# 2. 目标日期
TARGET_DATE = "2026-02-18"

# 3. 完整的城市列表
TARGET_CITIES = [
    "江西省上饶市铅山县",
    "福建省武夷山市",
    "南平市建阳区",
    "南平市光泽县",
    "海南省白沙黎族自治县",
    "五指山市",
    "乐东黎族自治县",
    "琼中黎族苗族自治县",
    "东方市",
    "昌江黎族自治县",
    "保亭黎族苗族自治县",
    "陵水黎族自治县",
    "万宁市",
    "吉林省汪清县",
    "吉林省珲春市",
    "吉林省图们市",
    "黑龙江省东宁市",
    "黑龙江省穆棱市",
    "黑龙江省宁安市",
    "四川省成都市崇州市",
    "四川省成都市大邑县",
    "四川省成都市彭州市",
    "四川省成都市都江堰市",
    "四川省德阳市绵竹市",
    "四川省德阳市什邡市",
    "四川省绵阳市平武县",
    "四川省绵阳市安州区",
    "四川省绵阳市北川羌族自治县",
    "四川省广元市青川县",
    "四川省雅安市天全县",
    "四川省雅安市宝兴县",
    "四川省雅安市芦山县",
    "四川省雅安市荥经县",
    "四川省雅安市石棉县",
    "四川省眉山市洪雅县",
    "四川省阿坝州汶川县",
    "四川省阿坝州茂县",
    "四川省阿坝州松潘县",
    "四川省阿坝州九寨沟县",
    "陕西省汉中市宁强县",
    "甘肃省陇南市文县",
    "甘肃省陇南市武都区"
]


# ===========================================

class AutoProfileSpider:
    def __init__(self):
        self.options = Options()

        # 【核心】调用第一步生成的缓存文件夹，实现免登录
        # 必须确保这个路径和第一步脚本生成的路径完全一致
        user_data_dir = os.path.join(os.getcwd(), "Chrome_UserData")
        self.options.add_argument(f"--user-data-dir={user_data_dir}")

        self.options.add_argument('--disable-blink-features=AutomationControlled')
        self.options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.options.add_experimental_option("detach", True)
        # self.options.add_argument('--headless') # 调试期间不要开启无头模式

        print(f">>> 正在启动浏览器 (加载缓存: {user_data_dir})...")
        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=self.options)
        self.wait = WebDriverWait(self.driver, 15)

    def extract_price(self, text):
        if not text: return "0"
        matches = re.findall(r'¥\s*(\d+)', text)
        return matches[-1] if matches else "0"

    def is_valid_name(self, text):
        if not text or len(text) < 2: return False
        text = text.strip()
        if '¥' in text or '起' in text or '价格' in text or '最低价' in text: return False
        clean_digits = re.sub(r'[\s\-\/\.]', '', text)
        if clean_digits.isdigit(): return False
        blacklist = ["overview", "icon", "点评", "查看", "详情", "筛选", "位置", "推荐", "评分", "距离", "地图", "特价",
                     "优惠", "几间", "评价", "预订", "满房"]
        for word in blacklist:
            if word in text.lower(): return False
        return True

    def get_search_keyword(self, full_name):
        """清洗搜索关键词，防止跳新加坡"""
        name = full_name
        if "省" in name: name = name.split("省")[-1]
        if "市" in name and not name.endswith("市"): name = name.split("市")[-1]
        if "州" in name: name = name.split("州")[-1]
        return name

    def force_scroll(self):
        """暴力滚动，确保数据加载"""
        for i in range(1, 6):
            self.driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight * {i / 5});")
            time.sleep(0.5)
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        self.driver.execute_script("window.scrollBy(0, -300);")

    def check_verification(self):
        """检测是否有验证码，如果有，暂停等待用户手动处理"""
        if "验证" in self.driver.title or "滑块" in self.driver.page_source:
            print("\n" + "!" * 50)
            print("🚨 警告：检测到携程验证码！")
            print("🛑 请立刻在浏览器里手动完成滑块验证！")
            print("✅ 验证完成后，脚本会自动继续（无需按键）...")
            print("!" * 50 + "\n")

            # 循环检测直到页面恢复正常
            while "验证" in self.driver.title:
                time.sleep(2)
            print(">>> 验证通过，继续运行...")
            time.sleep(2)

    def scrape_city_loop(self, city_full_name, target_date):
        """使用 URL 直连 + 无限翻页"""
        search_kw = self.get_search_keyword(city_full_name)
        print(f"\n>>> 正在直连城市: {city_full_name} (关键词: {search_kw})")

        # 构造 URL
        encoded_city = urllib.parse.quote(search_kw)
        url = f"https://hotels.ctrip.com/hotels/list?cityname={encoded_city}&checkIn={target_date}&roomcount=1"

        self.driver.get(url)
        time.sleep(3)  # 等待初始加载

        self.check_verification()

        # 等待列表出现
        try:
            self.wait.until(EC.presence_of_element_located((By.CLASS_NAME, "hotel_item_name")))
        except:
            print(f"    [跳过] {city_full_name} 加载超时或无数据。")
            return []

        all_city_hotels = []
        page_num = 1

        while True:
            print(f"    [Page {page_num}] 正在解析...")
            self.force_scroll()
            self.check_verification()

            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            cards = soup.find_all(['div', 'li'], class_=lambda x: x and ('card' in x or 'item' in x or 'list' in x))

            page_hotels = []
            processed_names = set()

            for card in cards:
                try:
                    full_text = card.get_text(strip=True)
                    if "¥" not in full_text: continue

                    price = self.extract_price(full_text)
                    if int(price) < 20: continue

                    name = "未知"
                    img = card.find('img')
                    if img and img.get('alt') and self.is_valid_name(img.get('alt')):
                        name = img.get('alt')

                    if name == "未知":
                        lines = list(card.stripped_strings)
                        for line in lines[:6]:
                            if self.is_valid_name(line):
                                name = line;
                                break

                    if name == "未知" or name in processed_names: continue
                    if "最低价" in name: continue
                    # 过滤新加坡数据
                    if "Singapore" in name or "Hotel" in name and "大酒店" not in name: continue

                    score = "N/A"
                    sm = re.search(r'(\d\.\d)', full_text)
                    if sm: score = sm.group(1)

                    item = {
                        "原查询城市": city_full_name,
                        "价格日期": target_date,
                        "酒店名称": name,
                        "价格": price,
                        "评分": score,
                        "经度": "待查询",
                        "纬度": "待查询"
                    }
                    page_hotels.append(item)
                    processed_names.add(name)
                except:
                    continue

            print(f"       -> 本页抓取: {len(page_hotels)} 条")
            if page_hotels:
                all_city_hotels.extend(page_hotels)
            else:
                print("       -> 本页无新数据，尝试重新滚动...")
                self.force_scroll()

            # 翻页
            try:
                # 查找下一页按钮
                next_btns = self.driver.find_elements(By.XPATH,
                                                      "//button[contains(., '下一页')] | //a[@title='下一页'] | //a[contains(., '下一页')]")

                # 筛选可见且可点击的按钮
                valid_btn = None
                for btn in next_btns:
                    if btn.is_displayed() and btn.is_enabled() and "disabled" not in btn.get_attribute("class"):
                        valid_btn = btn
                        break

                if valid_btn:
                    self.driver.execute_script("arguments[0].click();", valid_btn)
                    page_num += 1
                    time.sleep(5)
                else:
                    print("       已到达最后一页。")
                    break
            except Exception as e:
                print(f"       翻页结束: {e}")
                break

        print(f"    >>> {city_full_name} 共计: {len(all_city_hotels)} 条")
        return all_city_hotels

    def close(self):
        self.driver.quit()


# ================= 百度 API 模块 (保持不变) =================

class BaiduEnricher:
    def __init__(self, ak):
        self.ak = ak
        self.base_url = "https://api.map.baidu.com/geocoding/v3/"

    def clean_name_for_search(self, name):
        name = re.sub(r'[\(（].*?[\)）]', '', name)
        redundant = ["南平市", "南平", "建阳区", "建阳", "福建省", "福建", "四川省", "四川", "成都市", "成都", "江西省",
                     "上饶市", "铅山县"]
        for r in redundant:
            name = name.replace(r, "")
        return name.strip()

    def get_coords(self, address, city_hint):
        params = {'address': address, 'city': city_hint, 'output': 'json', 'ak': self.ak}
        try:
            res = requests.get(self.base_url, params=params, timeout=3)
            data = res.json()
            if data.get('status') == 0:
                loc = data['result']['location']
                return str(loc['lat']), str(loc['lng'])
        except:
            pass
        return "N/A", "N/A"

    def process_dataframe(self, df):
        print(f"\n>>> 正在通过百度API补全坐标...")
        total = len(df)
        for index, row in df.iterrows():
            if (index + 1) % 10 == 0:
                print(f"\r进度: {index + 1}/{total}...", end="")

            hotel_name = row['酒店名称']
            city_full = row['原查询城市']
            clean_hotel = self.clean_name_for_search(hotel_name)
            query = f"{city_full}{clean_hotel}"
            city_hint = city_full[:2]

            lat, lon = self.get_coords(query, city_hint)
            if lat == "N/A":
                short_city = city_full.split("省")[-1] if "省" in city_full else city_full
                lat, lon = self.get_coords(f"{short_city}{clean_hotel}", city_hint)

            df.at[index, '纬度'] = lat
            df.at[index, '经度'] = lon
            time.sleep(0.04)
        print("\n>>> 补全完成！")
        return df


# ================= 主流程 =================

def main():
    spider = AutoProfileSpider()
    enricher = BaiduEnricher(BAIDU_AK)
    global_data = []

    try:
        print("=" * 60)
        print(f"启动自动登录抓取模式 | 目标: {len(TARGET_CITIES)} 城")
        print("=" * 60)

        for i, city in enumerate(TARGET_CITIES):
            print(f"\n======== 进度 {i + 1}/{len(TARGET_CITIES)}: {city} ========")

            city_data = spider.scrape_city_loop(city, TARGET_DATE)
            if city_data:
                global_data.extend(city_data)

                # 实时备份（防止意外）
                pd.DataFrame(global_data).to_csv("backup_data.csv", index=False, encoding='utf-8-sig')

    except KeyboardInterrupt:
        print("\n[用户停止] 正在保存...")
    finally:
        spider.close()

    if global_data:
        print("\n>>> 正在整合数据...")
        df = pd.DataFrame(global_data)

        # 补全坐标
        df = enricher.process_dataframe(df)

        # 格式化
        cols = ['原查询城市', '价格日期', '酒店名称', '价格', '评分', '经度', '纬度']
        for c in cols:
            if c not in df.columns: df[c] = "N/A"
        df = df[cols]

        timestamp = int(time.time())
        filename = f"Final_Auto_Login_{len(TARGET_CITIES)}Cities_{timestamp}.csv"
        df.to_csv(filename, index=False, encoding='utf-8-sig')

        print("\n" + "=" * 60)
        print(f"🎉 导出成功！")
        print(f"文件: {filename}")
        print(f"总条数: {len(df)}")
        print("=" * 60)
    else:
        print("\n❌ 未获取数据。")


if __name__ == "__main__":
    main()