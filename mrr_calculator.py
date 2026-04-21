import csv
import argparse
import logging
from typing import List, Dict, Optional
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MRRCalculationError(Exception):
    """MRR计算相关的自定义异常"""
    pass


class DataValidationError(MRRCalculationError):
    """数据验证错误"""
    pass


class FileOperationError(MRRCalculationError):
    """文件操作错误"""
    pass


class MRRCalculator:
    """MRR计算和订阅变动分析类"""
    
    def __init__(self, data_file: str):
        """
        初始化MRR计算器
        
        参数:
            data_file: 订阅数据文件路径
            
        异常:
            FileOperationError: 文件不存在或无法读取
            DataValidationError: 数据格式错误或验证失败
        """
        self.data_file = data_file
        self.subscriptions: List[Dict] = []
        self.metrics: Dict = {}
        
        # 验证文件存在性
        self._validate_file_exists()
        
        # 加载数据
        self.subscriptions = self._load_data()
        
        # 验证数据格式
        self._validate_data_format()
        
        # 计算指标
        self.metrics = self._calculate_metrics()
    
    def _validate_file_exists(self):
        """验证文件是否存在"""
        try:
            file_path = Path(self.data_file)
            if not file_path.exists():
                raise FileOperationError(f"文件不存在: {self.data_file}")
            if not file_path.is_file():
                raise FileOperationError(f"路径不是文件: {self.data_file}")
        except MRRCalculationError:
            raise
        except Exception as e:
            raise FileOperationError(f"验证文件时发生错误: {e}")
    
    def _load_data(self) -> List[Dict]:
        """
        加载订阅数据
        
        返回:
            订阅数据列表
            
        异常:
            FileOperationError: 文件读取失败
            DataValidationError: 数据格式错误
        """
        subscriptions = []
        
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                # 检查必需的列
                required_columns = ['customer_id', 'last_month_amount', 'current_month_amount', 'change_type']
                missing_columns = [col for col in required_columns if col not in reader.fieldnames]
                
                if missing_columns:
                    raise DataValidationError(
                        f"CSV文件缺少必需的列: {', '.join(missing_columns)}。"
                        f"必需列: {', '.join(required_columns)}"
                    )
                
                # 读取数据
                row_number = 1
                for row in reader:
                    row_number += 1
                    try:
                        subscription = {
                            'customer_id': row['customer_id'].strip(),
                            'last_month_amount': float(row['last_month_amount']),
                            'current_month_amount': float(row['current_month_amount']),
                            'change_type': row['change_type'].strip()
                        }
                        
                        # 验证金额非负
                        if subscription['last_month_amount'] < 0:
                            raise ValueError(f"上月金额不能为负数: {subscription['last_month_amount']}")
                        if subscription['current_month_amount'] < 0:
                            raise ValueError(f"本月金额不能为负数: {subscription['current_month_amount']}")
                        
                        subscriptions.append(subscription)
                        
                    except ValueError as e:
                        raise DataValidationError(
                            f"第 {row_number} 行数据格式错误: {e}。"
                            f"数据行: {row}"
                        )
        
        except FileNotFoundError:
            raise FileOperationError(f"文件未找到: {self.data_file}")
        except PermissionError:
            raise FileOperationError(f"没有权限读取文件: {self.data_file}")
        except UnicodeDecodeError:
            raise FileOperationError(f"文件编码错误，请确保文件是UTF-8编码: {self.data_file}")
        except csv.Error as e:
            raise FileOperationError(f"CSV文件解析错误: {e}")
        except MRRCalculationError:
            raise
        except Exception as e:
            raise FileOperationError(f"读取文件时发生未知错误: {e}")
        
        if not subscriptions:
            raise DataValidationError("CSV文件中没有有效的订阅数据")
        
        return subscriptions
    
    def _validate_data_format(self):
        """验证数据格式和业务逻辑"""
        valid_change_types = {'新购', '续费', '流失', '升级', '降级'}
        
        for i, sub in enumerate(self.subscriptions, 1):
            change_type = sub['change_type']
            
            # 验证变动类型
            if change_type not in valid_change_types:
                raise DataValidationError(
                    f"第 {i} 条记录的变动类型无效: '{change_type}'。"
                    f"有效类型: {', '.join(valid_change_types)}"
                )
            
            # 验证各类型的金额逻辑
            last_amount = sub['last_month_amount']
            current_amount = sub['current_month_amount']
            
            if change_type == '新购':
                if last_amount != 0:
                    raise DataValidationError(
                        f"第 {i} 条记录(新购客户)逻辑错误: "
                        f"新购客户上月金额应为0，但实际为 {last_amount}"
                    )
                if current_amount <= 0:
                    raise DataValidationError(
                        f"第 {i} 条记录(新购客户)逻辑错误: "
                        f"新购客户本月金额应大于0，但实际为 {current_amount}"
                    )
            
            elif change_type == '流失':
                if last_amount <= 0:
                    raise DataValidationError(
                        f"第 {i} 条记录(流失客户)逻辑错误: "
                        f"流失客户上月金额应大于0，但实际为 {last_amount}"
                    )
                if current_amount != 0:
                    raise DataValidationError(
                        f"第 {i} 条记录(流失客户)逻辑错误: "
                        f"流失客户本月金额应为0，但实际为 {current_amount}"
                    )
            
            elif change_type == '续费':
                if last_amount <= 0:
                    raise DataValidationError(
                        f"第 {i} 条记录(续费客户)逻辑错误: "
                        f"续费客户上月金额应大于0，但实际为 {last_amount}"
                    )
                if last_amount != current_amount:
                    raise DataValidationError(
                        f"第 {i} 条记录(续费客户)逻辑错误: "
                        f"续费客户上月和本月金额应相等，但实际为 {last_amount} vs {current_amount}"
                    )
            
            elif change_type == '升级':
                if last_amount <= 0:
                    raise DataValidationError(
                        f"第 {i} 条记录(升级客户)逻辑错误: "
                        f"升级客户上月金额应大于0，但实际为 {last_amount}"
                    )
                if current_amount <= last_amount:
                    raise DataValidationError(
                        f"第 {i} 条记录(升级客户)逻辑错误: "
                        f"升级客户本月金额应大于上月金额，但实际为 {current_amount} <= {last_amount}"
                    )
            
            elif change_type == '降级':
                if last_amount <= 0:
                    raise DataValidationError(
                        f"第 {i} 条记录(降级客户)逻辑错误: "
                        f"降级客户上月金额应大于0，但实际为 {last_amount}"
                    )
                if current_amount <= 0:
                    raise DataValidationError(
                        f"第 {i} 条记录(降级客户)逻辑错误: "
                        f"降级客户本月金额应大于0（否则为流失），但实际为 {current_amount}"
                    )
                if current_amount >= last_amount:
                    raise DataValidationError(
                        f"第 {i} 条记录(降级客户)逻辑错误: "
                        f"降级客户本月金额应小于上月金额，但实际为 {current_amount} >= {last_amount}"
                    )
    
    def _calculate_metrics(self) -> Dict:
        """
        计算MRR相关指标
        
        返回:
            MRR指标字典
            
        异常:
            DataValidationError: 计算验证失败
        """
        try:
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
            if abs(net_mrr_change - calculated_net) > 0.001:
                raise DataValidationError(
                    f"MRR计算不一致。"
                    f"方式1(月末-月初): {net_mrr_change}, "
                    f"方式2(各类变动合计): {calculated_net}。"
                    f"差值: {abs(net_mrr_change - calculated_net)}"
                )
            
            return {
                'beginning_mrr': beginning_mrr,
                'ending_mrr': ending_mrr,
                'new_business': new_business,
                'churn': churn,
                'expansion': expansion,
                'contraction': contraction,
                'net_mrr_change': net_mrr_change
            }
            
        except MRRCalculationError:
            raise
        except Exception as e:
            raise DataValidationError(f"计算MRR指标时发生错误: {e}")
    
    def get_waterfall_data(self) -> List[Dict]:
        """
        获取瀑布图数据
        
        返回:
            瀑布图数据列表，包含每个环节的标签、金额、变动、占比和累计值
        """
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
        """
        获取指标摘要
        
        返回:
            格式化的指标摘要字符串
        """
        metrics = self.metrics
        beginning_mrr = metrics['beginning_mrr']
        
        summary = f"""
===================== MRR 计算摘要 =====================
数据文件: {self.data_file}
客户总数: {len(self.subscriptions)}

月初MRR: ${beginning_mrr:,.2f}

变动明细:
  新购增加:    +${metrics['new_business']:,.2f} ({metrics['new_business']/beginning_mrr*100:,.2f}%)
  流失减少:    -${metrics['churn']:,.2f} ({-metrics['churn']/beginning_mrr*100:,.2f}%)
  升级增加:    +${metrics['expansion']:,.2f} ({metrics['expansion']/beginning_mrr*100:,.2f}%)
  降级减少:    ${metrics['contraction']:,.2f} ({metrics['contraction']/beginning_mrr*100:,.2f}%)

净MRR变动: ${metrics['net_mrr_change']:,.2f} ({metrics['net_mrr_change']/beginning_mrr*100:,.2f}%)
月末MRR:   ${metrics['ending_mrr']:,.2f}

验证:
  月初MRR + 新购 - 流失 + 升级 + 降级 = 月末MRR
  ${beginning_mrr:,.2f} + ${metrics['new_business']:,.2f} - ${metrics['churn']:,.2f} + ${metrics['expansion']:,.2f} + ${metrics['contraction']:,.2f} = ${metrics['ending_mrr']:,.2f}
========================================================
"""
        return summary
    
    def get_change_type_stats(self) -> Dict:
        """
        获取各类变动类型的统计
        
        返回:
            按变动类型分组的统计字典
        """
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


