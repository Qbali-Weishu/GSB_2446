import csv
import argparse
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def generate_demo_data(output_file: str = 'subscription_monthly_changes.csv'):
    """
    生成确定的SaaS订阅月度数据，不使用随机数
    
    参数:
        output_file: 输出文件路径
    """
    customers = []
    customer_id = 1
    
    # 定义固定的价格层级
    price_tiers = [50, 100, 150, 200, 300, 500]
    
    # ========== 新购客户: 15位 ==========
    # 新购客户特征: 上月金额=0, 本月金额>0
    new_business_data = [
        (0, 50), (0, 100), (0, 150), (0, 200), (0, 300),
        (0, 500), (0, 50), (0, 100), (0, 150), (0, 200),
        (0, 300), (0, 500), (0, 50), (0, 100), (0, 150)
    ]
    for last, current in new_business_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '新购'
        })
        customer_id += 1
    
    # ========== 续费客户: 50位 ==========
    # 续费客户特征: 上月金额=本月金额>0
    renewal_data = []
    # 每种价格生成固定数量
    price_counts = {50: 8, 100: 8, 150: 8, 200: 8, 300: 9, 500: 9}
    for price, count in price_counts.items():
        for _ in range(count):
            renewal_data.append((price, price))
    
    for last, current in renewal_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '续费'
        })
        customer_id += 1
    
    # ========== 流失客户: 10位 ==========
    # 流失客户特征: 上月金额>0, 本月金额=0
    churn_data = [
        (50, 0), (100, 0), (150, 0), (200, 0), (300, 0),
        (500, 0), (50, 0), (100, 0), (150, 0), (200, 0)
    ]
    for last, current in churn_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '流失'
        })
        customer_id += 1
    
    # ========== 升级客户: 7位 ==========
    # 升级客户特征: 本月金额>上月金额>0
    upgrade_data = [
        (50, 100), (100, 150), (150, 200), (200, 300),
        (300, 500), (50, 200), (100, 300)
    ]
    for last, current in upgrade_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '升级'
        })
        customer_id += 1
    
    # ========== 降级客户: 7位 ==========
    # 降级客户特征: 0<本月金额<上月金额
    downgrade_data = [
        (100, 50), (150, 100), (200, 150), (300, 200),
        (500, 300), (200, 100), (300, 150)
    ]  # 正好7位
    for last, current in downgrade_data:
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': last,
            'current_month_amount': current,
            'change_type': '降级'
        })
        customer_id += 1
    
    # ========== 保存到CSV文件 ==========
    try:
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'customer_id', 'last_month_amount', 'current_month_amount', 'change_type'
            ])
            writer.writeheader()
            for customer in customers:
                writer.writerow(customer)
        
        # 统计各类变动类型
        change_types = {}
        for customer in customers:
            ct = customer['change_type']
            change_types[ct] = change_types.get(ct, 0) + 1
        
        # 计算金额汇总
        amount_summary = {}
        for customer in customers:
            ct = customer['change_type']
            if ct not in amount_summary:
                amount_summary[ct] = {
                    'count': 0,
                    'last_total': 0,
                    'current_total': 0
                }
            amount_summary[ct]['count'] += 1
            amount_summary[ct]['last_total'] += customer['last_month_amount']
            amount_summary[ct]['current_total'] += customer['current_month_amount']
        
        logger.info(f"成功生成demo数据: {output_file}")
        logger.info(f"总计生成 {len(customers)} 条客户订阅记录")
        logger.info("\n各类变动类型统计:")
        for ct in ['新购', '续费', '流失', '升级', '降级']:
            if ct in amount_summary:
                s = amount_summary[ct]
                logger.info(f"  {ct}: {s['count']} 位客户")
                logger.info(f"    上月金额总计: ${s['last_total']:,.0f}, 本月金额总计: ${s['current_total']:,.0f}")
        
        # 验证总数
        logger.info("\n数据验证:")
        total_last = sum(c['last_month_amount'] for c in customers)
        total_current = sum(c['current_month_amount'] for c in customers)
        logger.info(f"  所有客户上月金额总计: ${total_last:,.0f}")
        logger.info(f"  所有客户本月金额总计: ${total_current:,.0f}")
        logger.info(f"  净变动: ${total_current - total_last:,.0f}")
        
        return customers
        
    except IOError as e:
        logger.error(f"文件写入错误: {e}")
        return None
    except Exception as e:
        logger.error(f"生成数据时发生错误: {e}", exc_info=True)
        return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='生成SaaS订阅月度数据')
    parser.add_argument('-o', '--output', type=str, default='subscription_monthly_changes.csv',
                        help='输出文件路径 (默认: subscription_monthly_changes.csv)')
    parser.add_argument('--debug', 
                        action='store_true',
                        help='启用调试日志')
    args = parser.parse_args()
    
    # 设置日志级别
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    generate_demo_data(args.output)
