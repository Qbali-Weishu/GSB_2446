import warnings
import logging
import os
import sys

# ========== 关键：在导入任何 matplotlib 相关模块之前就抑制警告 ==========
# 这确保在导入 font_config、waterfall_chart 等模块时不会显示警告

# 抑制 UserWarning
warnings.filterwarnings('ignore', category=UserWarning)
warnings.filterwarnings('ignore', message='.*Glyph.*missing.*')
warnings.filterwarnings('ignore', message='.*font.*')
warnings.filterwarnings('ignore', message='.*Font.*')
warnings.filterwarnings('ignore', message='.*matplotlib.*')
warnings.filterwarnings('ignore', message='.*writable directory.*')
warnings.filterwarnings('ignore', message='.*cache directory.*')
warnings.filterwarnings('ignore', message='.*MPLCONFIGDIR.*')
warnings.filterwarnings('ignore', message='.*building the font cache.*')

# 配置日志 - 设置 matplotlib 相关日志为 ERROR 级别
logging.getLogger('matplotlib').setLevel(logging.ERROR)
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
logging.getLogger('matplotlib.mathtext').setLevel(logging.ERROR)
logging.getLogger('matplotlib.backends').setLevel(logging.ERROR)

# 配置主日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

import unittest
import csv
import argparse
import tempfile
from pathlib import Path
from typing import List, Dict

from mrr_calculator import (
    MRRCalculator, 
    MRRCalculationError, 
    FileOperationError, 
    DataValidationError
)
from waterfall_chart import create_waterfall_chart
from font_config import configure_matplotlib_fonts, suppress_font_warnings


