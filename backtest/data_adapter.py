import pandas as pd
from typing import Dict
from datetime import datetime
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import IndexDataDB

class DataAdapter:
    """
    数据适配器 - 将项目数据格式转换为回测引擎所需格式
    """
    
    def __init__(self, db_path: str = "investment_data.db"):
        """
        初始化数据适配器
        :param db_path: 数据库路径
        """
        self.db = IndexDataDB(db_path)
    
    def get_price_data_for_backtest(self, symbols: list, start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
        """
        从数据库获取价格数据并转换为回测引擎所需的格式
        
        :param symbols: 指数代码列表
        :param start_date: 开始日期 (格式: YYYY-MM-DD)
        :param end_date: 结束日期 (格式: YYYY-MM-DD)
        :return: {symbol: price_dataframe} 字典，每个DataFrame包含'close'列，索引为datetime
        """
        price_data = {}
        
        for symbol in symbols:
            # 从数据库查询数据
            df = self.db.query_data(symbol=symbol, start_date=start_date, end_date=end_date)
            
            if df.empty:
                print(f"警告: 指数 {symbol} 在指定日期范围内没有数据")
                continue
            
            # 转换日期列为datetime类型并设置为索引
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            # 重命名列以符合回测引擎要求
            df_renamed = df.rename(columns={
                'close': 'close',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'volume': 'volume'
            })
            
            # 确保包含必需的'close'列
            if 'close' not in df_renamed.columns:
                print(f"错误: 指数 {symbol} 数据中缺少 'close' 列")
                continue
            
            price_data[symbol] = df_renamed
        
        return price_data
    
    def get_available_symbols(self) -> list:
        """
        获取数据库中所有可用的指数代码
        :return: 指数代码列表
        """
        return self.db.get_symbols()
    
    def get_date_range_for_symbol(self, symbol: str) -> tuple:
        """
        获取指定指数的数据日期范围
        :param symbol: 指数代码
        :return: (最小日期, 最大日期) 元组
        """
        return self.db.get_date_range(symbol)

def example_usage():
    """
    示例用法
    """
    # 创建数据适配器
    adapter = DataAdapter()
    
    # 获取数据库中所有可用的指数
    available_symbols = adapter.get_available_symbols()
    print(f"数据库中的指数: {available_symbols}")
    
    # 如果没有数据，可以使用示例数据
    if not available_symbols:
        print("数据库中没有数据，使用示例数据...")
        symbols = ['000300', '000905']  # 沪深300和中证500
    else:
        symbols = available_symbols[:2]  # 取前两个指数作为示例
    
    # 获取价格数据
    start_date = "2024-01-01"
    end_date = "2024-12-31"
    
    price_data = adapter.get_price_data_for_backtest(symbols, start_date, end_date)
    
    print(f"获取到 {len(price_data)} 个指数的价格数据:")
    for symbol, df in price_data.items():
        print(f"  {symbol}: {len(df)} 条记录, 从 {df.index[0].date()} 到 {df.index[-1].date()}")
        print(f"    列名: {list(df.columns)}")
    
    return price_data

if __name__ == "__main__":
    example_usage()