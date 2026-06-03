"""
高级量化基金策略系统
====================

这是一个综合性的量化交易策略系统，包含：
1. 多因子选股策略
2. 技术指标策略
3. 风险管理模块
4. 资金管理模块
5. 回测分析模块

作者: 量化团队
版本: 2.0
日期: 2025-01-13
"""

import backtrader as bt
import pandas as pd
import numpy as np
import yfinance as yf
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
import warnings
warnings.filterwarnings('ignore')
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Tuple, Optional
import json
import os

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class RiskManager:
    """风险管理模块"""
    
    def __init__(self, max_position_size=0.1, max_drawdown=0.15, var_confidence=0.05):
        self.max_position_size = max_position_size  # 单个股票最大仓位
        self.max_drawdown = max_drawdown  # 最大回撤限制
        self.var_confidence = var_confidence  # VaR置信度
        self.daily_returns = []
        
    def calculate_position_size(self, portfolio_value: float, volatility: float) -> float:
        """基于波动率计算仓位大小"""
        # Kelly公式的简化版本
        if volatility > 0:
            kelly_fraction = min(0.02 / volatility, self.max_position_size)
        else:
            kelly_fraction = self.max_position_size
        
        return portfolio_value * kelly_fraction
    
    def check_risk_limits(self, current_drawdown: float) -> bool:
        """检查风险限制"""
        return current_drawdown < self.max_drawdown
    
    def calculate_var(self, returns: List[float], confidence: float = 0.05) -> float:
        """计算风险价值(VaR)"""
        if len(returns) < 30:
            return 0.0
        return np.percentile(returns, confidence * 100)


