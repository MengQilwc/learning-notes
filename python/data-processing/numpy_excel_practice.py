import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random

# 设置随机种子，保证结果可重现
np.random.seed(42)
random.seed(42)

def generate_sample_data(num_rows=100):
    """
    生成用于numpy练习的示例数据
    """
    print("生成示例数据...")
    
    # 生成日期数据
    start_date = datetime(2024, 1, 1)
    dates = [start_date + timedelta(days=i) for i in range(num_rows)]
    
    # 使用numpy生成各种数值数据
    # 温度数据：均值20度，标准差5度的正态分布
    temperatures = np.random.normal(20, 5, num_rows)
    temperatures = np.round(temperatures, 1)  # 保留1位小数
    
    # 湿度数据：50-90之间的均匀分布整数
    humidity = np.random.randint(50, 91, num_rows)
    
    # 降水量：大部分为0，小部分有降水
    precipitation = np.random.choice([0, 0, 0, 0, 0, 0.5, 1, 2, 5, 10], size=num_rows)
    
    # 风速：0-10之间的均匀分布浮点数
    wind_speed = np.random.uniform(0, 10, num_rows)
    wind_speed = np.round(wind_speed, 1)
    
    # 空气质量指数：正态分布，均值75，标准差30，但限制在0-500之间
    aqi = np.random.normal(75, 30, num_rows)
    aqi = np.clip(aqi, 0, 500)  # 限制范围
    aqi = np.round(aqi).astype(int)  # 转为整数
    
    # 创建DataFrame
    data = {
        '日期': dates,
        '温度(°C)': temperatures,
        '湿度(%)': humidity,
        '降水量(mm)': precipitation,
        '风速(m/s)': wind_speed,
        'AQI': aqi
    }
    
    return pd.DataFrame(data)

def save_to_excel(df, filename='numpy_practice_data.xlsx'):
    """
    将数据保存到Excel文件
    """
    df.to_excel(filename, index=False)
    print(f"数据已保存到 {filename}")

def demonstrate_numpy_operations(df):
    """
    展示numpy的基本操作示例
    """
    print("\n=== Numpy基本操作演示 ===")
    
    # 将DataFrame的数值列转换为numpy数组
    temp_array = df['温度(°C)'].values
    humidity_array = df['湿度(%)'].values
    
    print(f"\n1. 温度数据类型: {temp_array.dtype}")
    print(f"2. 温度数据形状: {temp_array.shape}")
    
    # 基本统计
    print(f"\n3. 温度统计:")
    print(f"   平均值: {np.mean(temp_array):.2f}°C")
    print(f"   中位数: {np.median(temp_array):.2f}°C")
    print(f"   最大值: {np.max(temp_array):.2f}°C")
    print(f"   最小值: {np.min(temp_array):.2f}°C")
    print(f"   标准差: {np.std(temp_array):.2f}°C")
    
    # 数组运算
    print(f"\n4. 数组运算示例:")
    # 温度转换：摄氏度转华氏度
    fahrenheit = (temp_array * 9/5) + 32
    print(f"   摄氏度转华氏度 (前5个): {fahrenheit[:5].round(2)}")
    
    # 布尔索引
    hot_days = temp_array > 25
    print(f"\n5. 高温天数 (>25°C): {np.sum(hot_days)}")
    
    # 相关性计算
    correlation = np.corrcoef(temp_array, humidity_array)[0, 1]
    print(f"\n6. 温度与湿度的相关性: {correlation:.3f}")
    
    # 数据排序
    sorted_temp = np.sort(temp_array)
    print(f"\n7. 排序后的温度 (前5个): {sorted_temp[:5].round(2)}")
    print(f"   排序后的温度 (后5个): {sorted_temp[-5:].round(2)}")
    
    # 数组形状操作
    reshaped_temp = temp_array.reshape(10, 10)  # 假设100行数据
    print(f"\n8. 重塑后的数组形状: {reshaped_temp.shape}")
    
    # 条件筛选
    high_humidity_high_temp = (humidity_array > 80) & (temp_array > 22)
    print(f"\n9. 高湿度(>80%)且高温(>22°C)的天数: {np.sum(high_humidity_high_temp)}")

def main():
    print("=== Numpy练习数据生成器 ===")
    
    # 生成示例数据
    df = generate_sample_data()
    
    # 保存到Excel
    save_to_excel(df)
    
    # 显示数据预览
    print("\n数据预览:")
    print(df.head())
    
    # 演示numpy操作
    demonstrate_numpy_operations(df)
    
    print("\n=== 练习建议 ===")
    print("1. 尝试计算其他统计指标")
    print("2. 使用numpy进行数据过滤和转换")
    print("3. 创建数据可视化图表")
    print("4. 尝试不同的数组操作和广播功能")

if __name__ == "__main__":
    main()