class TestMRRCalculation(unittest.TestCase):
    """测试MRR计算和瀑布图数据一致性"""
    
    DATA_FILE: str = 'subscription_monthly_changes.csv'
    TEST_DATA_DIR: str = None
    original_data: List[Dict] = []
    calculator: MRRCalculator = None
    metrics: Dict = {}
    waterfall_data: List[Dict] = []
    
    @classmethod
    def setUpClass(cls):
        """设置测试环境"""
        # 静默所有字体警告
        suppress_font_warnings()
        
        # 配置中文字体（静默模式）
        font_configured = configure_matplotlib_fonts(force_refresh=True, silent=True)
        if font_configured:
            logger.info("中文字体配置成功")
        else:
            logger.debug("中文字体配置失败，中文可能显示为方块")
        
        # 检查数据文件是否存在
        if not os.path.exists(cls.DATA_FILE):
            raise FileNotFoundError(f"测试数据文件不存在: {cls.DATA_FILE}")
        
        # 加载原始数据用于验证
        cls.original_data = []
        with open(cls.DATA_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                cls.original_data.append({
                    'customer_id': row['customer_id'],
                    'last_month_amount': float(row['last_month_amount']),
                    'current_month_amount': float(row['current_month_amount']),
                    'change_type': row['change_type']
                })
        
        # 创建计算器实例
        cls.calculator = MRRCalculator(cls.DATA_FILE)
        cls.metrics = cls.calculator.metrics
        cls.waterfall_data = cls.calculator.get_waterfall_data()
        
        # 创建临时目录用于测试
        cls.TEST_DATA_DIR = tempfile.mkdtemp(prefix='mrr_test_')
        logger.info(f"创建临时测试目录: {cls.TEST_DATA_DIR}")
    
    @classmethod
    def tearDownClass(cls):
        """清理测试环境"""
        # 清理临时目录
        if cls.TEST_DATA_DIR and os.path.exists(cls.TEST_DATA_DIR):
            import shutil
            shutil.rmtree(cls.TEST_DATA_DIR)
            logger.info(f"清理临时测试目录: {cls.TEST_DATA_DIR}")
    
    # ========== MRR计算测试 ==========
    
    def test_beginning_mrr_calculation(self):
        """测试月初MRR计算"""
        expected_beginning = sum(sub['last_month_amount'] for sub in self.original_data)
        
        self.assertEqual(
            self.metrics['beginning_mrr'],
            expected_beginning,
            f"月初MRR计算错误: 预期 {expected_beginning}, 实际 {self.metrics['beginning_mrr']}"
        )
        logger.info(f"✓ 月初MRR计算正确: ${expected_beginning:,.2f}")
    
    def test_ending_mrr_calculation(self):
        """测试月末MRR计算"""
        expected_ending = sum(sub['current_month_amount'] for sub in self.original_data)
        
        self.assertEqual(
            self.metrics['ending_mrr'],
            expected_ending,
            f"月末MRR计算错误: 预期 {expected_ending}, 实际 {self.metrics['ending_mrr']}"
        )
        logger.info(f"✓ 月末MRR计算正确: ${expected_ending:,.2f}")
    
    def test_new_business_calculation(self):
        """测试新购收入计算"""
        expected_new = sum(
            sub['current_month_amount'] 
            for sub in self.original_data 
            if sub['change_type'] == '新购'
        )
        
        self.assertEqual(
            self.metrics['new_business'],
            expected_new,
            f"新购收入计算错误: 预期 {expected_new}, 实际 {self.metrics['new_business']}"
        )
        logger.info(f"✓ 新购收入计算正确: +${expected_new:,.2f}")
    
    def test_churn_calculation(self):
        """测试流失收入计算"""
        expected_churn = sum(
            sub['last_month_amount'] 
            for sub in self.original_data 
            if sub['change_type'] == '流失'
        )
        
        self.assertEqual(
            self.metrics['churn'],
            expected_churn,
            f"流失收入计算错误: 预期 {expected_churn}, 实际 {self.metrics['churn']}"
        )
        logger.info(f"✓ 流失收入计算正确: -${expected_churn:,.2f}")
    
    def test_expansion_calculation(self):
        """测试升级收入计算"""
        expected_expansion = sum(
            sub['current_month_amount'] - sub['last_month_amount']
            for sub in self.original_data 
            if sub['change_type'] == '升级'
        )
        
        self.assertEqual(
            self.metrics['expansion'],
            expected_expansion,
            f"升级收入计算错误: 预期 {expected_expansion}, 实际 {self.metrics['expansion']}"
        )
        logger.info(f"✓ 升级收入计算正确: +${expected_expansion:,.2f}")
    
    def test_contraction_calculation(self):
        """测试降级收入计算"""
        expected_contraction = sum(
            sub['current_month_amount'] - sub['last_month_amount']
            for sub in self.original_data 
            if sub['change_type'] == '降级'
        )
        
        self.assertEqual(
            self.metrics['contraction'],
            expected_contraction,
            f"降级收入计算错误: 预期 {expected_contraction}, 实际 {self.metrics['contraction']}"
        )
        logger.info(f"✓ 降级收入计算正确: ${expected_contraction:,.2f}")
    
    def test_net_mrr_change_consistency(self):
        """测试净MRR变动一致性"""
        net_change_1 = self.metrics['ending_mrr'] - self.metrics['beginning_mrr']
        
        net_change_2 = (
            self.metrics['new_business'] - 
            self.metrics['churn'] + 
            self.metrics['expansion'] + 
            self.metrics['contraction']
        )
        
        self.assertAlmostEqual(
            net_change_1,
            net_change_2,
            places=2,
            msg=f"净MRR变动不一致: 方式1 {net_change_1}, 方式2 {net_change_2}"
        )
        logger.info(f"✓ 净MRR变动一致性验证通过: ${net_change_1:,.2f}")
    
    # ========== 瀑布图数据测试 ==========
    
    def test_waterfall_data_consistency(self):
        """测试瀑布图数据与明细一致性"""
        waterfall_map = {
            '月初MRR': 'beginning_mrr',
            '新购增加': 'new_business',
            '流失减少': 'churn',
            '升级增加': 'expansion',
            '降级减少': 'contraction',
            '月末MRR': 'ending_mrr'
        }
        
        for item in self.waterfall_data:
            label = item['label']
            metric_key = waterfall_map.get(label)
            
            if metric_key:
                if label in ['月初MRR', '月末MRR']:
                    self.assertEqual(
                        item['value'],
                        self.metrics[metric_key],
                        f"瀑布图 {label} 数据不一致"
                    )
                elif label == '流失减少':
                    self.assertEqual(
                        item['value'],
                        self.metrics[metric_key],
                        f"瀑布图 {label} 数据不一致"
                    )
                elif label == '降级减少':
                    self.assertEqual(
                        item['value'],
                        abs(self.metrics[metric_key]),
                        f"瀑布图 {label} 数据不一致"
                    )
        
        logger.info("✓ 瀑布图数据与明细一致性验证通过")
    
    def test_waterfall_cumulative_consistency(self):
        """测试瀑布图累计值一致性"""
        cumulative = [item['cumulative'] for item in self.waterfall_data]
        
        self.assertEqual(
            cumulative[0],
            self.metrics['beginning_mrr'],
            "瀑布图初始累计值错误"
        )
        
        self.assertEqual(
            cumulative[-1],
            self.metrics['ending_mrr'],
            "瀑布图最终累计值错误"
        )
        
        expected_cumulative = [
            self.metrics['beginning_mrr'],
            self.metrics['beginning_mrr'] + self.metrics['new_business'],
            self.metrics['beginning_mrr'] + self.metrics['new_business'] - self.metrics['churn'],
            self.metrics['beginning_mrr'] + self.metrics['new_business'] - self.metrics['churn'] + self.metrics['expansion'],
            self.metrics['ending_mrr'],
            self.metrics['ending_mrr']
        ]
        
        for i, (actual, expected) in enumerate(zip(cumulative, expected_cumulative)):
            self.assertEqual(
                actual,
                expected,
                f"瀑布图第 {i+1} 个累计值错误: 预期 {expected}, 实际 {actual}"
            )
        
        logger.info("✓ 瀑布图累计值一致性验证通过")
    
    def test_percentage_calculation(self):
        """测试贡献占比计算"""
        beginning_mrr = self.metrics['beginning_mrr']
        
        expected_new_pct = (self.metrics['new_business'] / beginning_mrr * 100) if beginning_mrr > 0 else 0
        new_item = next(item for item in self.waterfall_data if item['label'] == '新购增加')
        self.assertAlmostEqual(
            new_item['percentage'],
            expected_new_pct,
            places=2,
            msg=f"新购占比计算错误"
        )
        
        expected_churn_pct = (-self.metrics['churn'] / beginning_mrr * 100) if beginning_mrr > 0 else 0
        churn_item = next(item for item in self.waterfall_data if item['label'] == '流失减少')
        self.assertAlmostEqual(
            churn_item['percentage'],
            expected_churn_pct,
            places=2,
            msg=f"流失占比计算错误"
        )
        
        logger.info("✓ 贡献占比计算验证通过")
    
    # ========== 变动类型分类测试 ==========
    
    def test_change_type_classification(self):
        """测试变动类型分类逻辑"""
        stats = self.calculator.get_change_type_stats()
        
        for sub in self.original_data:
            ct = sub['change_type']
            self.assertIn(ct, stats, f"变动类型 {ct} 未在统计中")
        
        # 验证各类型数量（根据写死的数据）
        expected_counts = {
            '新购': 15,
            '续费': 50,
            '流失': 10,
            '升级': 7,
            '降级': 7
        }
        
        for ct, expected_count in expected_counts.items():
            self.assertEqual(
                stats[ct]['count'],
                expected_count,
                f"{ct} 客户数量错误: 预期 {expected_count}, 实际 {stats[ct]['count']}"
            )
        
        logger.info("✓ 变动类型分类逻辑验证通过")
    
    # ========== 瀑布图创建测试 ==========
    
    def test_waterfall_chart_creation(self):
        """测试瀑布图创建功能"""
        import matplotlib
        matplotlib.use('Agg')
        
        test_save_path = os.path.join(self.TEST_DATA_DIR, 'test_waterfall_chart.png')
        
        # 确保文件不存在
        if os.path.exists(test_save_path):
            os.remove(test_save_path)
        
        # 调用瀑布图创建函数，不显示图表
        saved_path = create_waterfall_chart(
            self.calculator, 
            save_path=test_save_path,
            show_plot=False  # 明确不显示，测试环境不显示
        )
        
        # 验证文件已创建
        self.assertIsNotNone(saved_path, "瀑布图创建失败，返回None")
        self.assertTrue(os.path.exists(saved_path), "瀑布图文件未创建")
        
        # 验证文件大小合理
        file_size = os.path.getsize(saved_path)
        self.assertGreater(file_size, 0, "瀑布图文件为空")
        self.assertGreater(file_size, 1000, "瀑布图文件过小")
        
        logger.info(f"✓ 瀑布图创建功能验证通过 (文件大小: {file_size:,} bytes)")
        
        # 清理测试文件
        if os.path.exists(saved_path):
            os.remove(saved_path)
    
    # ========== 错误处理测试 ==========
    
    def test_file_not_found_error(self):
        """测试文件不存在错误处理"""
        non_existent_file = os.path.join(self.TEST_DATA_DIR, 'non_existent_file.csv')
        
        with self.assertRaises(FileOperationError) as context:
            MRRCalculator(non_existent_file)
        
        self.assertIn("不存在", str(context.exception))
        logger.info("✓ 文件不存在错误处理验证通过")
    
    def test_missing_columns_error(self):
        """测试缺少必需列错误处理"""
        # 创建缺少列的测试文件
        invalid_file = os.path.join(self.TEST_DATA_DIR, 'invalid_missing_columns.csv')
        
        with open(invalid_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['customer_id', 'last_month_amount'])  # 缺少 current_month_amount 和 change_type
            writer.writerow(['C0001', '100'])
        
        with self.assertRaises(DataValidationError) as context:
            MRRCalculator(invalid_file)
        
        self.assertIn("缺少必需的列", str(context.exception))
        logger.info("✓ 缺少必需列错误处理验证通过")
    
    def test_invalid_change_type_error(self):
        """测试无效变动类型错误处理"""
        invalid_file = os.path.join(self.TEST_DATA_DIR, 'invalid_change_type.csv')
        
        with open(invalid_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'customer_id', 'last_month_amount', 'current_month_amount', 'change_type'
            ])
            writer.writeheader()
            writer.writerow({
                'customer_id': 'C0001',
                'last_month_amount': '100',
                'current_month_amount': '100',
                'change_type': '无效类型'  # 无效的变动类型
            })
        
        with self.assertRaises(DataValidationError) as context:
            MRRCalculator(invalid_file)
        
        self.assertIn("变动类型无效", str(context.exception))
        logger.info("✓ 无效变动类型错误处理验证通过")
    
    def test_invalid_amount_logic_error(self):
        """测试金额逻辑错误处理"""
        # 测试新购客户上月金额不为0的情况
        invalid_file = os.path.join(self.TEST_DATA_DIR, 'invalid_amount_logic.csv')
        
        with open(invalid_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'customer_id', 'last_month_amount', 'current_month_amount', 'change_type'
            ])
            writer.writeheader()
            writer.writerow({
                'customer_id': 'C0001',
                'last_month_amount': '100',  # 新购客户上月金额不应为0以外的值
                'current_month_amount': '200',
                'change_type': '新购'
            })
        
        with self.assertRaises(DataValidationError) as context:
            MRRCalculator(invalid_file)
        
        self.assertIn("新购客户", str(context.exception))
        logger.info("✓ 金额逻辑错误处理验证通过")
    
    def test_negative_amount_error(self):
        """测试负数金额错误处理"""
        invalid_file = os.path.join(self.TEST_DATA_DIR, 'invalid_negative_amount.csv')
        
        with open(invalid_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'customer_id', 'last_month_amount', 'current_month_amount', 'change_type'
            ])
            writer.writeheader()
            writer.writerow({
                'customer_id': 'C0001',
                'last_month_amount': '-100',  # 负数金额
                'current_month_amount': '100',
                'change_type': '续费'
            })
        
        with self.assertRaises(DataValidationError) as context:
            MRRCalculator(invalid_file)
        
        self.assertIn("不能为负数", str(context.exception))
        logger.info("✓ 负数金额错误处理验证通过")
    
    def test_empty_data_error(self):
        """测试空数据错误处理"""
        invalid_file = os.path.join(self.TEST_DATA_DIR, 'empty_data.csv')
        
        with open(invalid_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'customer_id', 'last_month_amount', 'current_month_amount', 'change_type'
            ])
            writer.writeheader()
            # 不写任何数据行
        
        with self.assertRaises(DataValidationError) as context:
            MRRCalculator(invalid_file)
        
        self.assertIn("没有有效的订阅数据", str(context.exception))
        logger.info("✓ 空数据错误处理验证通过")


