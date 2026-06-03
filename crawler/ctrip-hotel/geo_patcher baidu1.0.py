import os
import re
import time
from typing import Dict, Tuple

import pandas as pd
import requests


class BaiduApiPatcher:
    """
    读取酒店清单 CSV，为每一行补充经度/纬度两列。

    约定：
    - 酒店名称列名：默认 "酒店名称"（可通过参数覆盖）
    - 城市列名：默认 "输入城市"（可通过参数覆盖）
    - 若 CSV 中已有经度/纬度列，将在缺失时补齐；若没有则自动新增到末尾。
    """

    def __init__(self, ak: str, default_city: str = ""):
        self.ak = ak
        self.default_city = default_city
        self.base_url = "https://api.map.baidu.com/geocoding/v3/"
        # 简单缓存，避免同名酒店重复请求
        self.cache: Dict[Tuple[str, str], Tuple[str, str]] = {}

    def clean_name(self, name: str) -> str:
        """去噪酒店名，减少搜索失败率。"""
        # 1) 移除括号及内容
        name = re.sub(r"[\(（].*?[\)）]", "", name)
        # 2) 移除常见冗余地名前缀
        redundant_words = [
            "南平市",
            "南平",
            "建阳区",
            "建阳",
            "福建省",
            "福建",
        ]
        for word in redundant_words:
            name = name.replace(word, "")
        return name.strip()

    def get_location(self, address: str, city: str = "") -> Tuple[str, str]:
        """调用百度 API 获取坐标，失败时返回 ('N/A', 'N/A')."""
        params = {
            "address": address,
            "city": city,
            "output": "json",
            "ak": self.ak,
        }
        try:
            resp = requests.get(self.base_url, params=params, timeout=5)
            data = resp.json()
            if data.get("status") == 0:
                location = data["result"]["location"]
                # 百度返回 lng(经度)、lat(纬度)
                return str(location["lat"]), str(location["lng"])
            if data.get("status") != 1:
                print(f" (百度错误码: {data.get('status')})", end="")
        except Exception:
            pass
        return "N/A", "N/A"

    def _should_fill(self, value: str) -> bool:
        return pd.isna(value) or str(value) in {"N/A", "", "nan"}

    def run(
        self,
        csv_file: str,
        *,
        name_column: str = "酒店名称",
        city_column: str = "输入城市",
        output_file: str | None = None,
    ) -> None:
        print(f"正在读取文件: {csv_file}")
        try:
            df = pd.read_csv(csv_file)
        except Exception as e:
            print(f"❌ 读取 CSV 失败: {e}")
            return

        if name_column not in df.columns:
            print(f"❌ 找不到酒店名称列: {name_column}")
            return
        if city_column not in df.columns:
            print(f"⚠️ 未找到城市列: {city_column}，将使用默认城市: {self.default_city or '（未设置）'}")

        # 初始化列（放到末尾，便于查看）
        if "经度" not in df.columns:
            df["经度"] = "N/A"
        if "纬度" not in df.columns:
            df["纬度"] = "N/A"

        total = len(df)
        success = 0
        print(f">>> 启动百度 API 补全 (Key: {self.ak[:6]}***)，共 {total} 条")

        for idx, row in df.iterrows():
            if not self._should_fill(row["纬度"]):
                continue

            hotel_name = str(row.get(name_column, "")).strip()
            if not hotel_name:
                print(f"[{idx + 1}/{total}] 空酒店名，跳过")
                continue

            city = str(row.get(city_column, "")).strip()
            city = city or self.default_city
            core_name = self.clean_name(hotel_name)
            if len(core_name) < 2:
                print(f"[{idx + 1}/{total}] 名称过短({core_name})，跳过")
                continue

            # 优先使用城市 + 名称 提升准确率
            search_address = f"{city}{core_name}" if city else core_name
            cache_key = (city, core_name)
            lat, lon = self.cache.get(cache_key, ("N/A", "N/A"))

            print(f"[{idx + 1}/{total}] 搜: {search_address} ... ", end="", flush=True)
            if lat == "N/A":
                lat, lon = self.get_location(search_address, city=city)
            if lat == "N/A" and city:
                # 回退：只用名称再试一次
                lat, lon = self.get_location(core_name, city=city)
            if lat == "N/A" and not city and self.default_city:
                lat, lon = self.get_location(search_address, city=self.default_city)

            if lat != "N/A":
                self.cache[cache_key] = (lat, lon)
                df.at[idx, "纬度"] = lat
                df.at[idx, "经度"] = lon
                success += 1
                print(f"✅ ({lat}, {lon})")
            else:
                print("❌")

            # 友好限流
            time.sleep(0.05)

        # 确保经纬度列在末尾
        other_cols = [c for c in df.columns if c not in ("经度", "纬度")]
        df = df[other_cols + ["经度", "纬度"]]

        if not output_file:
            output_file = csv_file.replace(".csv", "_带坐标.csv")
        df.to_csv(output_file, index=False, encoding="utf-8-sig")

        print("\n" + "=" * 50)
        print(f"🎉 任务完成！成功补全: {success} / {total}")
        print(f"文件已保存: {output_file}")
        print("=" * 50)


if __name__ == "__main__":
    # 1) 替换为你的百度 AK
    BAIDU_AK = os.getenv("BAIDU_AK", "YOUR_BAIDU_AK")
    # 2) 需要处理的 CSV 文件（默认处理当前目录下的酒店清单）
    TARGET_CSV = "酒店清单汇总.csv"

    if os.path.exists(TARGET_CSV):
        patcher = BaiduApiPatcher(BAIDU_AK, default_city="")
        patcher.run(TARGET_CSV)
    else:
        print(f"❌ 找不到文件: {TARGET_CSV}")