import csv
from typing import List, Dict, Tuple

class MRRCalculator:
    """MRR计算和订阅变动分析类"""
    
    def __init__(self, data_file: str):
        self.data_file = data_file
        self.subscriptions = self._load_data()
        self.metrics = self._calculate_metrics()
    
    def _load_data(self) -> List[Dict]:
        """加载订阅数据"""
        subscriptions = []
        with open(self.data_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                subscriptions.append({
                    'customer_id': row['customer_id'],
                    'last_month_amount': float(row['last_month_amount']),
                    'current_month_amount': float(row['current_month_amount']),
                    'change_type': row['change_type']
                })
        return subscriptions
    
    def _calculate_metrics(self) -> Dict:
        """计算MRR相关指标"""
        # 计算月初MRR（上月所有活跃客户的订阅金额总和）
        beginning_mrr = sum(sub['last_month_amount'] for sub in self.subscriptions)
        
        # 计算月末MRR（本月所有活跃客户的订阅金额总和）
        ending_mrr = sum(sub['current_month_amount'] for sub in self.subscriptions)
        
        # 计算各类变动类型的影响
        new_business = sum(
            sub['current_month_amount'] 
            for sub in self.subscriptions 
            if sub['change_type'] == '新购'
        )
        
        churn = sum(
            sub['last_month_amount'] 
            for sub in self.subscriptions 
            if sub['change_type'] == '流失'
        )
        
        expansion = sum(
            sub['current_month_amount'] - sub['last_month_amount']
            for sub in self.subscriptions 
            if sub['change_type'] == '升级'
        )
        
        contraction = sum(
            sub['current_month_amount'] - sub['last_month_amount']
            for sub in self.subscriptions 
            if sub['change_type'] == '降级'
        )
        
        # 计算净MRR变动
        net_mrr_change = ending_mrr - beginning_mrr
        
        # 验证计算一致性
        calculated_net = new_business - churn + expansion + contraction
        assert abs(net_mrr_change - calculated_net) < 0.001, "MRR计算不一致"
        
        return {
            'beginning_mrr': beginning_mrr,
            'ending_mrr': ending_mrr,
            'new_business': new_business,
            'churn': churn,
            'expansion': expansion,
            'contraction': contraction,
            'net_mrr_change': net_mrr_change
        }
    
    def get_waterfall_data(self) -> List[Dict]:
        """获取瀑布图数据"""
        metrics = self.metrics
        
        # 计算各环节的贡献占比（相对于月初MRR）
        beginning_mrr = metrics['beginning_mrr']
        
        return [
            {
                'label': '月初MRR',
                'value': beginning_mrr,
                'change': 0,
                'percentage': 0,
                'cumulative': beginning_mrr
            },
            {
                'label': '新购增加',
                'value': metrics['new_business'],
                'change': metrics['new_business'],
                'percentage': (metrics['new_business'] / beginning_mrr * 100) if beginning_mrr > 0 else 0,
                'cumulative': beginning_mrr + metrics['new_business']
            },
            {
                'label': '流失减少',
                'value': metrics['churn'],
                'change': -metrics['churn'],
                'percentage': (-metrics['churn'] / beginning_mrr * 100) if beginning_mrr > 0 else 0,
                'cumulative': beginning_mrr + metrics['new_business'] - metrics['churn']
            },
            {
                'label': '升级增加',
                'value': metrics['expansion'],
                'change': metrics['expansion'],
                'percentage': (metrics['expansion'] / beginning_mrr * 100) if beginning_mrr > 0 else 0,
                'cumulative': beginning_mrr + metrics['new_business'] - metrics['churn'] + metrics['expansion']
            },
            {
                'label': '降级减少',
                'value': abs(metrics['contraction']),
                'change': metrics['contraction'],
                'percentage': (metrics['contraction'] / beginning_mrr * 100) if beginning_mrr > 0 else 0,
                'cumulative': metrics['ending_mrr']
            },
            {
                'label': '月末MRR',
                'value': metrics['ending_mrr'],
                'change': 0,
                'percentage': 0,
                'cumulative': metrics['ending_mrr']
            }
        ]
    
    def get_metrics_summary(self) -> str:
        """获取指标摘要"""
        metrics = self.metrics
        beginning_mrr = metrics['beginning_mrr']
        
        summary = f"""
===================== MRR 计算摘要 =====================
月初MRR: ${beginning_mrr:,.2f}

变动明细:
  新购增加:    +${metrics['new_business']:,.2f} ({metrics['new_business']/beginning_mrr*100:,.2f}%)
  流失减少:    -${metrics['churn']:,.2f} ({-metrics['churn']/beginning_mrr*100:,.2f}%)
  升级增加:    +${metrics['expansion']:,.2f} ({metrics['expansion']/beginning_mrr*100:,.2f}%)
  降级减少:    ${metrics['contraction']:,.2f} ({metrics['contraction']/beginning_mrr*100:,.2f}%)

净MRR变动: ${metrics['net_mrr_change']:,.2f}
月末MRR:   ${metrics['ending_mrr']:,.2f}

验证:
  月初MRR + 新购 - 流失 + 升级 + 降级 = 月末MRR
  ${beginning_mrr:,.2f} + ${metrics['new_business']:,.2f} - ${metrics['churn']:,.2f} + ${metrics['expansion']:,.2f} + ${metrics['contraction']:,.2f} = ${metrics['ending_mrr']:,.2f}
========================================================
"""
        return summary
    
    def get_change_type_stats(self) -> Dict:
        """获取各类变动类型的统计"""
        stats = {}
        for sub in self.subscriptions:
            ct = sub['change_type']
            if ct not in stats:
                stats[ct] = {
                    'count': 0,
                    'last_month_total': 0,
                    'current_month_total': 0,
                    'net_change': 0
                }
            stats[ct]['count'] += 1
            stats[ct]['last_month_total'] += sub['last_month_amount']
            stats[ct]['current_month_total'] += sub['current_month_amount']
            stats[ct]['net_change'] += sub['current_month_amount'] - sub['last_month_amount']
        return stats

if __name__ == "__main__":
    calculator = MRRCalculator('subscription_monthly_changes.csv')
    print(calculator.get_metrics_summary())
