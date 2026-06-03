import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd
import requests


class GaodeApiPatcher:
    """
    读取酒店清单 CSV，为每一行补充经度/纬度两列。

    约定：
    - 酒店名称列名：默认 "酒店名称"（可通过参数覆盖）
    - 城市列名：默认 "输入城市"（可通过参数覆盖）
    - 若 CSV 中已有经度/纬度列，将在缺失时补齐；若没有则自动新增到末尾。
    """

    def __init__(self, key: str, default_city: str = ""):
        self.key = key
        self.default_city = default_city
        self.base_url = "https://restapi.amap.com/v3/geocode/geo"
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
        """调用高德 API 获取坐标，失败时返回 ('N/A', 'N/A')."""
        params = {
            "address": address,
            "city": city,
            "output": "JSON",
            "key": self.key,
        }
        try:
            resp = requests.get(self.base_url, params=params, timeout=5)
            data = resp.json()
            if str(data.get("status")) == "1":
                geocodes = data.get("geocodes") or []
                if geocodes:
                    loc_str = geocodes[0].get("location", "")
                    if "," in loc_str:
                        lon, lat = loc_str.split(",", 1)
                        # 高德返回 "经度,纬度"
                        return lat, lon
            else:
                info = data.get("info") or ""
                info_code = data.get("infocode") or ""
                print(f" (高德返回: {info or '未知错误'} code={info_code})", end="")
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
        save_every: int = 200,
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
        if not output_file:
            output_file = csv_file.replace(".csv", "_带坐标2.0.csv")
        output_path = Path(output_file)
        save_every = max(1, int(save_every))

        def save_progress(tag: str = "") -> None:
            """保存当前进度，保证经纬度列在末尾。"""
            other_cols = [c for c in df.columns if c not in ("经度", "纬度")]
            ordered = df[other_cols + ["经度", "纬度"]]
            ordered.to_csv(output_path, index=False, encoding="utf-8-sig")
            if tag:
                print(f"\n💾 已保存进度({tag}): {output_path}")

        # 仅处理仍需填充的行，避免重复请求
        need_fill_mask = df["纬度"].apply(self._should_fill)
        remaining = int(need_fill_mask.sum())
        if remaining == 0:
            print("✅ 没有需要补全的行，直接退出。")
            return

        print(
            f">>> 启动高德 API 补全 (Key: {self.key[:6]}***)，共 {total} 条，待补全 {remaining} 条"
        )

        try:
            for idx, row in df.loc[need_fill_mask].iterrows():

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

                print(
                    f"[{idx + 1}/{total}] 搜: {search_address} ... ",
                    end="",
                    flush=True,
                )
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

                # 定期保存进度
                if (idx + 1) % save_every == 0 or success % save_every == 0:
                    save_progress(f"第{idx + 1}行/成功{success}")

                # 友好限流
                time.sleep(0.05)
        except KeyboardInterrupt:
            print("\n⚠️ 捕获到中断信号，正在保存已完成数据...")
            save_progress("中断保存")
            raise
        finally:
            save_progress("最终")

        print("\n" + "=" * 50)
        print(f"🎉 任务完成！成功补全: {success} / {total}")
        print(f"文件已保存: {output_path}")
        print("=" * 50)


if __name__ == "__main__":
    # 1) 替换为你的高德 Key
    GAODE_KEY = os.getenv("AMAP_KEY", "YOUR_AMAP_KEY")
    # 2) CSV 文件名，可通过命令行传入；默认找与脚本同目录下的文件
    script_dir = Path(__file__).resolve().parent
    # 默认读取清洗后的合并文件
    default_name = "merged_cleaned.csv"
    cli_arg = Path(sys.argv[1]) if len(sys.argv) > 1 else None

    candidates = []
    if cli_arg:
        candidates.append(cli_arg)
        candidates.append(script_dir / cli_arg.name)
    candidates.append(script_dir / default_name)
    candidates.append(Path.cwd() / default_name)

    target_path = next((p for p in candidates if p.exists()), None)

    if target_path:
        patcher = GaodeApiPatcher(GAODE_KEY, default_city="")
        patcher.run(str(target_path))
    else:
        print(f"❌ 找不到文件，尝试过: {', '.join(str(p) for p in candidates)}")