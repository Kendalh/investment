import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field

# 导入交易日管理类和报告类
from .trading_days import TradingDays
from .reporting import Reporting

# ==============================
# 1. 数据结构定义
# ==============================
@dataclass
class AssetInfo:
    """资产定义"""
    symbol: str
    name: str
    
@dataclass
class Position:
    """持仓定义"""
    asset: AssetInfo
    quantity: float = 0.0
    value: float = 0.0
    
    def update_value(self, current_price: float):
        """更新持仓价值"""
        self.value = self.quantity * current_price
        return self.value


# ==============================
# 2. 多资产回测引擎
# ==============================
class MultiAssetBacktestEngine:
    """多资产回测引擎 - 支持多个资产的回测"""
    
    def __init__(self, initial_cash: float = 100000):
        self.initial_cash = initial_cash
        self.trade_records = []
        self.daily_positions = []
        self.asset_prices = {}
        
    def run_backtest(self, strategy, 
                    price_data: Dict[str, pd.DataFrame],
                    start_date: str = None, 
                    end_date: str = None,
                    additional_data: Dict = None) -> Dict:
        """
        运行多资产回测
        
        参数:
            strategy: 多资产策略实例
            price_data: 多个资产的价格数据字典 {symbol: price_dataframe}
                        每个DataFrame必须包含'close'列，索引为datetime
            start_date: 回测开始日期 'YYYY-MM-DD'
            end_date: 回测结束日期 'YYYY-MM-DD'
            additional_data: 其他需要传递给策略的数据
        """
        print(f"\n开始回测策略: {strategy.name}")
        print("-" * 60)
        
        # 1. 准备数据
        # 对齐所有资产的数据日期
        common_dates = None
        aligned_price_data = {}
        
        for symbol, df in price_data.items():
            df = df.copy()
            if 'close' not in df.columns:
                raise ValueError(f"资产 {symbol} 的数据必须包含 'close' 列")
            
            if start_date:
                df = df[df.index >= pd.Timestamp(start_date)]
            if end_date:
                df = df[df.index <= pd.Timestamp(end_date)]
            
            # 确保索引唯一性，如果有重复日期则保留最后一个
            df = df[~df.index.duplicated(keep='last')]
            
            aligned_price_data[symbol] = df
            
            if common_dates is None:
                common_dates = df.index
            else:
                common_dates = common_dates.intersection(df.index)
        
        if common_dates is None or len(common_dates) == 0:
            raise ValueError("回测期间没有共同数据")
        
        print(f"回测期间: {common_dates[0].date()} 到 {common_dates[-1].date()}")
        print(f"交易日数: {len(common_dates)} 天")
        print(f"回测资产: {', '.join(price_data.keys())}")
        
        # 创建交易日管理器
        trading_days = TradingDays(common_dates)
        
        # 2. 初始化状态
        cash = self.initial_cash
        positions = {}  # symbol -> Position
        
        # 初始化持仓
        for symbol in price_data.keys():
            positions[symbol] = Position(
                asset=AssetInfo(symbol, symbol),
                quantity=0.0,
                value=0.0
            )
        
        total_invested = 0.0
        
        # 3. 事件循环
        for date in common_dates:
            # 获取当日所有资产价格
            current_prices = {}
            for symbol, df in aligned_price_data.items():
                if date in df.index:
                    current_prices[symbol] = df.loc[date, 'close']
            
            # 更新持仓价值
            for symbol, position in positions.items():
                if symbol in current_prices:
                    position.update_value(current_prices[symbol])
            
            # 检查当前日期是否为交易日（检查是否在所有资产的价格数据中都存在）
            is_trading_day = bool(current_prices) 
            
            # 准备策略参数
            strategy_params = {
                'is_trading_day': is_trading_day,
                'date': date,
                'current_prices': current_prices,
                'current_cash': cash,
                'current_positions': positions.copy(),
                'trading_days': trading_days
            }
            
            # 添加额外数据
            if additional_data and date in additional_data.index:
                for column, value in additional_data.loc[date].items():
                    strategy_params[column] = value
            
            # 获取交易信号
            signals = strategy.generate_signals(**strategy_params)
            
            # 执行交易
            for symbol, signal in signals.items():
                if symbol not in current_prices:
                    continue
                    
                action = signal['action']
                quantity = signal.get('quantity', 0)
                amount = signal.get('amount', 0)
                
                price = current_prices[symbol]
                
                if action == 'buy' and quantity > 0:
                    # 检查现金是否足够
                    if cash >= amount:
                        cash -= amount
                        positions[symbol].quantity += quantity
                        positions[symbol].update_value(price)
                        total_invested += amount
                        
                        self.trade_records.append({
                            'date': date,
                            'asset': symbol,
                            'action': 'buy',
                            'price': price,
                            'quantity': quantity,
                            'amount': amount,
                            'cash': cash,
                            'description': signal.get('description', '')
                        })
                
                elif action == 'sell' and quantity > 0:
                    # 检查持仓是否足够
                    if positions[symbol].quantity >= quantity:
                        positions[symbol].quantity -= quantity
                        cash += amount
                        positions[symbol].update_value(price)
                        
                        self.trade_records.append({
                            'date': date,
                            'asset': symbol,
                            'action': 'sell',
                            'price': price,
                            'quantity': quantity,
                            'amount': amount,
                            'cash': cash,
                            'description': signal.get('description', '')
                        })
            
            # 记录每日持仓
            total_position_value = sum(pos.value for pos in positions.values())
            total_assets = cash + total_position_value
            
            daily_record = {
                'date': date,
                'cash': cash,
                'total_assets': total_assets,
                'total_invested': total_invested
            }
            
            # 记录每个资产的信息
            for symbol, position in positions.items():
                daily_record[f'{symbol}_quantity'] = position.quantity
                daily_record[f'{symbol}_value'] = position.value
                if symbol in current_prices:
                    daily_record[f'{symbol}_price'] = current_prices[symbol]
            
            self.daily_positions.append(daily_record)
        
        # 4. 计算绩效指标
        performance = self.calculate_performance(common_dates)
        
        # 准备返回的daily_positions DataFrame，设置日期索引
        daily_positions_df = pd.DataFrame(self.daily_positions)
        daily_positions_df.set_index('date', inplace=True)
        
        return {
            'strategy_name': strategy.name,
            'trade_records': pd.DataFrame(self.trade_records),
            'daily_positions': daily_positions_df,
            'performance': performance,
            'final_positions': positions
        }
    
    def calculate_performance(self, dates: pd.DatetimeIndex) -> Dict:
        """计算绩效指标"""
        if not self.daily_positions:
            return {}
        
        position_df = pd.DataFrame(self.daily_positions)
        position_df.set_index('date', inplace=True)
        
        # 基础指标
        initial_assets = self.initial_cash
        final_assets = position_df['total_assets'].iloc[-1]
        total_invested = position_df['total_invested'].iloc[-1]
        final_cash = position_df['cash'].iloc[-1]
        
        # 计算投资部分的最终价值（持仓价值）
        final_position_value = final_assets - final_cash
        
        # 收益率计算：
        # 定投策略的收益率应该考虑总资产的收益（包括持仓价值和剩余现金）
        # 总收益率 = (最终总资产 - 总投入) / 总投入
        absolute_return = final_assets - total_invested
        total_return = (final_assets / total_invested - 1) * 100 if total_invested > 0 else 0
        
        # 年化收益率
        days = (dates[-1] - dates[0]).days
        years = days / 365
        annual_return = ((final_assets / total_invested) ** (1 / years) - 1) * 100 if total_invested > 0 and years > 0 else 0
        
        # 获取总资产价格序列（用于计算绩效指标）
        total_assets_series = position_df['total_assets']
        
        # 重用资产绩效计算逻辑，传入总资产序列
        asset_performance = MultiAssetBacktestEngine._calculate_single_asset_performance(total_assets_series, 'total_assets')
        
        return {
            'initial_cash': initial_assets,
            'total_invested': total_invested,
            'final_assets': final_assets,
            'final_cash': final_cash,
            'final_position_value': final_position_value,
            'absolute_return': absolute_return,
            'total_return_pct': total_return,
            'annual_return_pct': annual_return,
            'max_drawdown_pct': asset_performance['max_drawdown_pct'],
            'max_drawdown_days': asset_performance['max_drawdown_days'],
            'volatility_pct': asset_performance['volatility_pct'],
            'sharpe_ratio': asset_performance['sharpe_ratio'],
            'trade_count': len(self.trade_records),
            'backtest_days': days
        }
    
    
    @staticmethod
    def calculate_asset_performance(price_data, start_date, end_date):
        """
        计算单个资产的性能指标
        """
        from datetime import datetime
        import pandas as pd
        import numpy as np
        
        asset_performance = {}
        
        for symbol, df in price_data.items():
            # 筛选指定日期范围的数据
            df_filtered = df[(df.index >= pd.Timestamp(start_date)) & (df.index <= pd.Timestamp(end_date))].copy()
            
            if df_filtered.empty:
                print(f"⚠️  {symbol} 在指定日期范围内没有数据")
                continue
            
            # 确保数据按日期排序
            df_filtered = df_filtered.sort_index()
            
            # 获取价格数据
            prices = df_filtered['close'].dropna()
            
            if len(prices) < 2:
                print(f"⚠️  {symbol} 数据点不足，无法计算性能指标")
                continue
            
            # 使用通用的资产绩效计算方法
            performance = MultiAssetBacktestEngine._calculate_single_asset_performance(prices, symbol)
            if performance:
                asset_performance[symbol] = performance
        
        return asset_performance
    
    @staticmethod
    def _calculate_single_asset_performance(prices, symbol):
        """
        计算单个资产的绩效指标
        """
        import numpy as np
        import pandas as pd
        
        # 计算基础指标
        initial_price = prices.iloc[0]
        final_price = prices.iloc[-1]
        
        # 总收益率
        total_return = (final_price / initial_price - 1) * 100
        
        # 计算年化收益率
        start_dt = prices.index[0].date()
        end_dt = prices.index[-1].date()
        days = (end_dt - start_dt).days
        years = days / 365.25 if days > 0 else 1
        annual_return = ((final_price / initial_price) ** (1 / years) - 1) * 100 if years > 0 else 0
        
        # 计算每日收益率
        daily_returns = prices.pct_change().dropna()
        
        # 计算波动率（年化）
        if len(daily_returns) > 1:
            volatility = daily_returns.std() * np.sqrt(252) * 100
        else:
            volatility = 0
        
        # 夏普比率（假设无风险利率为3%）
        risk_free_rate = 3.0
        sharpe_ratio = (annual_return - risk_free_rate) / volatility if volatility > 0 else 0
        
        # 最大回撤
        cumulative = (1 + daily_returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min() * 100
        
        # 计算最大回撤持续天数
        max_drawdown_days = 0
        if max_drawdown < 0:
            max_drawdown_idx = drawdown.idxmin()
            max_drawdown_date = max_drawdown_idx.date()
            # 找到从哪个日期开始回撤
            period = cumulative[cumulative.index <= max_drawdown_idx]
            recovery_max = period.expanding().max()
            start_recovery_idx = period[period == recovery_max].last_valid_index()
            if start_recovery_idx:
                max_drawdown_days = (max_drawdown_idx.date() - start_recovery_idx.date()).days
        
        return {
            'total_return_pct': total_return,
            'annual_return_pct': annual_return,
            'volatility_pct': volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown_pct': max_drawdown,
            'max_drawdown_days': max_drawdown_days,
            'initial_price': initial_price,
            'final_price': final_price,
            'data_points': len(prices)
        }
    

    def generate_report(self, backtest_result: Dict):
        """生成回测报告"""
        return Reporting.generate_strategy_report(backtest_result)

    def visualize(self, backtest_result: Dict):
        """可视化回测结果"""
        Reporting.visualize_strategy_result(backtest_result)

    @staticmethod
    def verify_index_following(backtest_result: Dict, price_data: Dict[str, pd.DataFrame], target_symbol: str) -> Dict:
        """
        验证定投策略是否正确跟随目标指数
        
        定投策略的跟随性验证方法：
        1. 计算定投的累计收益率 = (持仓价值 - 累计投入) / 累计投入
        2. 计算指数的累计收益率 = (当前价格 - 基准价格) / 基准价格
        3. 比较这两个收益率序列的相关性
        
        参数:
            backtest_result: 回测结果
            price_data: 价格数据字典
            target_symbol: 目标指数代码
        
        返回:
            验证结果字典，包含相关性等指标
        """
        if target_symbol not in price_data:
            print(f"⚠️  目标指数 {target_symbol} 不在价格数据中")
            return {}
        
        # 获取每日持仓数据
        daily_positions = backtest_result['daily_positions']
        if daily_positions.empty:
            print("⚠️  每日持仓数据为空")
            return {}
        
        # 获取目标指数价格数据
        target_price_df = price_data[target_symbol]
          
        # 对齐日期
        common_dates = daily_positions.index.intersection(target_price_df.index)
        if len(common_dates) == 0:
            print("⚠️  没有共同的日期")
            return {}
        
        # 提取持仓价值、累计投入和指数价格
        position_values = daily_positions.loc[common_dates, f'{target_symbol}_value']
        total_invested = daily_positions.loc[common_dates, 'total_invested']
        
        # 确保index_prices的长度与common_dates一致，处理重复日期
        index_prices_subset = target_price_df.loc[common_dates, 'close']
        if len(index_prices_subset) != len(common_dates):
            # 去重，保留最后一个
            index_prices = index_prices_subset[~index_prices_subset.index.duplicated(keep='last')]
            # 重新对齐
            index_prices = index_prices.reindex(common_dates)
        else:
            index_prices = index_prices_subset
        
        # 计算定投的累计收益率
        # 累计收益率 = (持仓价值 - 累计投入) / 累计投入
        # 避免除以0，将total_invested为0的日期的收益率设为0
        strategy_returns = pd.Series(index=common_dates, dtype=float)
        valid_invested = total_invested > 0
        strategy_returns.loc[valid_invested] = (position_values.loc[valid_invested] - total_invested.loc[valid_invested]) / total_invested.loc[valid_invested]
        strategy_returns.loc[~valid_invested] = 0.0
        
        # 计算指数本身的累计收益率（正确方法）
        # 指数收益率 = (当前价格 - 初始价格) / 初始价格
        initial_index_price = index_prices.iloc[0]
        index_returns = (index_prices - initial_index_price) / initial_index_price
        
        # 确保索引完全一致
        assert len(strategy_returns) == len(index_returns), f"长度不匹配: strategy_returns={len(strategy_returns)}, index_returns={len(index_returns)}"
        assert (strategy_returns.index == index_returns.index).all(), "索引不完全一致"
        
        # 移除NaN值
        strategy_returns_clean = strategy_returns.dropna()
        index_returns_clean = index_returns.dropna()
        
        # 使用交集确保索引一致
        common_clean_dates = strategy_returns_clean.index.intersection(index_returns_clean.index)
        strategy_returns_aligned = strategy_returns_clean.loc[common_clean_dates]
        index_returns_aligned = index_returns_clean.loc[common_clean_dates]
        
        # 计算相关性
        if len(strategy_returns_aligned) > 1:
            correlation = strategy_returns_aligned.corr(index_returns_aligned)
        else:
            correlation = 0.0
        
        # 计算跟踪误差（Tracking Error）
        # 跟踪误差 = 定投收益率与指数收益率差异的标准差
        if len(strategy_returns_aligned) > 1:
            tracking_error = (strategy_returns_aligned - index_returns_aligned).std() * 100
        else:
            tracking_error = 0.0
        
        # 计算信息比率（Information Ratio）
        # 信息比率 = (定投收益率 - 指数收益率) / 跟踪误差
        if len(strategy_returns_aligned) > 1 and tracking_error > 0:
            excess_return = strategy_returns_aligned.mean() - index_returns_aligned.mean()
            information_ratio = (excess_return * 100) / tracking_error
        else:
            information_ratio = 0.0
        
        # 计算最终收益率的差异
        final_strategy_return = strategy_returns_aligned.iloc[-1]
        final_index_return = index_returns_aligned.iloc[-1]
        return_difference = final_strategy_return - final_index_return
        
        verification_result = {
            'correlation': correlation,
            'tracking_error_pct': tracking_error,
            'information_ratio': information_ratio,
            'final_strategy_return_pct': final_strategy_return * 100,
            'final_index_return_pct': final_index_return * 100,
            'return_difference_pct': return_difference * 100,
            'data_points': len(common_clean_dates)
        }
        
        # 打印验证结果
        print(f"\n{'='*60}")
        print(f"📊 指数跟随性验证 - 目标: {target_symbol}")
        print(f"{'='*60}")
        print(f"相关性系数: {correlation:.4f} (越接近1越好)")
        print(f"跟踪误差: {tracking_error:.2f}% (越小越好)")
        print(f"信息比率: {information_ratio:.4f}")
        print(f"定投最终收益率: {final_strategy_return*100:.2f}%")
        print(f"指数最终收益率: {final_index_return*100:.2f}%")
        print(f"收益率差异: {return_difference*100:.2f}%")
        print(f"数据点数: {len(common_clean_dates)}")
        
        # 判断跟随性
        if correlation >= 0.95:
            print(f"✅ 跟随性优秀 (相关性 >= 0.95)")
        elif correlation >= 0.90:
            print(f"⚠️  跟随性良好 (相关性 >= 0.90)")
        elif correlation >= 0.80:
            print(f"⚠️  跟随性一般 (相关性 >= 0.80)")
        else:
            print(f"❌ 跟随性较差 (相关性 < 0.80)")
        
        print(f"{'='*60}")
        
        return verification_result