def run_detailed_report(data_file: str = 'subscription_monthly_changes.csv'):
    """运行详细的验证报告"""
    logger.info("="*70)
    logger.info("                    SaaS订阅MRR计算详细验证报告")
    logger.info("="*70)
    
    try:
        # 配置中文字体
        logger.info("配置中文字体...")
        font_configured = configure_matplotlib_fonts()
        if font_configured:
            logger.info("中文字体配置成功")
        else:
            logger.warning("中文字体配置失败，中文可能显示为方块")
        
        # 加载数据
        calculator = MRRCalculator(data_file)
        metrics = calculator.metrics
        waterfall_data = calculator.get_waterfall_data()
        change_stats = calculator.get_change_type_stats()
        
        logger.info(f"数据文件: {data_file}")
        
        logger.info("\n【1. 基础数据统计】")
        logger.info("-"*70)
        total_customers = sum(stat['count'] for stat in change_stats.values())
        logger.info(f"  总客户数: {total_customers}")
        logger.info(f"  各类变动类型分布:")
        for ct in ['新购', '续费', '流失', '升级', '降级']:
            if ct in change_stats:
                stat = change_stats[ct]
                logger.info(f"    {ct}: {stat['count']} 位客户 "
                      f"(上月: ${stat['last_month_total']:,.0f}, "
                      f"本月: ${stat['current_month_total']:,.0f}, "
                      f"净变动: ${stat['net_change']:,.0f})")
        
        logger.info("\n【2. MRR计算验证】")
        logger.info("-"*70)
        
        # 手动重新计算所有指标进行验证
        with open(data_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            original_data = []
            for row in reader:
                original_data.append({
                    'customer_id': row['customer_id'],
                    'last_month_amount': float(row['last_month_amount']),
                    'current_month_amount': float(row['current_month_amount']),
                    'change_type': row['change_type']
                })
        
        # 手动计算
        manual_beginning = sum(s['last_month_amount'] for s in original_data)
        manual_ending = sum(s['current_month_amount'] for s in original_data)
        manual_new = sum(s['current_month_amount'] for s in original_data if s['change_type'] == '新购')
        manual_churn = sum(s['last_month_amount'] for s in original_data if s['change_type'] == '流失')
        manual_expansion = sum(s['current_month_amount'] - s['last_month_amount'] for s in original_data if s['change_type'] == '升级')
        manual_contraction = sum(s['current_month_amount'] - s['last_month_amount'] for s in original_data if s['change_type'] == '降级')
        
        all_passed = True
        
        for name, manual, system in [
            ('月初MRR', manual_beginning, metrics['beginning_mrr']),
            ('月末MRR', manual_ending, metrics['ending_mrr']),
            ('新购收入', manual_new, metrics['new_business']),
            ('流失收入', manual_churn, metrics['churn']),
            ('升级收入', manual_expansion, metrics['expansion']),
            ('降级收入', manual_contraction, metrics['contraction']),
        ]:
            passed = manual == system
            all_passed = all_passed and passed
            status = '✓ 一致' if passed else '✗ 不一致'
            logger.info(f"  {name}:")
            logger.info(f"    手动计算: ${manual:,.2f}")
            logger.info(f"    系统计算: ${system:,.2f}")
            logger.info(f"    验证结果: {status}")
        
        logger.info("\n【3. 瀑布图数据验证】")
        logger.info("-"*70)
        logger.info(f"  瀑布图各环节数据:")
        for item in waterfall_data:
            if item['change'] != 0:
                sign = '+' if item['change'] > 0 else ''
                logger.info(f"    {item['label']}: {sign}${item['change']:,.0f} ({item['percentage']:,.1f}%) -> 累计: ${item['cumulative']:,.0f}")
            else:
                logger.info(f"    {item['label']}: ${item['value']:,.0f}")
        
        logger.info("\n【4. 数学一致性验证】")
        logger.info("-"*70)
        
        formula_result = (
            metrics['beginning_mrr'] + 
            metrics['new_business'] - 
            metrics['churn'] + 
            metrics['expansion'] + 
            metrics['contraction']
        )
        
        formula_passed = abs(formula_result - metrics['ending_mrr']) < 0.001
        all_passed = all_passed and formula_passed
        
        logger.info(f"  公式验证: 月初MRR + 新购 - 流失 + 升级 + 降级 = 月末MRR")
        logger.info(f"    ${metrics['beginning_mrr']:,.0f} + ${metrics['new_business']:,.0f} - ${metrics['churn']:,.0f} + ${metrics['expansion']:,.0f} + ${metrics['contraction']:,.0f}")
        logger.info(f"    = ${formula_result:,.0f}")
        logger.info(f"    月末MRR: ${metrics['ending_mrr']:,.0f}")
        logger.info(f"    验证结果: {'✓ 一致' if formula_passed else '✗ 不一致'}")
        
        net_change = metrics['ending_mrr'] - metrics['beginning_mrr']
        logger.info(f"\n  净MRR变动: 月末MRR - 月初MRR = ${metrics['ending_mrr']:,.0f} - ${metrics['beginning_mrr']:,.0f} = ${net_change:,.0f}")
        logger.info(f"    增长率: {net_change/metrics['beginning_mrr']*100:,.2f}%")
        
        logger.info("\n【5. 贡献度分析】")
        logger.info("-"*70)
        beginning_mrr = metrics['beginning_mrr']
        
        logger.info(f"  各变动类型对MRR的贡献:")
        contributions = [
            ('新购', metrics['new_business'], metrics['new_business']/beginning_mrr*100),
            ('流失', -metrics['churn'], -metrics['churn']/beginning_mrr*100),
            ('升级', metrics['expansion'], metrics['expansion']/beginning_mrr*100),
            ('降级', metrics['contraction'], metrics['contraction']/beginning_mrr*100),
        ]
        
        contributions.sort(key=lambda x: abs(x[1]), reverse=True)
        
        for name, amount, pct in contributions:
            sign = '+' if amount > 0 else ''
            logger.info(f"    {name}: {sign}${amount:,.0f} ({pct:,.2f}%)")
        
        logger.info("\n" + "="*70)
        if all_passed:
            logger.info("                          所有验证通过 ✓")
        else:
            logger.info("                          部分验证失败 ✗")
        logger.info("="*70)
        
        return 0 if all_passed else 1
        
    except MRRCalculationError as e:
        logger.error(f"MRR计算错误: {e}")
        return 1
    except Exception as e:
        logger.error(f"发生未知错误: {e}", exc_info=True)
        return 2


def main():
    """主函数，支持命令行参数"""
    parser = argparse.ArgumentParser(
        description='测试SaaS订阅MRR计算',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python3 test_mrr_calculation.py -f subscription_monthly_changes.csv
  python3 test_mrr_calculation.py --file /path/to/data.csv --report
  python3 test_mrr_calculation.py --file data.csv --tests  # 只运行单元测试
        """
    )
    
    parser.add_argument('-f', '--file', 
                        type=str, 
                        default='subscription_monthly_changes.csv',
                        help='订阅数据文件路径 (默认: subscription_monthly_changes.csv)')
    
    parser.add_argument('--report', 
                        action='store_true',
                        help='只运行详细报告，不运行单元测试')
    
    parser.add_argument('--tests', 
                        action='store_true',
                        help='只运行单元测试，不运行详细报告')
    
    parser.add_argument('--debug', 
                        action='store_true',
                        help='启用调试日志')
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 设置测试类的数据文件
    TestMRRCalculation.DATA_FILE = args.file
    
    exit_code = 0
    
    # 运行详细报告
    if not args.tests:
        logger.info("运行详细验证报告...")
        report_code = run_detailed_report(args.file)
        exit_code = max(exit_code, report_code)
    
    # 运行单元测试
    if not args.report:
        logger.info("\n" + "#"*70)
        logger.info("#                    运行单元测试")
        logger.info("#"*70)
        
        # 创建测试套件
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(TestMRRCalculation)
        
        # 运行测试
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        if not result.wasSuccessful():
            exit_code = max(exit_code, 1)
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
