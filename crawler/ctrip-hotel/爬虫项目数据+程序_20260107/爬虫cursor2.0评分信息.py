import time
import re
import os
import sys
import random
from datetime import date
import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager

# 常用的 User-Agent 列表，模拟真实用户
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
]


class CtripDeepSpider:
    def __init__(self, use_incognito=False):
        """
        初始化爬虫
        :param use_incognito: 是否使用无痕模式（不使用已保存的登录信息，规避账号限制）
        """
        current_dir = os.path.dirname(os.path.abspath(__file__))
        profile_path = os.path.join(current_dir, "Ctrip_Chrome_Profile")
        
        # 随机选择一个 User-Agent
        user_agent = random.choice(USER_AGENTS)
        
        def make_options(use_profile=True, incognito=False):
            opts = Options()
            
            # 无痕模式 - 不使用任何已保存的数据
            if incognito:
                opts.add_argument("--incognito")
                print("🔒 使用无痕模式（访客模式），不会使用已保存的登录信息")
            elif use_profile:
                # 确保 Profile 目录存在
                if not os.path.exists(profile_path):
                    os.makedirs(profile_path)
                # 使用独立的用户数据目录保存登录信息
                opts.add_argument(f"--user-data-dir={profile_path}")
                opts.add_argument("--profile-directory=Default")
            
            # 兼容性参数
            opts.add_argument("--no-sandbox")
            opts.add_argument("--disable-dev-shm-usage")
            
            # 指定本地 Chrome 路径
            chrome_bin = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            if os.path.exists(chrome_bin):
                opts.binary_location = chrome_bin
            
            # 反检测配置
            opts.add_argument('--disable-blink-features=AutomationControlled')
            opts.add_argument(f'--user-agent={user_agent}')
            opts.add_argument('--disable-infobars')
            opts.add_argument('--disable-extensions')
            opts.add_argument('--disable-gpu')
            opts.add_argument('--disable-popup-blocking')
            opts.add_argument('--start-maximized')
            
            # 实验性选项
            opts.add_experimental_option("excludeSwitches", ["enable-automation"])
            opts.add_experimental_option("useAutomationExtension", False)
            
            if not incognito:
                opts.add_experimental_option("prefs", {
                    "credentials_enable_service": True,
                    "profile.password_manager_enabled": True
                })
            
            return opts

        # 检查是否有其他 Chrome 实例占用 profile
        if not use_incognito:
            lock_file = os.path.join(profile_path, "SingletonLock")
            if os.path.exists(lock_file):
                print("=" * 60)
                print("⚠️  检测到 Chrome Profile 被占用！")
                print("请关闭所有 Chrome 浏览器窗口后重试。")
                print("=" * 60)
                try:
                    os.remove(lock_file)
                    print("已尝试清理锁文件...")
                except:
                    pass

        # 根据模式选择配置
        if use_incognito:
            # 无痕模式 - 规避账号限制
            option_variants = [
                ("incognito", make_options(use_profile=False, incognito=True)),
            ]
        else:
            # 正常模式 - 使用保存的登录信息
            option_variants = [
                ("profile_compat", make_options(use_profile=True, incognito=False)),
                ("no_profile", make_options(use_profile=False, incognito=False)),
            ]

        self.driver = None
        last_error = None
        for idx, (label, opts) in enumerate(option_variants, start=1):
            try:
                self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
                if label == "profile_compat":
                    print("✓ 已加载保存的登录信息（如有）")
                elif label == "incognito":
                    print("✓ 无痕模式启动成功，作为访客浏览（无需登录）")
                elif label == "no_profile":
                    print("⚠️  当前使用无用户数据模式，需要重新登录。")
                break
            except Exception as e:
                print(f"第 {idx} 套配置启动 Chrome 失败: {e}")
                last_error = e
                continue
        if not self.driver:
            raise RuntimeError(f"所有配置均启动失败: {last_error}")

        # 注入 JavaScript 隐藏 webdriver 特征
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                Object.defineProperty(navigator, 'languages', {get: () => ['zh-CN', 'zh', 'en']});
                window.chrome = {runtime: {}};
            """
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

    def close_popup(self):
        """关闭当前打开的弹窗"""
        # 首先尝试按 ESC 键关闭
        try:
            self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            time.sleep(0.8)
        except:
            pass
        
        # 尝试点击关闭按钮
        close_selectors = [
            # 携程特定的关闭按钮
            'div[class*="close"]',
            'span[class*="close"]',
            'i[class*="close"]',
            'svg[class*="close"]',
            '*[class*="Close"]',
            # 通用关闭按钮
            'button[aria-label="关闭"]',
            'div[class*="modal"] button[class*="close"]',
            'div[class*="popup"] button[class*="close"]',
            'div[class*="dialog"] button[class*="close"]',
            # X 图标
            '*[class*="icon-close"]',
            '*[class*="iconClose"]',
        ]
        
        for sel in close_selectors:
            try:
                els = self.driver.find_elements(By.CSS_SELECTOR, sel)
                for el in els:
                    if el.is_displayed():
                        try:
                            self.driver.execute_script("arguments[0].click();", el)
                            time.sleep(0.5)
                            return True
                        except:
                            continue
            except:
                continue
        
        # 最后尝试点击遮罩层关闭
        try:
            masks = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="mask"], div[class*="overlay"]')
            for mask in masks:
                if mask.is_displayed():
                    self.driver.execute_script("arguments[0].click();", mask)
                    time.sleep(0.5)
                    return True
        except:
            pass
        
        # 再按一次 ESC
        try:
            self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            time.sleep(0.5)
        except:
            pass
        
        return False

    def extract_hotel_intro(self, card_element):
        """
        点击酒店卡片的"查看更多"按钮，从弹窗中提取开业时间和客房数
        返回: (开业时间, 客房数)
        """
        opening_year = "N/A"
        room_count = "N/A"
        
        try:
            # 方法1：在卡片内查找"查看更多"
            clicked = False
            
            # 使用多种方式查找"查看更多"按钮
            try:
                # 先尝试在卡片内找
                intro_xpaths = [
                    './/a[contains(text(), "查看更多")]',
                    './/span[contains(text(), "查看更多")]',
                    './/*[contains(text(), "查看更多")]',
                ]
                for xpath in intro_xpaths:
                    els = card_element.find_elements(By.XPATH, xpath)
                    for el in els:
                        if el.is_displayed():
                            self.driver.execute_script("arguments[0].click();", el)
                            time.sleep(2)
                            clicked = True
                            break
                    if clicked:
                        break
            except:
                pass
            
            # 方法2：如果卡片内找不到，在整个页面查找当前可见的"查看更多"
            if not clicked:
                try:
                    # 获取卡片位置
                    card_rect = card_element.rect
                    card_y = card_rect['y']
                    
                    # 在页面中查找所有"查看更多"链接
                    all_links = self.driver.find_elements(By.XPATH, "//*[contains(text(), '查看更多')]")
                    for link in all_links:
                        if link.is_displayed():
                            link_rect = link.rect
                            # 检查链接是否在卡片附近（垂直距离在200px内）
                            if abs(link_rect['y'] - card_y) < 200:
                                self.driver.execute_script("arguments[0].click();", link)
                                time.sleep(2)
                                clicked = True
                                break
                except:
                    pass
            
            if not clicked:
                return opening_year, room_count
            
            # 等待弹窗加载并解析内容
            time.sleep(1)
            popup_html = self.driver.page_source
            soup = BeautifulSoup(popup_html, 'html.parser')
            
            # 查找弹窗内容 - 携程的弹窗通常包含特定class
            popup_text = ""
            popup_selectors = [
                'div[class*="hotelIntro"]',
                'div[class*="HotelIntro"]',
                'div[class*="hotel-intro"]',
                'div[class*="modal"]',
                'div[class*="popup"]',
                'div[class*="dialog"]',
                'div[class*="layer"]',
                'div[class*="Popup"]',
                'div[class*="Modal"]',
            ]
            
            for sel in popup_selectors:
                popups = soup.select(sel)
                for popup in popups:
                    text = popup.get_text(" ", strip=True)
                    if "开业" in text or "客房" in text:
                        popup_text = text
                        break
                if popup_text:
                    break
            
            if not popup_text:
                popup_text = soup.get_text(" ", strip=True)
            
            # 提取开业时间 - 匹配 "开业：2023" 或 "开业: 2023"
            year_patterns = [
                r'开业[：:]\s*(\d{4})',
                r'开业时间[：:]\s*(\d{4})',
                r'(\d{4})\s*年\s*开业',
                r'(\d{4})年开业',
            ]
            for pattern in year_patterns:
                match = re.search(pattern, popup_text)
                if match:
                    opening_year = match.group(1)
                    break
            
            # 提取客房数 - 匹配 "客房数：95" 或 "客房数: 95"
            room_patterns = [
                r'客房数[：:]\s*(\d+)',
                r'(\d+)\s*间\s*客房',
                r'房间数[：:]\s*(\d+)',
                r'共\s*(\d+)\s*间',
                r'客房[：:]\s*(\d+)',
            ]
            for pattern in room_patterns:
                match = re.search(pattern, popup_text)
                if match:
                    room_count = match.group(1)
                    break
            
            # 关闭弹窗
            self.close_popup()
            time.sleep(0.5)
            
        except Exception as e:
            print(f"提取酒店简介失败: {e}")
            self.close_popup()
        
        return opening_year, room_count

    def extract_rating_details(self, card_element):
        """
        点击评分区域，从弹窗中提取四项细分评分
        返回: (卫生评分, 设施评分, 环境评分, 服务评分)
        """
        hygiene = "N/A"
        facility = "N/A"
        environment = "N/A"
        service = "N/A"
        
        try:
            clicked = False
            
            # 方法1：在卡片内查找评分/点评链接
            rating_xpaths = [
                './/a[contains(text(), "条点评")]',
                './/span[contains(text(), "条点评")]',
                './/*[contains(text(), "条点评")]',
                './/a[contains(text(), "点评")]',
                './/*[contains(@class, "score")]',
                './/*[contains(@class, "rating")]',
            ]
            
            try:
                for xpath in rating_xpaths:
                    els = card_element.find_elements(By.XPATH, xpath)
                    for el in els:
                        if el.is_displayed():
                            el_text = el.text
                            # 确保是评分相关的元素
                            if "点评" in el_text or re.search(r'\d+\.\d', el_text):
                                self.driver.execute_script("arguments[0].click();", el)
                                time.sleep(2)
                                clicked = True
                                break
                    if clicked:
                        break
            except:
                pass
            
            # 方法2：查找卡片附近的评分区域
            if not clicked:
                try:
                    card_rect = card_element.rect
                    card_y = card_rect['y']
                    
                    # 查找包含"条点评"的元素
                    review_links = self.driver.find_elements(By.XPATH, "//*[contains(text(), '条点评')]")
                    for link in review_links:
                        if link.is_displayed():
                            link_rect = link.rect
                            if abs(link_rect['y'] - card_y) < 200:
                                self.driver.execute_script("arguments[0].click();", link)
                                time.sleep(2)
                                clicked = True
                                break
                except:
                    pass
            
            # 方法3：查找评分数字（如4.7）附近的可点击元素
            if not clicked:
                try:
                    card_rect = card_element.rect
                    card_y = card_rect['y']
                    
                    # 查找显示评分的元素（包含X.X格式的数字）
                    score_els = self.driver.find_elements(By.XPATH, "//*[contains(@class, 'score') or contains(@class, 'rating') or contains(@class, 'comment')]")
                    for el in score_els:
                        if el.is_displayed():
                            el_rect = el.rect
                            if abs(el_rect['y'] - card_y) < 200:
                                self.driver.execute_script("arguments[0].click();", el)
                                time.sleep(2)
                                clicked = True
                                break
                except:
                    pass
            
            if not clicked:
                return hygiene, facility, environment, service
            
            # 等待弹窗加载并解析内容
            time.sleep(1)
            popup_html = self.driver.page_source
            soup = BeautifulSoup(popup_html, 'html.parser')
            
            # 查找弹窗内容
            popup_text = soup.get_text(" ", strip=True)
            
            # 提取四项评分 - 匹配 "卫生 4.7" 或 "卫生：4.7" 或 "卫生4.7"
            rating_patterns = {
                '卫生': r'卫生[：:\s]*(\d+\.?\d*)',
                '设施': r'设施[：:\s]*(\d+\.?\d*)',
                '环境': r'环境[：:\s]*(\d+\.?\d*)',
                '服务': r'服务[：:\s]*(\d+\.?\d*)',
            }
            
            for key, pattern in rating_patterns.items():
                match = re.search(pattern, popup_text)
                if match:
                    score = match.group(1)
                    if key == '卫生':
                        hygiene = score
                    elif key == '设施':
                        facility = score
                    elif key == '环境':
                        environment = score
                    elif key == '服务':
                        service = score
            
            # 关闭弹窗
            self.close_popup()
            time.sleep(0.5)
            
        except Exception as e:
            print(f"提取评分详情失败: {e}")
            self.close_popup()
        
        return hygiene, facility, environment, service

    def get_hotel_cards_elements(self):
        """获取页面上所有酒店卡片的Selenium元素"""
        card_selectors = [
            'div[class*="hotelCard"]',
            'div[class*="hotel-card"]',
            'div[class*="HotelCard"]',
            'li[class*="hotel"]',
            'div[class*="list-card"]',
            'div[class*="hotel-item"]',
        ]
        
        for sel in card_selectors:
            cards = self.driver.find_elements(By.CSS_SELECTOR, sel)
            if cards:
                return cards
        
        # 兜底：尝试更通用的选择器
        cards = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="card"], li[class*="item"]')
        return [c for c in cards if "¥" in c.text]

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
                    "评分": score,
                    # 新增字段，初始为 N/A，后续通过弹窗获取
                    "开业时间": "N/A",
                    "客房数": "N/A",
                    "卫生评分": "N/A",
                    "设施评分": "N/A",
                    "环境评分": "N/A",
                    "服务评分": "N/A",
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
        print("=" * 60)
        print("📌 操作步骤：")
        print("   1. 如果未登录，请先扫码登录（登录信息会自动保存，下次无需重复登录）")
        print("   2. 在搜索框输入目标城市并搜索")
        print("   3. 等待酒店列表加载完成")
        print("   4. 按回车键开始爬取")
        print("=" * 60)

        input(">>> 准备就绪后，按回车开始: ")

        # 遍历所有分页，累计列表数据
        all_items = []
        seen_names = set()
        page_no = 1
        while True:
            print(f">>> 第 {page_no} 页滚动加载中...")
            self.scroll_page()
            # 如有"加载更多"按钮，优先点击确保本页列表完整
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
        
        # 第二阶段：逐个酒店获取详细信息（开业时间、客房数、细分评分）
        print("=" * 60)
        print(">>> 开始获取每个酒店的详细信息（开业时间、客房数、细分评分）...")
        print(">>> 此过程需要逐个点击弹窗，可能需要较长时间，请耐心等待。")
        print("=" * 60)
        
        # 回到第一页重新开始遍历
        self.driver.get(self.driver.current_url.split("?")[0] + "?" + self.driver.current_url.split("?")[-1].split("&page=")[0])
        time.sleep(3)
        
        # 创建一个酒店名称到数据的映射，便于更新
        name_to_item = {item["酒店名称"]: item for item in all_items}
        processed_names = set()
        
        page_no = 1
        while True:
            print(f">>> 第 {page_no} 页详细信息获取中...")
            self.scroll_page(max_round=50, pause=1)
            
            # 获取当前页面的酒店卡片元素
            card_elements = self.get_hotel_cards_elements()
            print(f"    找到 {len(card_elements)} 个酒店卡片")
            
            for idx, card in enumerate(card_elements):
                try:
                    # 获取酒店名称用于匹配
                    card_text = card.text
                    matched_name = None
                    for name in name_to_item:
                        if name in card_text and name not in processed_names:
                            matched_name = name
                            break
                    
                    if not matched_name:
                        continue
                    
                    print(f"    [{idx+1}/{len(card_elements)}] 处理: {matched_name[:20]}...")
                    
                    # 滚动到该卡片可见位置
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", card)
                    time.sleep(0.5)
                    
                    # 获取酒店简介信息
                    opening_year, room_count = self.extract_hotel_intro(card)
                    name_to_item[matched_name]["开业时间"] = opening_year
                    name_to_item[matched_name]["客房数"] = room_count
                    
                    time.sleep(0.5)
                    
                    # 重新获取卡片元素（因为弹窗可能改变了DOM）
                    card_elements_new = self.get_hotel_cards_elements()
                    card_new = None
                    for c in card_elements_new:
                        if matched_name in c.text:
                            card_new = c
                            break
                    
                    if card_new:
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", card_new)
                        time.sleep(0.5)
                        
                        # 获取评分详情
                        hygiene, facility, environment, service = self.extract_rating_details(card_new)
                        name_to_item[matched_name]["卫生评分"] = hygiene
                        name_to_item[matched_name]["设施评分"] = facility
                        name_to_item[matched_name]["环境评分"] = environment
                        name_to_item[matched_name]["服务评分"] = service
                    
                    processed_names.add(matched_name)
                    print(f"        开业: {opening_year}, 客房: {room_count}, 卫生: {hygiene}, 设施: {facility}, 环境: {environment}, 服务: {service}")
                    
                    time.sleep(1)  # 防止操作过快
                    
                except Exception as e:
                    print(f"    处理酒店卡片失败: {e}")
                    continue
            
            # 检查是否还有未处理的酒店，如果所有酒店都处理完了就结束
            if len(processed_names) >= len(all_items):
                print(f">>> 所有 {len(all_items)} 个酒店详细信息获取完成。")
                break
            
            # 尝试翻页继续处理
            if not self.click_next_page():
                print(f">>> 无法翻页，已处理 {len(processed_names)}/{len(all_items)} 个酒店。")
                break
            page_no += 1
        
        print(f">>> 详细信息获取完成，成功处理 {len(processed_names)}/{len(all_items)} 个酒店。")

        final_data = all_items

        self.driver.quit()

        # 3. 保存
        if final_data:
            df = pd.DataFrame(final_data)
            df = df.drop_duplicates(subset=['酒店名称'])
            # 确保列顺序，包含新增的7个字段
            cols = [
                "查询时间", "输入城市", "酒店名称", "最低价格", "评分",
                "开业时间", "客房数", "卫生评分", "设施评分", "环境评分", "服务评分"
            ]
            df = df.reindex(columns=cols)
            filename = f"{target_city}_详细信息版.csv"
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f"【成功】已保存至: {filename}")
            print(df[['酒店名称', '最低价格', '评分', '开业时间', '客房数']].head())
            
            # 统计详细信息获取情况
            intro_count = df[df['开业时间'] != 'N/A'].shape[0]
            rating_count = df[df['卫生评分'] != 'N/A'].shape[0]
            print(f"\n>>> 详细信息统计:")
            print(f"    - 获取到开业时间/客房数: {intro_count}/{len(df)} 条")
            print(f"    - 获取到细分评分: {rating_count}/{len(df)} 条")
        else:
            print("未提取到数据。")


if __name__ == "__main__":
    print("=" * 60)
    print("携程酒店信息爬虫 v2.0")
    print("=" * 60)
    
    # 支持命令行参数：--incognito 或 --login
    # 用法：python 爬虫cursor2.0评分信息.py --incognito
    #       python 爬虫cursor2.0评分信息.py --login
    
    mode = None
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ['--incognito', '-i', '2']:
            mode = "2"
            print("命令行参数: 使用无痕模式")
        elif arg in ['--login', '-l', '1']:
            mode = "1"
            print("命令行参数: 使用登录模式")
        elif arg in ['--clear', '-c', '3']:
            mode = "3"
            print("命令行参数: 清除登录信息")
    
    # 如果没有命令行参数，交互式选择
    if mode is None:
        print("\n请选择运行模式：")
        print("  1. 登录模式 - 使用保存的账号登录（需要首次扫码，后续免登录）")
        print("  2. 无痕模式 - 访客模式浏览（无需登录，规避账号限制）")
        print("  3. 清除登录信息 - 删除保存的登录数据后以无痕模式运行")
        print("\n命令行用法：python 爬虫cursor2.0评分信息.py --incognito")
        print()
        
        try:
            mode = input("请输入选项 (1/2/3，默认2): ").strip()
        except EOFError:
            mode = "2"  # 非交互模式默认使用无痕
    
    if not mode:
        mode = "2"  # 默认无痕模式
    
    if mode == "3":
        # 清除登录信息
        current_dir = os.path.dirname(os.path.abspath(__file__))
        profile_path = os.path.join(current_dir, "Ctrip_Chrome_Profile")
        if os.path.exists(profile_path):
            import shutil
            try:
                shutil.rmtree(profile_path)
                print(f"✓ 已清除登录信息: {profile_path}")
            except Exception as e:
                print(f"⚠️ 清除失败: {e}")
        else:
            print("没有找到保存的登录信息。")
        mode = "2"  # 然后以无痕模式运行
    
    use_incognito = (mode != "1")
    
    if use_incognito:
        print("\n>>> 以无痕模式启动（访客模式，无需登录）...")
    else:
        print("\n>>> 以登录模式启动（使用保存的账号信息）...")
    
    spider = CtripDeepSpider(use_incognito=use_incognito)
    spider.run()