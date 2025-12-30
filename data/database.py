import sqlite3
import pandas as pd
from datetime import datetime
import os
from typing import List, Dict, Optional


class IndexDataDB:
    def __init__(self, db_path: str = "investment_data.db"):
        """
        初始化指数数据数据库
        :param db_path: 数据库文件路径
        """
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """
        初始化数据库表结构
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建指数数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS index_data (
                symbol TEXT NOT NULL,
                date TEXT NOT NULL,
                open REAL,
                close REAL,
                high REAL,
                low REAL,
                volume BIGINT,
                amount REAL,
                amplitude REAL,
                percent_change REAL,
                change_amount REAL,
                turnover_rate REAL,
                PRIMARY KEY (symbol, date)
            )
        ''')
        
        # 创建索引以提高查询性能
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_symbol ON index_data(symbol)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_date ON index_data(date)')
        
        conn.commit()
        conn.close()
    
    def insert_data(self, data: pd.DataFrame):
        """
        插入指数数据到数据库
        :param data: 包含指数数据的DataFrame
        """
        conn = sqlite3.connect(self.db_path)
        
        # 准备数据插入
        # 重命名列以匹配数据库字段
        data_renamed = data.rename(columns={
            '开盘': 'open',
            '收盘': 'close', 
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume',
            '成交额': 'amount',
            '振幅': 'amplitude',
            '涨跌幅': 'percent_change',
            '涨跌额': 'change_amount',
            '换手率': 'turnover_rate',
            '日期': 'date'
        })
        
        # 添加symbol列（如果不存在）
        if 'symbol' not in data_renamed.columns:
            if hasattr(self, '_current_symbol'):
                data_renamed['symbol'] = self._current_symbol
            else:
                raise ValueError("Symbol not provided in data and not set in current context")
        
        # 将DataFrame数据逐行插入数据库，避免替换整个表
        for index, row in data_renamed.iterrows():
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO index_data 
                (symbol, date, open, close, high, low, volume, amount, amplitude, percent_change, change_amount, turnover_rate)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                row['symbol'], row['date'], row['open'], row['close'], row['high'], row['low'],
                row['volume'], row['amount'], row['amplitude'], row['percent_change'], 
                row['change_amount'], row['turnover_rate']
            ))
        conn.commit()
        
        conn.close()
    
    def insert_single_record(self, symbol: str, date: str, open_price: float, close_price: float, 
                           high_price: float, low_price: float, volume: int, amount: float, 
                           amplitude: float, percent_change: float, change_amount: float, 
                           turnover_rate: float):
        """
        插入单条指数数据记录
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO index_data 
            (symbol, date, open, close, high, low, volume, amount, amplitude, percent_change, change_amount, turnover_rate)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (symbol, date, open_price, close_price, high_price, low_price, 
              volume, amount, amplitude, percent_change, change_amount, turnover_rate))
        
        conn.commit()
        conn.close()
    
    def batch_insert(self, records: List[tuple]):
        """
        批量插入指数数据记录
        :param records: 记录列表，每个元组包含(symbol, date, open, close, high, low, volume, amount, amplitude, percent_change, change_amount, turnover_rate)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.executemany('''
            INSERT OR REPLACE INTO index_data 
            (symbol, date, open, close, high, low, volume, amount, amplitude, percent_change, change_amount, turnover_rate)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', records)
        
        conn.commit()
        conn.close()
    
    def query_data(self, symbol: Optional[str] = None, start_date: Optional[str] = None, 
                   end_date: Optional[str] = None) -> pd.DataFrame:
        """
        查询指数数据
        :param symbol: 指数代码
        :param start_date: 开始日期 (格式: YYYY-MM-DD)
        :param end_date: 结束日期 (格式: YYYY-MM-DD)
        :return: 查询结果DataFrame
        """
        conn = sqlite3.connect(self.db_path)
        
        query = "SELECT * FROM index_data WHERE 1=1"
        params = []
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
            
        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
            
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)
        
        query += " ORDER BY symbol, date"
        
        result = pd.read_sql_query(query, conn, params=params)
        conn.close()
        
        return result
    
    def query_latest_date(self, symbol: str) -> Optional[str]:
        """
        查询指定指数的最新数据日期
        :param symbol: 指数代码
        :return: 最新日期字符串，如果不存在则返回None
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT MAX(date) FROM index_data WHERE symbol = ?", (symbol,))
        result = cursor.fetchone()[0]
        
        conn.close()
        return result
    
    def delete_data(self, symbol: Optional[str] = None, start_date: Optional[str] = None, 
                    end_date: Optional[str] = None):
        """
        删除指数数据
        :param symbol: 指数代码
        :param start_date: 开始日期
        :param end_date: 结束日期
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = "DELETE FROM index_data WHERE 1=1"
        params = []
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
            
        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
            
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)
        
        cursor.execute(query, params)
        conn.commit()
        conn.close()
    
    def get_symbols(self) -> List[str]:
        """
        获取数据库中所有指数代码
        :return: 指数代码列表
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT DISTINCT symbol FROM index_data ORDER BY symbol")
        symbols = [row[0] for row in cursor.fetchall()]
        
        conn.close()
        return symbols
    
    def get_date_range(self, symbol: str) -> tuple:
        """
        获取指定指数的数据日期范围
        :param symbol: 指数代码
        :return: (最小日期, 最大日期) 元组
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT MIN(date), MAX(date) FROM index_data WHERE symbol = ?", (symbol,))
        result = cursor.fetchone()
        
        conn.close()
        return result


# 使用示例
if __name__ == "__main__":
    db = IndexDataDB()
    print("数据库初始化完成")
    print("现有指数代码:", db.get_symbols())