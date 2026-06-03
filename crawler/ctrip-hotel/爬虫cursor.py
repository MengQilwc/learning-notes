import time
import re
import os
from datetime import date
import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager


class CtripDeepSpider:
    def __init__(self):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        profile_path = os.path.join(current_dir, "Ctrip_Chrome_Profile")

        def make_options(use_profile=True, compat=False):
            opts = Options()
            if use_profile:
                opts.add_argument(f"--user-data-dir={profile_path}")
            if compat:
                opts.add_argument("--no-sandbox")
                opts.add_argument("--disable-dev-shm-usage")
            # 指定本地 Chrome 路径，避免找不到二进制
            chrome_bin = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            if os.path.exists(chrome_bin):
                opts.binary_location = chrome_bin
            opts.add_argument('--disable-blink-features=AutomationControlled')
            opts.add_experimental_option("excludeSwitches", ["enable-automation"])
            return opts

        # 依次尝试三套配置，保证最大兼容性
        # 优先使用本地已登录的用户数据，避免重复扫码；
        # 若因锁文件/环境问题失败，再尝试兼容参数；最后才退到无用户数据。
        # 为减少空白窗口，仅保留两次尝试：先用户目录+兼容参数；失败再无目录+兼容参数
        option_variants = [
            ("profile_compat", make_options(use_profile=True, compat=True)),
            ("no_profile", make_options(use_profile=False, compat=True)),
        ]

        self.driver = None
        last_error = None
        for idx, (label, opts) in enumerate(option_variants, start=1):
            try:
                self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
                if label == "no_profile":
                    print("提示：当前使用无用户数据模式，可能需要重新登录。若想免扫码，请关闭全部 Chrome 后重试。")
                break
            except Exception as e:
                print(f"第 {idx} 套配置启动 Chrome 失败: {e}")
                last_error = e
                continue
        if not self.driver:
            raise RuntimeError(f"所有配置均启动失败: {last_error}")

        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        })

    def _is_strike_tag(self, tag):
        if not tag: return False
        if tag.name in ["del", "s"]: return True
        cls = " ".join(tag.get("class", []))
        style = tag.get("style", "")
        keywords = ["del", "delete", "strike", "through", "origin", "original", "old"]
        if any(k in cls.lower() for k in keywords): return True
        if "line-through" in style.lower(): return True
        return False

    def _extract_price_value(self, text):
        price_pattern = r'¥\s*([0-9]{1,3}(?:[,\s][0-9]{3})+|[0-9]{2,6})'
        matches = re.findall(price_pattern, text or "")
        values = []
        for m in matches:
            try:
                values.append(int(re.sub(r'\D', '', m)))
            except:
                continue
        return values

    def extract_price_from_card(self, card):
        """
        价格提取优先级：
        1) “¥XXX起”里紧挨“起”的数字（过滤删除线）
        2) 价格类名 price/now/sale 等（过滤删除线）
        3) 其他含 ¥ 的元素（过滤删除线）
        同级取最小值。
        """
        candidates = []

        # 1) 优先找“¥xxx起”
        for elem in card.find_all(string=re.compile("起")):
            tag = elem.parent
            if self._is_strike_tag(tag) or self._is_strike_tag(tag.parent):
                continue
            text = tag.get_text(" ", strip=True)
            # 仅取离“起”最近的 ¥ 数字
            matches = re.findall(r"¥\s*([\d,\.]+)\s*起", text)
            for m in matches:
                try:
                    v = int(re.sub(r"\D", "", m))
                    candidates.append((0, v))
                except:
                    continue

        # 2) 价格类名
        if not candidates:
            price_classes = re.compile(r"(price|pricedown|now|sale|current)", re.I)
            for tag in card.find_all(True, class_=price_classes):
                if self._is_strike_tag(tag) or self._is_strike_tag(tag.parent):
                    continue
                text = tag.get_text(" ", strip=True)
                vals = self._extract_price_value(text)
                for v in vals:
                    candidates.append((1, v))

        # 3) 其他含 ¥
        if not candidates:
            for elem in card.find_all(string=re.compile("¥")):
                tag = elem.parent
                if self._is_strike_tag(tag) or self._is_strike_tag(tag.parent):
                    continue
                text = tag.get_text(" ", strip=True)
                vals = self._extract_price_value(text)
                for v in vals:
                    candidates.append((2, v))

        if not candidates:
            return "0"

        candidates.sort(key=lambda x: (x[0], x[1]))
        return str(candidates[0][1])

    def is_valid_name(self, text):
        if not text or len(text) < 2: return False
        if '¥' in text or '起' in text: return False
        clean = re.sub(r'[\s\-]', '', text)
        if clean.replace('.', '', 1).isdigit(): return False  # 纯数字/评分类
        blacklist = ["overview", "icon", "点评", "条点评", "评分", "评论", "查看", "详情", "筛选", "位置", "超棒", "很好", "极好", "住客"]
        for word in blacklist:
            if word in text.lower(): return False
        return True

    def scroll_page(self, max_round=200, pause=1.5):
        """多次滚动（默认最多200轮），高度稳定则提前停止"""
        last_height = 0
        stable = 0
        for _ in range(max_round):
            # 分段滚动，减少跳过内容的风险
            self.driver.execute_script("window.scrollBy(0, document.body.scrollHeight * 0.6);")
            time.sleep(pause)
            new_height = self.driver.execute_script("return document.body.scrollHeight;")
            if new_height == last_height:
                stable += 1
                if stable >= 2:
                    break
            else:
                stable = 0
                last_height = new_height

    def click_next_page(self):
        """尝试点击下一页，成功返回 True"""
        selectors = [
            'button[aria-label="下一页"]',
            'a[aria-label="下一页"]',
            'li[class*="next"] button',
            'li[class*="next"] a'
        ]
        for sel in selectors:
            elements = self.driver.find_elements(By.CSS_SELECTOR, sel)
            for el in elements:
                if not el.is_displayed(): continue
                cls = el.get_attribute("class") or ""
                if "disabled" in cls: continue
                try:
                    self.driver.execute_script("arguments[0].click();", el)
                    time.sleep(3)
                    return True
                except Exception as e:
                    print(f"点击下一页失败: {e}")
        return False

    def click_load_more(self):
        """尝试点击“加载更多/查看更多”等按钮"""
        xpaths = [
            "//button[contains(., '加载更多')]",
            "//button[contains(., '查看更多')]",
            "//a[contains(., '加载更多')]",
            "//a[contains(., '查看更多')]",
            "//button[contains(., '显示全部')]",
            "//a[contains(., '显示全部')]",
            "//button[contains(., '更多酒店')]",
            "//a[contains(., '更多酒店')]",
        ]
        for xp in xpaths:
            try:
                els = self.driver.find_elements(By.XPATH, xp)
                for el in els:
                    if not el.is_displayed(): continue
                    cls = el.get_attribute("class") or ""
                    if "disabled" in cls: continue
                    self.driver.execute_script("arguments[0].click();", el)
                    time.sleep(2)
                    return True
            except Exception as e:
                print(f"点击加载更多失败: {e}")
        return False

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
            # 先尝试结构化选择
            candidates = []
            selectors = [
                ('h3', {}),
                ('h2', {}),
                ('a', {'class': re.compile(r'(hotel|name|title)', re.I)}),
                ('div', {'class': re.compile(r'(hotel|name|title)', re.I)}),
                ('span', {'class': re.compile(r'(hotel|name|title)', re.I)}),
            ]
            for tag, attrs in selectors:
                el = card.find(tag, attrs=attrs)
                if el:
                    t = el.get_text(strip=True)
                    if self.is_valid_name(t):
                        candidates.append(t)
            if candidates:
                name = candidates[0]
            else:
                lines = list(card.stripped_strings)
                for line in lines[:8]:
                    if self.is_valid_name(line):
                        name = line
                        break

            # 提取价格
            price = self.extract_price_from_card(card)

            # 提取评分
            score = "N/A"
            sm = re.search(r'(\d\.\d)', text)
            if sm: score = sm.group(1)

            if name != "未知":
                data_list.append({
                    "查询时间": getattr(self, "query_date", ""),
                    "输入城市": getattr(self, "query_city", ""),
                    "酒店名称": name,
                    "最低价格": price,
                    "评分": score
                })
        return data_list

    def run(self):
        target_city = input("1. 城市名（如 '南平'）: ").strip()
        target_date = input("2. 日期（留空为今日）: ").strip()
        if not target_city: target_city = "默认城市"
        if not target_date: target_date = date.today().isoformat()

        self.query_city = target_city
        self.query_date = target_date

        print(f">>> 启动浏览器...")
        self.driver.get("https://hotels.ctrip.com/")

        print("=" * 60)
        print(f"【任务】爬取 {target_city}")
        print("请在页面中搜索目标城市并确保酒店列表加载完成。")
        print("=" * 60)

        input(">>> 请选择城市并加载列表后，按回车开始: ")

        # 遍历所有分页，累计列表数据
        all_items = []
        seen_names = set()
        page_no = 1
        while True:
            print(f">>> 第 {page_no} 页滚动加载中...")
            self.scroll_page()
            # 如有“加载更多”按钮，优先点击确保本页列表完整
            while self.click_load_more():
                self.scroll_page(pause=1)
            html = self.driver.page_source
            dom_data = self.parse_dom_fallback(html)

            new_count = 0
            for item in dom_data:
                name = item["酒店名称"]
                if name in seen_names:  # 去重跨页
                    continue
                seen_names.add(name)
                all_items.append(item)
                new_count += 1

            print(f"第 {page_no} 页新增 {new_count} 条，累计 {len(all_items)} 条。")

            # 若找不到下一页或下一页不可用则结束
            if not self.click_next_page():
                break
            page_no += 1

        print(f">>> 列表加载完成，总计 {len(all_items)} 条。")

        final_data = all_items

        self.driver.quit()

        # 3. 保存
        if final_data:
            df = pd.DataFrame(final_data)
            df = df.drop_duplicates(subset=['酒店名称'])
            # 确保列顺序，新增查询时间、输入城市列
            cols = ["查询时间", "输入城市", "酒店名称", "最低价格", "评分"]
            df = df.reindex(columns=cols)
            filename = f"{target_city}_最终修复版.csv"
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f"【成功】已保存至: {filename}")
            print(df[['酒店名称', '最低价格', '评分']].head())
        else:
            print("未提取到数据。")


if __name__ == "__main__":
    spider = CtripDeepSpider()
    spider.run()