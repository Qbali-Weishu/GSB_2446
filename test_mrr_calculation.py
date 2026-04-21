import unittest
import csv
import os
from mrr_calculator import MRRCalculator
from waterfall_chart import create_waterfall_chart

class TestMRRCalculation(unittest.TestCase):
    """测试MRR计算和瀑布图数据一致性"""
    
    @classmethod
    def setUpClass(cls):
        """设置测试环境"""
        # 检查数据文件是否存在
        cls.data_file = 'subscription_monthly_changes.csv'
        cls.assertTrue(os.path.exists(cls.data_file), "数据文件不存在")
        
        # 加载原始数据用于验证
        cls.original_data = []
        with open(cls.data_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                cls.original_data.append({
                    'customer_id': row['customer_id'],
                    'last_month_amount': float(row['last_month_amount']),
                    'current_month_amount': float(row['current_month_amount']),
                    'change_type': row['change_type']
                })
        
        # 创建计算器实例
        cls.calculator = MRRCalculator(cls.data_file)
        cls.metrics = cls.calculator.metrics
        cls.waterfall_data = cls.calculator.get_waterfall_data()
    
    def test_beginning_mrr_calculation(self):
        """测试月初MRR计算"""
        # 手动计算月初MRR
        expected_beginning = sum(
            sub['last_month_amount'] for sub in self.original_data
        )
        
        self.assertEqual(
            self.metrics['beginning_mrr'],
            expected_beginning,
            f"月初MRR计算错误: 预期 {expected_beginning}, 实际 {self.metrics['beginning_mrr']}"
        )
        print(f"✓ 月初MRR计算正确: ${expected_beginning:,.2f}")
    
    def test_ending_mrr_calculation(self):
        """测试月末MRR计算"""
        # 手动计算月末MRR
        expected_ending = sum(
            sub['current_month_amount'] for sub in self.original_data
        )
        
        self.assertEqual(
            self.metrics['ending_mrr'],
            expected_ending,
            f"月末MRR计算错误: 预期 {expected_ending}, 实际 {self.metrics['ending_mrr']}"
        )
        print(f"✓ 月末MRR计算正确: ${expected_ending:,.2f}")
    
    def test_new_business_calculation(self):
        """测试新购收入计算"""
        # 手动计算新购收入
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
        print(f"✓ 新购收入计算正确: +${expected_new:,.2f}")
    
    def test_churn_calculation(self):
        """测试流失收入计算"""
        # 手动计算流失收入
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
        print(f"✓ 流失收入计算正确: -${expected_churn:,.2f}")
    
    def test_expansion_calculation(self):
        """测试升级收入计算"""
        # 手动计算升级收入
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
        print(f"✓ 升级收入计算正确: +${expected_expansion:,.2f}")
    
    def test_contraction_calculation(self):
        """测试降级收入计算"""
        # 手动计算降级收入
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
        print(f"✓ 降级收入计算正确: ${expected_contraction:,.2f}")
    
    def test_net_mrr_change_consistency(self):
        """测试净MRR变动一致性"""
        # 计算方式1: 月末MRR - 月初MRR
        net_change_1 = self.metrics['ending_mrr'] - self.metrics['beginning_mrr']
        
        # 计算方式2: 新购 - 流失 + 升级 + 降级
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
        print(f"✓ 净MRR变动一致性验证通过: ${net_change_1:,.2f}")
    
    def test_waterfall_data_consistency(self):
        """测试瀑布图数据与明细一致性"""
        # 验证瀑布图数据与metrics一致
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
                    # 基准值直接比较
                    self.assertEqual(
                        item['value'],
                        self.metrics[metric_key],
                        f"瀑布图 {label} 数据不一致"
                    )
                elif label == '流失减少':
                    # 流失是减少，瀑布图显示绝对值
                    self.assertEqual(
                        item['value'],
                        self.metrics[metric_key],
                        f"瀑布图 {label} 数据不一致"
                    )
                elif label == '降级减少':
                    # 降级是负数，瀑布图显示绝对值
                    self.assertEqual(
                        item['value'],
                        abs(self.metrics[metric_key]),
                        f"瀑布图 {label} 数据不一致"
                    )
        
        print("✓ 瀑布图数据与明细一致性验证通过")
    
    def test_waterfall_cumulative_consistency(self):
        """测试瀑布图累计值一致性"""
        cumulative = [item['cumulative'] for item in self.waterfall_data]
        
        # 验证第一个累计值等于月初MRR
        self.assertEqual(
            cumulative[0],
            self.metrics['beginning_mrr'],
            "瀑布图初始累计值错误"
        )
        
        # 验证最后一个累计值等于月末MRR
        self.assertEqual(
            cumulative[-1],
            self.metrics['ending_mrr'],
            "瀑布图最终累计值错误"
        )
        
        # 验证中间累计值的计算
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
        
        print("✓ 瀑布图累计值一致性验证通过")
    
    def test_percentage_calculation(self):
        """测试贡献占比计算"""
        beginning_mrr = self.metrics['beginning_mrr']
        
        # 验证新购占比
        expected_new_pct = (self.metrics['new_business'] / beginning_mrr * 100) if beginning_mrr > 0 else 0
        new_item = next(item for item in self.waterfall_data if item['label'] == '新购增加')
        self.assertAlmostEqual(
            new_item['percentage'],
            expected_new_pct,
            places=2,
            msg=f"新购占比计算错误"
        )
        
        # 验证流失占比
        expected_churn_pct = (-self.metrics['churn'] / beginning_mrr * 100) if beginning_mrr > 0 else 0
        churn_item = next(item for item in self.waterfall_data if item['label'] == '流失减少')
        self.assertAlmostEqual(
            churn_item['percentage'],
            expected_churn_pct,
            places=2,
            msg=f"流失占比计算错误"
        )
        
        print("✓ 贡献占比计算验证通过")
    
    def test_change_type_classification(self):
        """测试变动类型分类逻辑"""
        stats = self.calculator.get_change_type_stats()
        
        # 验证各类变动类型的统计
        for sub in self.original_data:
            ct = sub['change_type']
            self.assertIn(ct, stats, f"变动类型 {ct} 未在统计中")
        
        # 验证新购客户的特征
        new_customers = [s for s in self.original_data if s['change_type'] == '新购']
        for cust in new_customers:
            self.assertEqual(
                cust['last_month_amount'],
                0,
                f"新购客户 {cust['customer_id']} 上月金额不为0"
            )
            self.assertGreater(
                cust['current_month_amount'],
                0,
                f"新购客户 {cust['customer_id']} 本月金额为0"
            )
        
        # 验证流失客户的特征
        churn_customers = [s for s in self.original_data if s['change_type'] == '流失']
        for cust in churn_customers:
            self.assertGreater(
                cust['last_month_amount'],
                0,
                f"流失客户 {cust['customer_id']} 上月金额为0"
            )
            self.assertEqual(
                cust['current_month_amount'],
                0,
                f"流失客户 {cust['customer_id']} 本月金额不为0"
            )
        
        # 验证续费客户的特征
        renewal_customers = [s for s in self.original_data if s['change_type'] == '续费']
        for cust in renewal_customers:
            self.assertEqual(
                cust['last_month_amount'],
                cust['current_month_amount'],
                f"续费客户 {cust['customer_id']} 金额不相等"
            )
            self.assertGreater(
                cust['last_month_amount'],
                0,
                f"续费客户 {cust['customer_id']} 金额为0"
            )
        
        # 验证升级客户的特征
        upgrade_customers = [s for s in self.original_data if s['change_type'] == '升级']
        for cust in upgrade_customers:
            self.assertGreater(
                cust['current_month_amount'],
                cust['last_month_amount'],
                f"升级客户 {cust['customer_id']} 本月金额不大于上月"
            )
        
        # 验证降级客户的特征
        downgrade_customers = [s for s in self.original_data if s['change_type'] == '降级']
        for cust in downgrade_customers:
            self.assertLess(
                cust['current_month_amount'],
                cust['last_month_amount'],
                f"降级客户 {cust['customer_id']} 本月金额不小于上月"
            )
            self.assertGreater(
                cust['current_month_amount'],
                0,
                f"降级客户 {cust['customer_id']} 本月金额为0（应为流失）"
            )
        
        print("✓ 变动类型分类逻辑验证通过")
    
    def test_waterfall_chart_creation(self):
        """测试瀑布图创建功能"""
        # 不显示图表，只测试保存功能
        test_save_path = 'test_waterfall_chart.png'
        
        # 如果测试文件已存在，先删除
        if os.path.exists(test_save_path):
            os.remove(test_save_path)
        
        # 调用瀑布图创建函数，设置不显示
        import matplotlib
        matplotlib.use('Agg')  # 使用非交互式后端
        
        saved_path = create_waterfall_chart(self.calculator, test_save_path)
        
        # 验证文件已创建
        self.assertTrue(os.path.exists(saved_path), "瀑布图文件未创建")
        
        # 验证文件大小合理
        file_size = os.path.getsize(saved_path)
        self.assertGreater(file_size, 0, "瀑布图文件为空")
        self.assertGreater(file_size, 1000, "瀑布图文件过小")
        
        print(f"✓ 瀑布图创建功能验证通过 (文件大小: {file_size:,} bytes)")
        
        # 清理测试文件
        if os.path.exists(saved_path):
            os.remove(saved_path)


def run_detailed_report():
    """运行详细的验证报告"""
    print("\n" + "="*70)
    print("                    SaaS订阅MRR计算详细验证报告")
    print("="*70)
    
    # 加载数据
    calculator = MRRCalculator('subscription_monthly_changes.csv')
    metrics = calculator.metrics
    waterfall_data = calculator.get_waterfall_data()
    change_stats = calculator.get_change_type_stats()
    
    print("\n【1. 基础数据统计】")
    print("-"*70)
    total_customers = sum(stat['count'] for stat in change_stats.values())
    print(f"  总客户数: {total_customers}")
    print(f"  各类变动类型分布:")
    for ct, stat in sorted(change_stats.items()):
        print(f"    {ct}: {stat['count']} 位客户 "
              f"(上月: ${stat['last_month_total']:,.0f}, "
              f"本月: ${stat['current_month_total']:,.0f}, "
              f"净变动: ${stat['net_change']:,.0f})")
    
    print("\n【2. MRR计算验证】")
    print("-"*70)
    
    # 手动重新计算所有指标进行验证
    with open('subscription_monthly_changes.csv', 'r', encoding='utf-8') as f:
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
    
    print(f"  月初MRR:")
    print(f"    手动计算: ${manual_beginning:,.2f}")
    print(f"    系统计算: ${metrics['beginning_mrr']:,.2f}")
    print(f"    验证结果: {'✓ 一致' if manual_beginning == metrics['beginning_mrr'] else '✗ 不一致'}")
    
    print(f"\n  月末MRR:")
    print(f"    手动计算: ${manual_ending:,.2f}")
    print(f"    系统计算: ${metrics['ending_mrr']:,.2f}")
    print(f"    验证结果: {'✓ 一致' if manual_ending == metrics['ending_mrr'] else '✗ 不一致'}")
    
    print(f"\n  新购收入:")
    print(f"    手动计算: ${manual_new:,.2f}")
    print(f"    系统计算: ${metrics['new_business']:,.2f}")
    print(f"    验证结果: {'✓ 一致' if manual_new == metrics['new_business'] else '✗ 不一致'}")
    
    print(f"\n  流失收入:")
    print(f"    手动计算: ${manual_churn:,.2f}")
    print(f"    系统计算: ${metrics['churn']:,.2f}")
    print(f"    验证结果: {'✓ 一致' if manual_churn == metrics['churn'] else '✗ 不一致'}")
    
    print(f"\n  升级收入:")
    print(f"    手动计算: ${manual_expansion:,.2f}")
    print(f"    系统计算: ${metrics['expansion']:,.2f}")
    print(f"    验证结果: {'✓ 一致' if manual_expansion == metrics['expansion'] else '✗ 不一致'}")
    
    print(f"\n  降级收入:")
    print(f"    手动计算: ${manual_contraction:,.2f}")
    print(f"    系统计算: ${metrics['contraction']:,.2f}")
    print(f"    验证结果: {'✓ 一致' if manual_contraction == metrics['contraction'] else '✗ 不一致'}")
    
    print("\n【3. 瀑布图数据验证】")
    print("-"*70)
    print(f"  瀑布图各环节数据:")
    for item in waterfall_data:
        if item['change'] != 0:
            sign = '+' if item['change'] > 0 else ''
            print(f"    {item['label']}: {sign}${item['change']:,.0f} ({item['percentage']:,.1f}%) -> 累计: ${item['cumulative']:,.0f}")
        else:
            print(f"    {item['label']}: ${item['value']:,.0f}")
    
    print("\n【4. 数学一致性验证】")
    print("-"*70)
    
    # 验证公式: 月初MRR + 新购 - 流失 + 升级 + 降级 = 月末MRR
    formula_result = (
        metrics['beginning_mrr'] + 
        metrics['new_business'] - 
        metrics['churn'] + 
        metrics['expansion'] + 
        metrics['contraction']
    )
    
    print(f"  公式验证: 月初MRR + 新购 - 流失 + 升级 + 降级 = 月末MRR")
    print(f"    ${metrics['beginning_mrr']:,.0f} + ${metrics['new_business']:,.0f} - ${metrics['churn']:,.0f} + ${metrics['expansion']:,.0f} + ${metrics['contraction']:,.0f}")
    print(f"    = ${formula_result:,.0f}")
    print(f"    月末MRR: ${metrics['ending_mrr']:,.0f}")
    print(f"    验证结果: {'✓ 一致' if abs(formula_result - metrics['ending_mrr']) < 0.001 else '✗ 不一致'}")
    
    # 验证净变动
    net_change = metrics['ending_mrr'] - metrics['beginning_mrr']
    print(f"\n  净MRR变动: 月末MRR - 月初MRR = ${metrics['ending_mrr']:,.0f} - ${metrics['beginning_mrr']:,.0f} = ${net_change:,.0f}")
    print(f"    增长率: {net_change/metrics['beginning_mrr']*100:,.2f}%")
    
    print("\n【5. 贡献度分析】")
    print("-"*70)
    beginning_mrr = metrics['beginning_mrr']
    
    print(f"  各变动类型对MRR的贡献:")
    contributions = [
        ('新购', metrics['new_business'], metrics['new_business']/beginning_mrr*100),
        ('流失', -metrics['churn'], -metrics['churn']/beginning_mrr*100),
        ('升级', metrics['expansion'], metrics['expansion']/beginning_mrr*100),
        ('降级', metrics['contraction'], metrics['contraction']/beginning_mrr*100),
    ]
    
    # 按贡献绝对值排序
    contributions.sort(key=lambda x: abs(x[1]), reverse=True)
    
    for name, amount, pct in contributions:
        sign = '+' if amount > 0 else ''
        print(f"    {name}: {sign}${amount:,.0f} ({pct:,.2f}%)")
    
    print("\n" + "="*70)
    print("                          验证完成")
    print("="*70)


if __name__ == "__main__":
    # 运行详细报告
    run_detailed_report()
    
    print("\n" + "#"*70)
    print("#                    运行单元测试")
    print("#"*70)
    
    # 运行单元测试
    unittest.main(verbosity=2, exit=False)
