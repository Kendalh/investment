"""
策略工厂 - 用于创建和管理不同类型的投资策略
"""
from typing import Dict, List, Tuple
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from strategy.monthly_investment_strategy import MonthlyInvestmentStrategy
from strategy.weekly_investment_strategy import WeeklyInvestmentStrategy
from strategy.rebalance_strategy import RebalanceStrategy
from strategy.combined_strategy import CombinedInvestmentStrategy

class StrategyFactory:
    """
    策略工厂类 - 用于创建不同类型的投资策略
    """
    
    @staticmethod
    def create_monthly_investment_strategy(
        investment_plan: List[Tuple[str, float]], 
        day_of_month: int = 1
    ):
        """
        创建每月定投策略
        
        参数:
        - investment_plan: [(资产代码, 定投金额), ...] 列表
        - day_of_month: 每月第几个交易日定投
        """
        return MonthlyInvestmentStrategy(
            investment_plan=investment_plan,
            day_of_month=day_of_month
        )
    
    @staticmethod
    def create_weekly_investment_strategy(
        investment_plan: List[Tuple[str, float]], 
        day_of_week: int = 1
    ):
        """
        创建每周定投策略
        
        参数:
        - investment_plan: [(资产代码, 定投金额), ...] 列表
        - day_of_week: 每周第几个交易日定投
        """
        return WeeklyInvestmentStrategy(
            investment_plan=investment_plan,
            day_of_week=day_of_week
        )
    
    @staticmethod
    def create_rebalance_strategy(
        rebalance_cycle_months: int,
        day_of_period: int,
        target_weights: Dict[str, float]
    ):
        """
        创建再平衡策略
        
        参数:
        - rebalance_cycle_months: 再平衡周期（几个月）
        - day_of_period: 每周期第几个交易日再平衡
        - target_weights: {资产代码: 目标权重} 字典
        """
        return RebalanceStrategy(
            rebalance_cycle_months=rebalance_cycle_months,
            day_of_period=day_of_period,
            target_weights=target_weights
        )
    
    @staticmethod
    def create_combined_strategy(
        monthly_investment_plan: List[Tuple[str, float]], 
        rebalance_weights: Dict[str, float],
        rebalance_cycle_months: int = 3,
        investment_day: int = 1,
        rebalance_day: int = 1
    ):
        """
        创建组合策略
        
        参数:
        - monthly_investment_plan: [(资产代码, 定投金额), ...] 列表
        - rebalance_weights: {资产代码: 目标权重} 字典
        - rebalance_cycle_months: 再平衡周期（几个月）
        - investment_day: 每月定投日
        - rebalance_day: 每周期再平衡日
        """
        return CombinedInvestmentStrategy(
            monthly_investment_plan=monthly_investment_plan,
            rebalance_weights=rebalance_weights,
            rebalance_cycle_months=rebalance_cycle_months,
            investment_day=investment_day,
            rebalance_day=rebalance_day
        )