def main():
    """主函数，支持命令行参数"""
    parser = argparse.ArgumentParser(
        description='计算SaaS订阅月度MRR变动',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python3 mrr_calculator.py -f subscription_monthly_changes.csv
  python3 mrr_calculator.py --file /path/to/your/data.csv
        """
    )
    
    parser.add_argument('-f', '--file', 
                        type=str, 
                        default='subscription_monthly_changes.csv',
                        help='订阅数据文件路径 (默认: subscription_monthly_changes.csv)')
    
    args = parser.parse_args()
    
    try:
        calculator = MRRCalculator(args.file)
        logger.info(calculator.get_metrics_summary())
        
        # 显示各类变动类型统计
        stats = calculator.get_change_type_stats()
        logger.info("\n【各类变动类型详细统计】")
        for ct in sorted(stats.keys()):
            s = stats[ct]
            logger.info(f"\n{ct}:")
            logger.info(f"  客户数量: {s['count']} 位")
            logger.info(f"  上月金额总计: ${s['last_month_total']:,.0f}")
            logger.info(f"  本月金额总计: ${s['current_month_total']:,.0f}")
            logger.info(f"  净变动金额: ${s['net_change']:,.0f}")
        
        return 0
        
    except MRRCalculationError as e:
        logger.error(f"MRR计算错误: {e}")
        return 1
    except Exception as e:
        logger.error(f"发生未知错误: {e}", exc_info=True)
        return 2


if __name__ == "__main__":
    exit(main())
