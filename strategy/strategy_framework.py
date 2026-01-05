from abc import ABC, abstractmethod
from typing import Dict, List
from datetime import datetime
from backtest.backtest_engine import AssetInfo, Position

class MultiAssetStrategy(ABC):
    """
    多资产策略基类
    """
    
    def __init__(self, name: str):
        self.name = name
        self.asset_list: List[AssetInfo] = []  # 可选的资产列表
        
    @abstractmethod
    def generate_signals(self, date: datetime, 
                        current_prices: Dict[str, float], 
                        current_cash: float,
                        current_positions: Dict[str, Position],
                        **kwargs) -> Dict[str, Dict]:
        """
        生成交易信号
        
        参数:
        - date: 当前日期
        - current_prices: 当前价格 {symbol: price}
        - current_cash: 当前现金
        - current_positions: 当前持仓 {symbol: Position}
        - **kwargs: 其他参数
        
        返回:
        - 交易信号 {symbol: {'action': 'buy/sell/hold', 'quantity': float, 'amount': float, 'description': str}}
        """
        pass
    
    def set_assets(self, assets: List[AssetInfo]):
        """设置策略关注的资产列表"""
        self.asset_list = assets