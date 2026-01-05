"""
每月定投策略
输入多个（资产、定投金额）对，每月第x个交易日定投
"""
from typing import Dict, List, Tuple
from datetime import datetime
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from .strategy_framework import MultiAssetStrategy
from backtest.backtest_engine import AssetInfo, Position

class MonthlyInvestmentStrategy(MultiAssetStrategy):
    """
    每月定投策略
    输入多个（资产、定投金额）对，每月第x个交易日定投
    """
    
    def __init__(self, investment_plan: List[Tuple[str, float]], day_of_month: int = 1):
        """
        初始化每月定投策略
        
        参数:
        - investment_plan: [(资产代码, 定投金额), ...] 列表
        - day_of_month: 每月第几个交易日定投 (1表示第一个交易日)
        """
        total_investment = sum(amount for _, amount in investment_plan)
        asset_codes = [asset for asset, _ in investment_plan]
        super().__init__(f"每月定投策略(第{day_of_month}个交易日, 总额{total_investment}元, 资产: {','.join(asset_codes)})")
        
        self.investment_plan = investment_plan  # [(asset_code, amount), ...]
        self.day_of_month = day_of_month
        self.last_invested_month = None  # 记录上一次投资的月份
        
    def generate_signals(self, date: datetime, 
                        current_prices: Dict[str, float], 
                        current_cash: float,
                        current_positions: Dict[str, Position],
                        **kwargs) -> Dict[str, Dict]:
        
        trading_days = kwargs.get('trading_days')
        
        # 检查是否有交易日信息
        if not trading_days:
            # 如果没有交易日信息，回退到原始逻辑
            is_trading_day = kwargs.get('is_trading_day', True)
            if not is_trading_day:
                return {symbol: {'action': 'hold', 'quantity': 0, 'amount': 0, 'description': '非交易日'} 
                       for symbol in current_prices.keys()}
        
        current_month = date.strftime('%Y-%m')
        
        # 检查是否是目标投资月
        if self.last_invested_month == current_month:
            # 本月已经投资过了
            return {symbol: {'action': 'hold', 'quantity': 0, 'amount': 0, 'description': '本月已投资'} 
                   for symbol in current_prices.keys()}
        
        # 使用TradingDays类获取本月第day_of_month个交易日
        target_trading_day = trading_days.get_nth_trading_day_in_month(date.year, date.month, self.day_of_month)
        
        # 如果目标交易日不存在（数据不完整），使用该月最接近的交易日
        if target_trading_day is None:
            # 获取该月的所有交易日
            month_trading_days = trading_days.get_trading_days_in_month(date.year, date.month)
            if month_trading_days:
                # 使用该月的第一个交易日作为替代
                target_trading_day = month_trading_days[0]
        
        if target_trading_day and date.date() == target_trading_day:
            # 执行投资
            self.last_invested_month = current_month
            
            signals = {}
            for asset_code, amount in self.investment_plan:
                if asset_code in current_prices:
                    price = current_prices[asset_code]
                    if current_cash >= amount:
                        buy_quantity = amount / price if price > 0 else 0
                        signals[asset_code] = {
                            'action': 'buy',
                            'quantity': buy_quantity,
                            'amount': amount,
                            'description': f'每月定投买入 {buy_quantity:.4f} 份'
                        }
                    else:
                        signals[asset_code] = {
                            'action': 'hold',
                            'quantity': 0,
                            'amount': 0,
                            'description': f'现金不足: 需要{amount}元，当前{current_cash:.2f}元'
                        }
                else:
                    signals[asset_code] = {
                        'action': 'hold',
                        'quantity': 0,
                        'amount': 0,
                        'description': f'资产 {asset_code} 无价格数据'
                    }
            
            return signals

        # 如果不是投资日
        return {symbol: {'action': 'hold', 'quantity': 0, 'amount': 0, 'description': '等待投资日'} 
               for symbol in current_prices.keys()}