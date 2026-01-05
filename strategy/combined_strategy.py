"""
组合策略类 - 同时执行定投和再平衡
"""
from typing import Dict, List, Tuple
from datetime import datetime
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from .monthly_investment_strategy import MonthlyInvestmentStrategy
from .rebalance_strategy import RebalanceStrategy
from .strategy_framework import MultiAssetStrategy
from backtest.backtest_engine import AssetInfo, Position
from backtest.trading_days import TradingDays

class CombinedInvestmentStrategy(MultiAssetStrategy):
    """
    组合投资策略 - 同时执行定期投资和资产再平衡
    """
    
    def __init__(self, 
                 monthly_investment_plan: List[Tuple[str, float]], 
                 rebalance_weights: Dict[str, float],
                 rebalance_cycle_months: int = 3,
                 investment_day: int = 1,
                 rebalance_day: int = 1):
        """
        初始化组合策略
        
        参数:
        - monthly_investment_plan: [(资产代码, 定投金额), ...] 列表
        - rebalance_weights: {资产代码: 目标权重%} 字典
        - rebalance_cycle_months: 再平衡周期（几个月）
        - investment_day: 每月定投日（第几个交易日）
        - rebalance_day: 每周期再平衡日（第几个交易日）
        """
        self.monthly_strategy = MonthlyInvestmentStrategy(
            investment_plan=monthly_investment_plan,
            day_of_month=investment_day
        )
        
        self.rebalance_strategy = RebalanceStrategy(
            rebalance_cycle_months=rebalance_cycle_months,
            day_of_period=rebalance_day,
            target_weights=rebalance_weights
        )
        
        investment_total = sum(amount for _, amount in monthly_investment_plan)
        investment_assets = [asset for asset, _ in monthly_investment_plan]
        rebalance_assets = list(rebalance_weights.keys())
        
        super().__init__(
            f"组合策略(定投:第{investment_day}日{investment_total}元{investment_assets}, "
            f"再平衡:每{rebalance_cycle_months}个月第{rebalance_day}日{rebalance_assets})"
        )
        
        # 标记是否已经执行过第一次定投
        self.has_first_investment = False
    
    def generate_signals(self, date: datetime, 
                        current_prices: Dict[str, float], 
                        current_cash: float,
                        current_positions: Dict[str, Position],
                        **kwargs) -> Dict[str, Dict]:
        """
        生成组合策略信号
        逻辑：先执行定投，再执行再平衡
        """
        trading_days = kwargs.get('trading_days')
        
        # 检查是否有交易日信息
        if not trading_days:
            # 如果没有交易日信息，回退到原始逻辑
            is_trading_day = kwargs.get('is_trading_day', True)
            if not is_trading_day:
                return {symbol: {'action': 'hold', 'quantity': 0, 'amount': 0, 'description': '非交易日'} 
                       for symbol in current_prices.keys()}
        
        # 检查是否是再平衡日
        rebalance_result = self.rebalance_strategy.generate_signals(
            date, current_prices, current_cash, current_positions, **kwargs
        )
        
        # 检查再平衡策略是否在该日有操作
        has_rebalance_action = any(signal['action'] != 'hold' for signal in rebalance_result.values())
        
        if has_rebalance_action:
            # 如果是再平衡日，检查本月是否已经执行过定投
            current_month = date.strftime('%Y-%m')
            if self.monthly_strategy.last_invested_month == current_month:
                # 本月已经执行过定投，只执行再平衡
                return rebalance_result
            else:
                # 本月还没有执行定投，先执行定投，再执行再平衡
                investment_result = self.monthly_strategy.generate_signals(
                    date, current_prices, current_cash, current_positions, **kwargs
                )
                
                # 检查定投策略是否在该日有操作
                has_investment_action = any(signal['action'] != 'hold' for signal in investment_result.values())
                
                if has_investment_action:
                    # 如果执行了定投，标记已经执行过第一次定投
                    self.has_first_investment = True
                
                # 合并定投和再平衡信号
                combined_signals = {}
                
                # 先添加定投信号
                for symbol, signal in investment_result.items():
                    if signal['action'] != 'hold':
                        combined_signals[symbol] = signal
                
                # 再添加再平衡信号（定投信号会被再平衡信号覆盖）
                for symbol, signal in rebalance_result.items():
                    if signal['action'] != 'hold':
                        combined_signals[symbol] = signal
                
                # 如果没有任何操作，返回hold
                if not combined_signals:
                    return {symbol: {'action': 'hold', 'quantity': 0, 'amount': 0, 'description': '无操作'} 
                           for symbol in current_prices.keys()}
                
                return combined_signals
        else:
            # 如果不是再平衡日，执行定投策略
            investment_result = self.monthly_strategy.generate_signals(
                date, current_prices, current_cash, current_positions, **kwargs
            )
            
            # 检查定投策略是否在该日有操作
            has_investment_action = any(signal['action'] != 'hold' for signal in investment_result.values())
            
            if has_investment_action:
                # 如果执行了定投，标记已经执行过第一次定投
                self.has_first_investment = True
            
            return investment_result
