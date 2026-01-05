"""
周期性再平衡策略
每x个月的第y个交易日再平衡，输入周期、第y个交易日、每个资产的占比%
"""
from typing import Dict, List, Tuple
from datetime import datetime
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from .strategy_framework import MultiAssetStrategy
from backtest.backtest_engine import AssetInfo, Position

class RebalanceStrategy(MultiAssetStrategy):
    """
    每x个月的第y个交易日再平衡策略
    输入周期、第y个交易日、每个资产的占比%
    """
    
    def __init__(self, rebalance_cycle_months: int, day_of_period: int, 
                 target_weights: Dict[str, float]):
        """
        初始化再平衡策略
        
        参数:
        - rebalance_cycle_months: 再平衡周期（几个月）
        - day_of_period: 每周期第几个交易日再平衡
        - target_weights: {资产代码: 目标权重%} 字典，权重总和应为1
        """
        total_weight = sum(target_weights.values())
        if abs(total_weight - 1.0) > 0.01:  # 允许小的误差
            # 归一化权重
            target_weights = {k: v/total_weight for k, v in target_weights.items()}
        
        asset_codes = list(target_weights.keys())
        weight_str = ', '.join([f'{k}:{v:.0%}' for k, v in target_weights.items()])
        
        super().__init__(f"每{rebalance_cycle_months}个月再平衡策略(第{day_of_period}个交易日, 权重: {weight_str})")
        
        self.rebalance_cycle_months = rebalance_cycle_months
        self.day_of_period = day_of_period
        self.target_weights = target_weights
        self.last_rebalanced_date = None
        
    def generate_signals(self, date: datetime, 
                        current_prices: Dict[str, float], 
                        current_cash: float,
                        current_positions: Dict[str, Position],
                        **kwargs) -> Dict[str, Dict]:
        
        trading_days = kwargs.get('trading_days')
        
        # 检查是否是交易日
        is_trading_day = kwargs.get('is_trading_day', True)
        if not is_trading_day:
            return {symbol: {'action': 'hold', 'quantity': 0, 'amount': 0, 'description': '非交易日'} 
                   for symbol in current_prices.keys()}
        
        # 简化逻辑：从上次再平衡开始，每rebalance_cycle_months个月的第day_of_period个交易日再平衡
        if self.last_rebalanced_date:
            # 计算距离上次再平衡的月数
            months_since_rebalance = (date.year - self.last_rebalanced_date.year) * 12 + \
                                   (date.month - self.last_rebalanced_date.month)
            
            # 检查是否到了再平衡周期
            if months_since_rebalance < self.rebalance_cycle_months:
                return {symbol: {'action': 'hold', 'quantity': 0, 'amount': 0, 'description': '等待再平衡周期'} 
                       for symbol in current_prices.keys()}
        
        # 获取当前月份的所有交易日
        month_trading_days = trading_days.get_trading_days_in_month(date.year, date.month)
        
        # 检查今天是否是本月第day_of_period个交易日
        if len(month_trading_days) >= self.day_of_period:
            target_trading_day = month_trading_days[self.day_of_period - 1]
            if date.date() == target_trading_day:
                # 执行再平衡
                return self._execute_rebalance(current_prices, current_cash, current_positions, date)

        # 如果不是再平衡日
        return {symbol: {'action': 'hold', 'quantity': 0, 'amount': 0, 'description': '等待再平衡日'} 
               for symbol in current_prices.keys()}

    def _execute_rebalance(self, current_prices: Dict[str, float], 
                          current_cash: float, 
                          current_positions: Dict[str, Position],
                          date: datetime) -> Dict[str, Dict]:
        """执行再平衡操作"""
        # 计算当前持仓价值（不包括现金）
        position_value = 0
        for symbol, position in current_positions.items():
            if symbol in current_prices:
                position.update_value(current_prices[symbol])
                position_value += position.value

        # 记录再平衡前的权重
        before_weights = {}
        for symbol, position in current_positions.items():
            if symbol in current_prices:
                position.update_value(current_prices[symbol])
                before_weights[symbol] = position.value / position_value if position_value > 0 else 0

        signals = {}
        
        # 为每个目标资产计算目标价值并生成交易信号
        for asset_code, target_weight in self.target_weights.items():
            if asset_code in current_prices:
                target_value = position_value * target_weight
                current_value = 0
                
                if asset_code in current_positions:
                    current_value = current_positions[asset_code].value
                
                # 计算需要调整的价值
                adjustment_value = target_value - current_value
                
                price = current_prices[asset_code]
                adjustment_quantity = adjustment_value / price if price > 0 else 0
                
                if abs(adjustment_value) > 0.01:  # 避免微小调整
                    if adjustment_quantity > 0:  # 需要买入
                        if current_cash >= adjustment_value:
                            signals[asset_code] = {
                                'action': 'buy',
                                'quantity': adjustment_quantity,
                                'amount': adjustment_value,
                                'description': f'再平衡买入 {adjustment_quantity:.4f} 份'
                            }
                        else:
                            # 现金不足，买入能买的
                            max_buy_amount = current_cash
                            max_buy_quantity = max_buy_amount / price if price > 0 else 0
                            signals[asset_code] = {
                                'action': 'buy',
                                'quantity': max_buy_quantity,
                                'amount': max_buy_amount,
                                'description': f'再平衡买入(现金不足) {max_buy_quantity:.4f} 份'
                            }
                    else:  # 需要卖出
                        current_position = current_positions.get(asset_code, Position(AssetInfo(asset_code, asset_code), 0, 0))
                        sell_quantity = min(abs(adjustment_quantity), current_position.quantity)
                        sell_amount = sell_quantity * price
                        
                        signals[asset_code] = {
                            'action': 'sell',
                            'quantity': sell_quantity,
                            'amount': sell_amount,
                            'description': f'再平衡卖出 {sell_quantity:.4f} 份'
                        }
                else:
                    signals[asset_code] = {
                        'action': 'hold',
                        'quantity': 0,
                        'amount': 0,
                        'description': '已达到目标权重'
                    }
            else:
                signals[asset_code] = {
                    'action': 'hold',
                    'quantity': 0,
                    'amount': 0,
                    'description': f'资产 {asset_code} 无价格数据'
                }
        
        
        # 打印再平衡信息
        self._print_rebalance_info(date, signals, before_weights)
        
        # 更新再平衡日期
        self.last_rebalanced_date = datetime(date.year, date.month, date.day)
        
        return signals

    def _print_rebalance_info(self, date: datetime, signals: Dict[str, Dict], before_weights: Dict[str, float]):
        """打印再平衡信息"""
        buy_info = []
        sell_info = []
        for symbol, signal in signals.items():
            if signal['action'] == 'buy':
                buy_info.append(f"{symbol}买入{signal['quantity']:.2f}份")
            elif signal['action'] == 'sell':
                sell_info.append(f"{symbol}卖出{signal['quantity']:.2f}份")
        
        # 构建权重信息
        weight_info = []
        for symbol in self.target_weights.keys():
            before_weight = before_weights.get(symbol, 0)
            target_weight = self.target_weights[symbol]
            weight_info.append(f"{symbol}:{before_weight:.1%}->{target_weight:.1%}")
        
        # 构建输出字符串
        output_parts = [f"{date.strftime('%Y-%m-%d')}"]
        if buy_info:
            output_parts.append(','.join(buy_info))
        if sell_info:
            output_parts.append(','.join(sell_info))
        if weight_info:
            output_parts.append(','.join(weight_info))
        
        print(' '.join(output_parts))