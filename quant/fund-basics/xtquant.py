# ==============================================================================
# MiniQMT Mac/跨平台模拟开发版
# 功能：自动检测环境。在没有安装 QMT 的电脑(如 Mac)上使用模拟类，方便编写和调试策略逻辑。
# ==============================================================================

import time
import random
import sys
import platform

# ------------------------------------------------------------------------------
# 1. 环境检测与 Mock 层 (关键修改)
# ------------------------------------------------------------------------------
try:
    # 尝试导入真实的 QMT 库
    from xtquant import xtdata, xttrader
    from xtquant.xttype import StockAccount, OrderType, OrderStatus

    print("✅ 检测到真实 xtquant 库，运行在实盘/仿真模式")
    IS_MOCK = False
except ImportError:
    print(f"⚠️ 当前系统 ({platform.system()}) 未检测到 xtquant 库。")
    print("🚀 启动 Mac/离线模拟模式 (Mock Mode)...")
    IS_MOCK = True


    # --- 定义模拟常量 ---
    class MockConstants:
        STOCK_BUY = 23
        STOCK_SELL = 24
        FIX_PRICE = 11
        MARKET_PRICE = 12


    # 动态挂载到模拟模块上，模仿 xttrader.STOCK_BUY
    class MockModule:
        pass


    xttrader = MockModule()
    xttrader.STOCK_BUY = MockConstants.STOCK_BUY
    xttrader.FIX_PRICE = MockConstants.FIX_PRICE
    xttrader.STOCK_SELL = MockConstants.STOCK_SELL


    # --- 定义模拟数据类 ---
    class StockAccount:
        def __init__(self, account_id, account_type='STOCK'):
            self.account_id = account_id
            self.account_type = account_type


    class Asset:
        def __init__(self, cash=1000000.0):
            self.cash = cash
            self.market_value = 0.0
            self.total_asset = cash


    # --- 定义模拟交易员类 (核心) ---
    class MockXtQuantTrader:
        def __init__(self, path, session_id):
            self.path = path
            self.session_id = session_id
            self.connected = False
            print(f"[Mock] 初始化交易对象: Path={path}, Session={session_id}")

        def start(self):
            print("[Mock] 启动交易线程...")

        def connect(self):
            print(f"[Mock] 正在连接 QMT 客户端 (模拟)...")
            time.sleep(0.5)  # 模拟网络延迟
            self.connected = True
            return 0  # 0 表示成功

        def subscribe(self, account):
            print(f"[Mock] 订阅账户资金推送: {account.account_id}")

        def query_stock_asset(self, account):
            print(f"[Mock] 查询账户资产: {account.account_id}")
            # 返回一个模拟的资产对象
            return Asset(cash=500000.0)

        def order_stock(self, account, stock_code, order_type, order_vol, price_type, price, strategy_name,
                        order_remark):
            """模拟下单接口，参数与真实接口完全一致"""
            action = "买入" if order_type == xttrader.STOCK_BUY else "卖出"
            print("-" * 50)
            print(f"🚀 [Mock] 发送订单指令:")
            print(f"   账户: {account.account_id}")
            print(f"   标的: {stock_code}")
            print(f"   动作: {action}")
            print(f"   价格: {price}")
            print(f"   数量: {order_vol}")
            print(f"   策略: {strategy_name}")
            print("-" * 50)

            # 返回一个随机生成的订单号
            return random.randint(10000000, 99999999)

        def cancel_order_stock(self, account, order_id):
            print(f"[Mock] 撤单指令: OrderID={order_id}")
            return 0


    # 将模拟类挂载到 xttrader 模块下
    xttrader.XtQuantTrader = MockXtQuantTrader


# ==============================================================================
# 2. 策略业务逻辑 (这一部分代码，无论在 Mac 还是 Windows 上都是通用的)
# ==============================================================================

def connect_to_qmt():
    # 生成一个随机的 session id
    session_id = int(random.randint(100000, 999999))

    # 这里的路径在 Mac 上是假的，但在 Windows 上需要替换为真实 QMT 用户数据路径
    # 例如: r'D:\国金证券QMT\userdata_mini'
    user_data_path = r'/Users/Simulation/QMT_UserData' if IS_MOCK else r'D:\QMT_UserData\path'

    # 创建交易对象 (如果是 Mock 模式，会调用上面的 MockXtQuantTrader)
    xt_trader = xttrader.XtQuantTrader(user_data_path, session_id)

    # 启动连接
    xt_trader.start()

    # 建立连接
    connect_result = xt_trader.connect()
    if connect_result == 0:
        print(f"✅ QMT 交易终端连接成功! Session: {session_id}")
        return xt_trader
    else:
        print("❌ 连接失败，请检查 QMT 软件是否开启")
        return None


def place_limit_order(trader, account, stock_code, price, volume):
    """
    发送限价单 - 通用逻辑
    """
    print(f"\n📡 策略逻辑触发: 准备买入 {stock_code}, 目标价: {price}, 数量: {volume}")

    # 使用常量 (在 Mock 模式下是上面定义的 MockConstants)
    order_id = trader.order_stock(
        account,
        stock_code,
        xttrader.STOCK_BUY,
        volume,
        xttrader.FIX_PRICE,
        price,
        "策略自动买入",
        "我的策略01"
    )

    if order_id != -1:
        print(f"✅ 委托回报: 成功! 订单号: {order_id}")
        return order_id
    else:
        print("❌ 委托失败")
        return None


# ==============================================================================
# 3. 主程序入口
# ==============================================================================
if __name__ == "__main__":
    print(f"--- 启动量化交易脚本 (当前环境: {platform.system()}) ---\n")

    # A. 连接
    trader = connect_to_qmt()

    if trader:
        # B. 定义资金账号
        acc = StockAccount('88888888', 'STOCK')

        # C. 订阅资产
        trader.subscribe(acc)
        time.sleep(1)  # 稍作等待

        # D. 查询资产
        asset = trader.query_stock_asset(acc)
        if asset:
            print(f"💰 [资金查询] 可用资金: {asset.cash:,.2f}")

        # E. 执行实盘买入 (示例：以 10.50 元买入 100 股 平安银行)
        # 这个调用在 Mac 上会打印 Mock 日志，在 Windows 上会真的下单
        order_id = place_limit_order(trader, acc, '000001.SZ', 10.50, 100)

        # F. 模拟撤单
        if order_id:
            time.sleep(1)
            print("\n🔄 模拟触发风控撤单...")
            trader.cancel_order_stock(acc, order_id)

    print("\n--- 脚本运行结束 ---")