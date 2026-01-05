import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from typing import Dict, List, Optional, Tuple, Any


class Reporting:
    """报告和可视化类 - 处理策略和资产的报告与可视化"""
    
    @staticmethod
    def generate_strategy_report(backtest_result: Dict):
        """生成单个策略的回测报告"""
        performance = backtest_result['performance']
        final_positions = backtest_result['final_positions']
        
        print("\n" + "="*60)
        print("📊 多资产回测报告")
        print("="*60)
        print(f"策略名称: {backtest_result['strategy_name']}")
        print(f"回测天数: {performance['backtest_days']} 天 ({performance['backtest_days']/365:.1f} 年)")
        print(f"交易次数: {performance['trade_count']} 次")
        print("-"*60)
        print(f"总投入金额: {performance['total_invested']:,.2f} 元")
        print(f"最终总资产: {performance['final_assets']:,.2f} 元")
        print(f"绝对收益: {performance['absolute_return']:,.2f} 元")
        print(f"总收益率: {performance['total_return_pct']:.2f}%")
        print(f"年化收益率: {performance['annual_return_pct']:.2f}%")
        print(f"最大回撤: {performance['max_drawdown_pct']:.2f}% (持续{performance['max_drawdown_days']}天)")
        print(f"年化波动率: {performance['volatility_pct']:.2f}%")
        print(f"夏普比率: {performance['sharpe_ratio']:.2f}")
        
        print("\n最终持仓:")
        for symbol, position in final_positions.items():
            if position.quantity > 0:
                print(f"  {symbol}: {position.quantity:.4f} 份, 价值 {position.value:,.2f} 元")
        
        print("="*60)
        
        return performance
    
    @staticmethod
    def generate_comparison_report(performances: Dict, asset_performances: Dict = None):
        """
        生成策略和资产的比较报告 (转置版 - 行为指标，列为策略/资产)
        
        参数:
            performances: 策略绩效字典 {strategy_name: performance}
            asset_performances: 资产绩效字典 {asset_symbol: performance}
        """
        # 收集所有策略和资产的名称
        all_names = list(performances.keys())
        if asset_performances:
            all_names.extend([f"基础资产-{symbol}" for symbol in asset_performances.keys()])
        
        # 定义要显示的指标
        metrics = {
            '总投入金额': [],
            '最终总资产': [],
            '绝对收益': [],
            '总收益率(%)': [],
            '年化收益率(%)': [],
            '最大回撤(%)': [],
            '夏普比率': [],
            '交易次数': []
        }
        
        # 为每个名称收集指标数据
        for strategy_name in performances.keys():
            perf = performances[strategy_name]
            metrics['总投入金额'].append(f"{perf['total_invested']:,.2f}")
            metrics['最终总资产'].append(f"{perf['final_assets']:,.2f}")
            metrics['绝对收益'].append(f"{perf['absolute_return']:,.2f}")
            metrics['总收益率(%)'].append(f"{perf['total_return_pct']:.2f}")
            metrics['年化收益率(%)'].append(f"{perf['annual_return_pct']:.2f}")
            metrics['最大回撤(%)'].append(f"{perf['max_drawdown_pct']:.2f}")
            metrics['夏普比率'].append(f"{perf['sharpe_ratio']:.2f}")
            metrics['交易次数'].append(perf['trade_count'])
        
        # 添加资产性能数据
        if asset_performances:
            for symbol in asset_performances.keys():
                perf = asset_performances[symbol]
                metrics['总投入金额'].append("N/A")
                metrics['最终总资产'].append("N/A")
                metrics['绝对收益'].append("N/A")
                metrics['总收益率(%)'].append(f"{perf['total_return_pct']:.2f}")
                metrics['年化收益率(%)'].append(f"{perf['annual_return_pct']:.2f}")
                metrics['最大回撤(%)'].append(f"{perf['max_drawdown_pct']:.2f}")
                metrics['夏普比率'].append(f"{perf['sharpe_ratio']:.2f}")
                metrics['交易次数'].append("N/A")
        
        # 创建转置的DataFrame
        comparison_df = pd.DataFrame(metrics, index=all_names)
        comparison_df = comparison_df.T  # 转置：行为指标，列为策略/资产
        
        print(comparison_df.to_string())
        
        return comparison_df

