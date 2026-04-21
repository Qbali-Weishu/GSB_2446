import csv
import random
from datetime import datetime, timedelta

def generate_demo_data():
    """生成包含各类变动事件的SaaS订阅月度数据"""
    customers = []
    customer_id = 1
    
    # 基础价格区间
    price_tiers = [50, 100, 150, 200, 300, 500]
    
    # 生成新购客户（上月无订阅，本月有订阅）
    for _ in range(15):
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': 0,
            'current_month_amount': random.choice(price_tiers),
            'change_type': '新购'
        })
        customer_id += 1
    
    # 生成续费客户（上月和本月订阅金额相同）
    for _ in range(50):
        price = random.choice(price_tiers)
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': price,
            'current_month_amount': price,
            'change_type': '续费'
        })
        customer_id += 1
    
    # 生成流失客户（上月有订阅，本月无订阅）
    for _ in range(10):
        customers.append({
            'customer_id': f'C{customer_id:04d}',
            'last_month_amount': random.choice(price_tiers),
            'current_month_amount': 0,
            'change_type': '流失'
        })
        customer_id += 1
    
    # 生成升级客户（本月订阅金额 > 上月订阅金额）
    for _ in range(8):
        last_price = random.choice(price_tiers)
        higher_tiers = [p for p in price_tiers if p > last_price]
        if higher_tiers:
            current_price = random.choice(higher_tiers)
            customers.append({
                'customer_id': f'C{customer_id:04d}',
                'last_month_amount': last_price,
                'current_month_amount': current_price,
                'change_type': '升级'
            })
            customer_id += 1
    
    # 生成降级客户（本月订阅金额 < 上月订阅金额，且都 > 0）
    for _ in range(7):
        last_price = random.choice(price_tiers)
        lower_tiers = [p for p in price_tiers if p < last_price and p > 0]
        if lower_tiers:
            current_price = random.choice(lower_tiers)
            customers.append({
                'customer_id': f'C{customer_id:04d}',
                'last_month_amount': last_price,
                'current_month_amount': current_price,
                'change_type': '降级'
            })
            customer_id += 1
    
    # 打乱顺序，模拟真实数据
    random.shuffle(customers)
    
    # 保存到CSV文件
    output_file = 'subscription_monthly_changes.csv'
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'customer_id', 'last_month_amount', 'current_month_amount', 'change_type'
        ])
        writer.writeheader()
        for customer in customers:
            writer.writerow(customer)
    
    print(f"成功生成demo数据: {output_file}")
    print(f"总计生成 {len(customers)} 条客户订阅记录")
    print("\n各类变动类型统计:")
    change_types = {}
    for customer in customers:
        ct = customer['change_type']
        change_types[ct] = change_types.get(ct, 0) + 1
    
    for ct, count in sorted(change_types.items()):
        print(f"  {ct}: {count} 条")
    
    return customers

if __name__ == "__main__":
    generate_demo_data()
