import backtrader as bt
import datetime
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib

# 强制使用非交互式后端，确保可以保存图片而不会报错
matplotlib.use('Agg')
import matplotlib.pyplot as plt


# ------------------------------------------
# 1. 策略类定义 (Strategy Class)
# ------------------------------------------
class SmaCrossStrategy(bt.Strategy):
    params = (
        ('fast_period', 10),
        ('slow_period', 30),
    )

    def log(self, txt, dt=None):
        dt = dt or self.datas[0].datetime.date(0)
        print(f'{dt.isoformat()}, {txt}')

    def __init__(self):
        self.dataclose = self.datas[0].close
        self.fast_sma = bt.indicators.SimpleMovingAverage(
            self.datas[0], period=self.params.fast_period)
        self.slow_sma = bt.indicators.SimpleMovingAverage(
            self.datas[0], period=self.params.slow_period)
        self.crossover = bt.indicators.CrossOver(self.fast_sma, self.slow_sma)

    def next(self):
        if not self.position:
            if self.crossover > 0:
                self.log(f'买入信号: 价格 {self.dataclose[0]:.2f}')
                self.buy()
        else:
            if self.crossover < 0:
                self.log(f'卖出信号: 价格 {self.dataclose[0]:.2f}')
                self.close()


# ------------------------------------------
# 2. 执行脚本 (Main Execution)
# ------------------------------------------
if __name__ == '__main__':
    cerebro = bt.Cerebro()
    cerebro.addstrategy(SmaCrossStrategy)

    # --- 添加分析器 (Analyzers) ---
    # 这就像给赛车装上仪表盘，能看到更详细的性能指标
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='mySharpe')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='myDrawDown')

    # --- 数据获取 (包含模拟数据逻辑) ---
    print("正在准备数据...")


    def get_data_safe(ticker, start, end):
        try:
            print(f"尝试从 Yahoo Finance 下载 {ticker}...")
            df = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=True)
            if df.empty: raise ValueError("下载为空")
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            return df
        except Exception as e:
            print(f"\n[警告] 下载失败: {e}")
            print("[操作] 切换到‘牛市模拟数据’模式。")
            dates = pd.date_range(start=start, end=end)
            N = len(dates)
            np.random.seed(42)
            # 构造更强劲的牛市趋势，配合波动
            trend = np.linspace(0, 150, N)
            cycle = 30 * np.sin(np.linspace(0, 4 * np.pi, N))
            noise = np.cumsum(np.random.randn(N))
            prices = 100 + trend + cycle + noise
            prices = np.maximum(prices, 10)

            df_mock = pd.DataFrame({
                'Open': prices, 'High': prices + 2, 'Low': prices - 2, 'Close': prices, 'Volume': 1000000
            }, index=dates)
            df_mock.index.name = 'Date'
            return df_mock


    dataframe = get_data_safe('AAPL', '2020-01-01', '2023-12-30')
    data = bt.feeds.PandasData(dataname=dataframe)
    cerebro.adddata(data)

    start_cash = 100000.0
    cerebro.broker.setcash(start_cash)
    cerebro.broker.setcommission(commission=0.0005)

    print(f'初始资金: {start_cash:.2f}')

    # 运行回测并获取结果
    results = cerebro.run()
    strat = results[0]  # 获取第一个策略实例

    # --- 输出详细指标 ---
    end_cash = cerebro.broker.getvalue()
    profit = end_cash - start_cash

    print("-" * 30)
    print(f'最终资金: {end_cash:.2f}')
    print(f'净收益  : {profit:.2f}')
    print(f'收益率  : {(profit / start_cash) * 100:.2f}%')

    # 打印分析器结果
    try:
        sr = strat.analyzers.mySharpe.get_analysis()['sharperatio']
        dd = strat.analyzers.myDrawDown.get_analysis()
        max_dd = dd['max']['drawdown']
        print(f'夏普比率: {sr:.2f}' if sr else '夏普比率: N/A')
        print(f'最大回撤: {max_dd:.2f}%')
    except:
        print("指标计算中...")
    print("-" * 30)

    # --- 生成并保存可视化图片 ---
    print("正在生成可视化图表，请稍候...")
    try:
        # style='candlestick' 画出K线图
        # volume=False 简化图表，不画成交量
        figs = cerebro.plot(style='candlestick', volume=False)

        # 获取生成的图形对象
        if figs and len(figs) > 0 and len(figs[0]) > 0:
            fig = figs[0][0]
            # 设置图片大小 (宽16, 高9)
            fig.set_size_inches(16, 9)
            # 保存文件
            fig.savefig('strategy_result.png', dpi=150)
            print("\n✅ 成功！图表已保存为 'strategy_result.png'")
            print("请在你运行脚本的文件夹中打开这张图片查看详细买卖点。")
        else:
            print("未能生成图表对象。")

    except Exception as e:
        print(f"\n❌ 绘图保存失败: {e}")
        print("可能是 matplotlib 版本兼容性问题，但这不影响策略逻辑的运行。")