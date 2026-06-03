import pandas as pd
import requests
import time
import os


class GaodeGeoPatcher:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://restapi.amap.com/v3/geocode/geo"

    def get_location(self, address, city=None):
        """
        调用高德 Web 服务 API 获取经纬度
        """
        params = {
            'key': self.api_key,
            'address': address,
            'city': city,
            'output': 'json'
        }

        try:
            response = requests.get(self.base_url, params=params, timeout=5)
            data = response.json()

            # status为1表示请求成功，count>0表示找到了结果
            if data.get('status') == '1' and int(data.get('count', 0)) > 0:
                # 高德返回格式为 "经度,纬度" (例如 118.123,27.123)
                location = data['geocodes'][0]['location']
                lon, lat = location.split(',')
                return lat, lon
            else:
                return "N/A", "N/A"

        except Exception as e:
            print(f"请求失败: {e}")
            return "N/A", "N/A"

    def run(self, csv_file):
        print(f"正在读取文件: {csv_file}")
        try:
            df = pd.read_csv(csv_file)
        except Exception as e:
            print(f"❌ 读取 CSV 失败: {e}")
            return

        # 初始化列
        if '纬度' not in df.columns: df['纬度'] = "N/A"
        if '经度' not in df.columns: df['经度'] = "N/A"

        print(">>> 启动高德 API 极速补全...")
        print(">>> 预计速度：每秒 5-10 条 (比浏览器快 100 倍)")

        success_count = 0
        total = len(df)

        # 智能推测城市（根据文件名或内容）
        default_city = "南平市"
        if "武夷" in csv_file: default_city = "南平市"  # 武夷山属于南平管辖，填大市范围更广

        for index, row in df.iterrows():
            # 只处理没坐标的数据
            if pd.isna(row['纬度']) or row['纬度'] in ["N/A", "", "nan"]:
                hotel_name = str(row['酒店名称']).strip()

                # 过滤脏数据
                if "价格" in hotel_name or len(hotel_name) < 2: continue

                # 构造查询地址：城市 + 酒店名 (提高准确率)
                # 高德建议 address 字段尽可能详细
                query_address = f"{default_city}{hotel_name}"

                print(f"[{index + 1}/{total}] 查询: {query_address} ... ", end="", flush=True)

                lat, lon = self.get_location(query_address, city=default_city)

                if lat != "N/A":
                    print(f"✅ ({lat}, {lon})")
                    df.at[index, '纬度'] = lat
                    df.at[index, '经度'] = lon
                    success_count += 1
                else:
                    # 失败重试：尝试去掉分店名再搜一次
                    if "(" in hotel_name or "（" in hotel_name:
                        short_name = hotel_name.split('(')[0].split('（')[0]
                        print(f" -> 重试: {short_name} ... ", end="", flush=True)
                        lat, lon = self.get_location(f"{default_city}{short_name}", city=default_city)
                        if lat != "N/A":
                            print(f"✅")
                            df.at[index, '纬度'] = lat
                            df.at[index, '经度'] = lon
                            success_count += 1
                        else:
                            print("❌")
                    else:
                        print("❌")

                # 高德个人开发者限制 QPS (每秒并发)，稍作休眠更安全
                time.sleep(0.1)

        # 保存结果
        output_file = csv_file.replace(".csv", "_高德坐标版.csv")
        df.to_csv(output_file, index=False, encoding='utf-8-sig')

        print("\n" + "=" * 50)
        print(f"🎉 任务完成！")
        print(f"成功补全: {success_count} 条")
        print(f"文件保存为: {output_file}")
        print("=" * 50)


if __name__ == "__main__":
    # 1. 填入您的 Key
    AMAP_KEY = os.getenv("AMAP_KEY", "YOUR_AMAP_KEY")

    # 2. 确认文件名正确
    TARGET_CSV = "南平市建阳区黄坑镇_2026-02-18_完整数据.csv"

    if os.path.exists(TARGET_CSV):
        patcher = GaodeGeoPatcher(AMAP_KEY)
        patcher.run(TARGET_CSV)
    else:
        print(f"❌ 找不到文件: {TARGET_CSV}")
        print("请将 CSV 文件放到代码同一目录下。")