class FactorAnalyzer:
    """多因子分析器"""
    
    def __init__(self):
        self.factors = {}
        
    def calculate_momentum_factor(self, data: pd.DataFrame, period: int = 20) -> pd.Series:
        """动量因子"""
        return data['Close'].pct_change(period)
    
    def calculate_mean_reversion_factor(self, data: pd.DataFrame, period: int = 20) -> pd.Series:
        """均值回归因子"""
        ma = data['Close'].rolling(period).mean()
        return (data['Close'] - ma) / ma
    
    def calculate_volatility_factor(self, data: pd.DataFrame, period: int = 20) -> pd.Series:
        """波动率因子"""
        returns = data['Close'].pct_change()
        return returns.rolling(period).std()
    
    def calculate_volume_factor(self, data: pd.DataFrame, period: int = 20) -> pd.Series:
        """成交量因子"""
        volume_ma = data['Volume'].rolling(period).mean()
        return data['Volume'] / volume_ma
    
    def calculate_rsi_factor(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """RSI因子"""
        delta = data['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))


class AdvancedStrategy(bt.Strategy):
    """高级量化策略"""
    
    params = (
        ('fast_ma', 10),
        ('slow_ma', 30),
        ('rsi_period', 14),
        ('rsi_overbought', 70),
        ('rsi_oversold', 30),
        ('momentum_period', 20),
        ('volatility_period', 20),
        ('rebalance_freq', 5),  # 调仓频率（天）
        ('max_positions', 5),   # 最大持仓数量
        ('stop_loss', 0.05),    # 止损比例
        ('take_profit', 0.15),  # 止盈比例
    )
    
    def __init__(self):
        self.risk_manager = RiskManager()
        self.factor_analyzer = FactorAnalyzer()
        
        # 技术指标
        self.fast_ma = bt.indicators.SimpleMovingAverage(
            self.datas[0], period=self.params.fast_ma)
        self.slow_ma = bt.indicators.SimpleMovingAverage(
            self.datas[0], period=self.params.slow_ma)
        self.rsi = bt.indicators.RSI(
            self.datas[0], period=self.params.rsi_period)
        self.atr = bt.indicators.ATR(
            self.datas[0], period=14)
        self.bollinger = bt.indicators.BollingerBands(
            self.datas[0], period=20)
        
        # 交叉信号
        self.crossover = bt.indicators.CrossOver(self.fast_ma, self.slow_ma)
        
        # 状态变量
        self.order = None
        self.buyprice = None
        self.buycomm = None
        self.bar_executed = 0
        self.rebalance_counter = 0
        
        # 记录数据
        self.trade_log = []
        self.daily_returns = []
        self.portfolio_values = []
        
    def log(self, txt, dt=None):
        """日志记录"""
        dt = dt or self.datas[0].datetime.date(0)
        logger.info(f'{dt.isoformat()}: {txt}')
        
    def notify_order(self, order):
        """订单状态通知"""
        if order.status in [order.Submitted, order.Accepted]:
            return
            
        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(f'买入执行: 价格 {order.executed.price:.2f}, '
                        f'数量 {order.executed.size}, '
                        f'手续费 {order.executed.comm:.2f}')
                self.buyprice = order.executed.price
                self.buycomm = order.executed.comm
            else:
                self.log(f'卖出执行: 价格 {order.executed.price:.2f}, '
                        f'数量 {order.executed.size}, '
                        f'手续费 {order.executed.comm:.2f}')
                
            self.bar_executed = len(self)
            
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log('订单被取消/保证金不足/被拒绝')
            
        self.order = None
        
    def notify_trade(self, trade):
        """交易通知"""
        if not trade.isclosed:
            return
            
        profit = trade.pnl
        profit_pct = (trade.pnl / trade.price) * 100
        
        self.log(f'交易盈亏: 毛利润 {profit:.2f}, 净利润 {trade.pnlcomm:.2f}, '
                f'收益率 {profit_pct:.2f}%')
        
        # 记录交易
        self.trade_log.append({
            'date': self.datas[0].datetime.date(0),
            'profit': trade.pnlcomm,
            'profit_pct': profit_pct,
            'size': trade.size,
            'price': trade.price
        })
        
    def calculate_signals(self) -> Dict[str, float]:
        """计算综合信号"""
        signals = {}
        
        # 趋势信号
        if self.crossover > 0:
            signals['trend'] = 1.0
        elif self.crossover < 0:
            signals['trend'] = -1.0
        else:
            signals['trend'] = 0.0
            
        # RSI信号
        if self.rsi < self.params.rsi_oversold:
            signals['rsi'] = 1.0
        elif self.rsi > self.params.rsi_overbought:
            signals['rsi'] = -1.0
        else:
            signals['rsi'] = 0.0
            
        # 布林带信号
        if self.datas[0].close < self.bollinger.lines.bot:
            signals['bollinger'] = 1.0
        elif self.datas[0].close > self.bollinger.lines.top:
            signals['bollinger'] = -1.0
        else:
            signals['bollinger'] = 0.0
            
        # 波动率信号
        current_volatility = self.atr[0] / self.datas[0].close[0]
        if current_volatility < 0.02:  # 低波动率
            signals['volatility'] = 0.5
        elif current_volatility > 0.05:  # 高波动率
            signals['volatility'] = -0.5
        else:
            signals['volatility'] = 0.0
            
        return signals
        
    def calculate_composite_score(self, signals: Dict[str, float]) -> float:
        """计算综合得分"""
        weights = {
            'trend': 0.4,
            'rsi': 0.3,
            'bollinger': 0.2,
            'volatility': 0.1
        }
        
        score = sum(signals[key] * weights[key] for key in signals.keys())
        return score
        
    def should_rebalance(self) -> bool:
        """判断是否需要调仓"""
        self.rebalance_counter += 1
        if self.rebalance_counter >= self.params.rebalance_freq:
            self.rebalance_counter = 0
            return True
        return False
        
    def calculate_position_size(self) -> float:
        """计算仓位大小"""
        portfolio_value = self.broker.getvalue()
        current_volatility = self.atr[0] / self.datas[0].close[0]
        
        # 使用风险管理器计算仓位
        position_value = self.risk_manager.calculate_position_size(
            portfolio_value, current_volatility)
        
        # 转换为股数
        shares = int(position_value / self.datas[0].close[0])
        return shares
        
    def check_stop_conditions(self) -> bool:
        """检查止损止盈条件"""
        if not self.position:
            return False
            
        current_price = self.datas[0].close[0]
        
        if self.position.size > 0:  # 多头持仓
            # 止损
            if current_price <= self.buyprice * (1 - self.params.stop_loss):
                self.log(f'触发止损: 买入价 {self.buyprice:.2f}, 当前价 {current_price:.2f}')
                return True
            # 止盈
            if current_price >= self.buyprice * (1 + self.params.take_profit):
                self.log(f'触发止盈: 买入价 {self.buyprice:.2f}, 当前价 {current_price:.2f}')
                return True
                
        return False
        
    def next(self):
        """主要策略逻辑"""
        # 记录组合价值
        portfolio_value = self.broker.getvalue()
        self.portfolio_values.append(portfolio_value)
        
        # 计算日收益率
        if len(self.portfolio_values) > 1:
            daily_return = (portfolio_value - self.portfolio_values[-2]) / self.portfolio_values[-2]
            self.daily_returns.append(daily_return)
            self.risk_manager.daily_returns.append(daily_return)
        
        # 检查风险限制
        if len(self.portfolio_values) > 1:
            peak = max(self.portfolio_values)
            current_drawdown = (peak - portfolio_value) / peak
            if not self.risk_manager.check_risk_limits(current_drawdown):
                self.log(f'触发风险限制: 当前回撤 {current_drawdown:.2%}')
                if self.position:
                    self.close()
                return
        
        # 如果有未完成订单，等待
        if self.order:
            return
            
        # 检查止损止盈
        if self.check_stop_conditions():
            self.order = self.close()
            return
            
        # 计算信号
        signals = self.calculate_signals()
        composite_score = self.calculate_composite_score(signals)
        
        self.log(f'信号得分: {composite_score:.3f}, RSI: {self.rsi[0]:.2f}, '
                f'价格: {self.datas[0].close[0]:.2f}')
        
        # 交易逻辑
        if not self.position:  # 没有持仓
            if composite_score > 0.3:  # 强买入信号
                size = self.calculate_position_size()
                if size > 0:
                    self.log(f'买入信号: 得分 {composite_score:.3f}, 数量 {size}')
                    self.order = self.buy(size=size)
                    
        else:  # 有持仓
            if composite_score < -0.3:  # 强卖出信号
                self.log(f'卖出信号: 得分 {composite_score:.3f}')
                self.order = self.close()
            elif self.should_rebalance() and composite_score > 0.1:
                # 调仓逻辑
                new_size = self.calculate_position_size()
                current_size = self.position.size
                size_diff = new_size - current_size
                
                if abs(size_diff) > current_size * 0.1:  # 仓位变化超过10%
                    if size_diff > 0:
                        self.log(f'增仓: {size_diff}')
                        self.order = self.buy(size=size_diff)
                    else:
                        self.log(f'减仓: {abs(size_diff)}')
                        self.order = self.sell(size=abs(size_diff))


class PortfolioAnalyzer:
    """组合分析器"""
    
    def __init__(self):
        self.results = {}
        
    def analyze_performance(self, strategy_results, initial_cash: float) -> Dict:
        """分析策略表现"""
        strat = strategy_results[0]
        
        # 基本指标
        final_value = strat.broker.getvalue()
        total_return = (final_value - initial_cash) / initial_cash
        
        # 获取分析器结果
        try:
            sharpe_ratio = strat.analyzers.sharpe.get_analysis()['sharperatio']
        except:
            sharpe_ratio = None
            
        try:
            drawdown_info = strat.analyzers.drawdown.get_analysis()
            max_drawdown = drawdown_info['max']['drawdown']
        except:
            max_drawdown = None
            
        # 计算其他指标
        daily_returns = strat.daily_returns
        if len(daily_returns) > 0:
            volatility = np.std(daily_returns) * np.sqrt(252)
            win_rate = len([r for r in daily_returns if r > 0]) / len(daily_returns)
        else:
            volatility = 0
            win_rate = 0
            
        results = {
            'initial_cash': initial_cash,
            'final_value': final_value,
            'total_return': total_return,
            'annual_return': (1 + total_return) ** (252 / len(daily_returns)) - 1 if daily_returns else 0,
            'volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'total_trades': len(strat.trade_log),
            'profitable_trades': len([t for t in strat.trade_log if t['profit'] > 0]),
        }
        
        return results
        
    def generate_report(self, results: Dict) -> str:
        """生成分析报告"""
        sharpe_str = f"{results['sharpe_ratio']:.3f}" if results['sharpe_ratio'] else 'N/A'
        max_dd_str = f"{results['max_drawdown']:.2%}" if results['max_drawdown'] else 'N/A'
        
        report = f"""
量化策略回测报告
================

基本信息:
- 初始资金: ¥{results['initial_cash']:,.2f}
- 最终价值: ¥{results['final_value']:,.2f}
- 总收益率: {results['total_return']:.2%}
- 年化收益率: {results['annual_return']:.2%}

风险指标:
- 波动率: {results['volatility']:.2%}
- 夏普比率: {sharpe_str}
- 最大回撤: {max_dd_str}

交易统计:
- 总交易次数: {results['total_trades']}
- 盈利交易次数: {results['profitable_trades']}
- 胜率: {results['win_rate']:.2%}
        """
        
        return report


def get_data_with_fallback(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
    """获取数据，失败时使用模拟数据"""
    try:
        print(f"正在下载 {symbol} 的数据...")
        data = yf.download(symbol, start=start_date, end=end_date, progress=False)
        if data.empty:
            raise ValueError("下载的数据为空")
        return data
    except Exception as e:
        print(f"数据下载失败: {e}")
        print("使用模拟数据...")
        
        # 生成模拟数据
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        dates = dates[dates.weekday < 5]  # 只保留工作日
        
        np.random.seed(42)
        n_days = len(dates)
        
        # 生成更真实的价格数据
        returns = np.random.normal(0.0005, 0.02, n_days)  # 日收益率
        prices = [100]  # 初始价格
        
        for i in range(1, n_days):
            prices.append(prices[-1] * (1 + returns[i]))
            
        prices = np.array(prices)
        
        # 生成OHLC数据
        high = prices * (1 + np.abs(np.random.normal(0, 0.01, n_days)))
        low = prices * (1 - np.abs(np.random.normal(0, 0.01, n_days)))
        volume = np.random.randint(1000000, 5000000, n_days)
        
        data = pd.DataFrame({
            'Open': prices,
            'High': high,
            'Low': low,
            'Close': prices,
            'Volume': volume
        }, index=dates)
        
        return data


def run_backtest(symbol: str = 'AAPL', start_date: str = '2020-01-01', 
                end_date: str = '2023-12-31', initial_cash: float = 100000):
    """运行回测"""
    
    print("=" * 60)
    print("高级量化策略回测系统")
    print("=" * 60)
    
    # 创建Cerebro引擎
    cerebro = bt.Cerebro()
    
    # 添加策略
    cerebro.addstrategy(AdvancedStrategy)
    
    # 添加分析器
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    
    # 获取数据
    data = get_data_with_fallback(symbol, start_date, end_date)
    
    # 添加数据到Cerebro
    data_feed = bt.feeds.PandasData(dataname=data)
    cerebro.adddata(data_feed)
    
    # 设置初始资金和手续费
    cerebro.broker.setcash(initial_cash)
    cerebro.broker.setcommission(commission=0.001)  # 0.1%手续费
    
    print(f"初始资金: ¥{initial_cash:,.2f}")
    print(f"数据范围: {start_date} 到 {end_date}")
    print(f"交易标的: {symbol}")
    print("-" * 40)
    
    # 运行回测
    print("开始回测...")
    results = cerebro.run()
    
    # 分析结果
    analyzer = PortfolioAnalyzer()
    performance = analyzer.analyze_performance(results, initial_cash)
    
    # 打印报告
    report = analyzer.generate_report(performance)
    print(report)
    
    # 保存结果
    save_results(performance, results[0])
    
    # 绘制图表
    print("正在生成图表...")
    try:
        figs = cerebro.plot(style='candlestick', volume=False, figsize=(16, 10))
        if figs and len(figs) > 0:
            fig = figs[0][0]
            chart_path = os.path.join('20250712量化基金', 'advanced_strategy_result.png')
            fig.savefig(chart_path, dpi=150, bbox_inches='tight')
            print(f"✅ 图表已保存为 '{chart_path}'")
    except Exception as e:
        print(f"图表保存失败: {e}")
    
    return results, performance


def save_results(performance: Dict, strategy):
    """保存回测结果"""
    # 确保目录存在
    output_dir = '20250712量化基金'
    os.makedirs(output_dir, exist_ok=True)
    
    # 保存性能指标
    results_path = os.path.join(output_dir, 'backtest_results.json')
    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(performance, f, indent=2, ensure_ascii=False, default=str)
    
    # 保存交易记录
    if hasattr(strategy, 'trade_log') and strategy.trade_log:
        trade_df = pd.DataFrame(strategy.trade_log)
        trade_log_path = os.path.join(output_dir, 'trade_log.csv')
        trade_df.to_csv(trade_log_path, index=False, encoding='utf-8')
        print(f"✅ 交易记录已保存为 '{trade_log_path}'")
    
    print(f"✅ 回测结果已保存为 '{results_path}'")


if __name__ == '__main__':
    # 运行回测
    results, performance = run_backtest(
        symbol='AAPL',
        start_date='2020-01-01',
        end_date='2023-12-31',
        initial_cash=100000
    )
    
    print("\n" + "=" * 60)
    print("回测完成！")
    print("=" * 60)