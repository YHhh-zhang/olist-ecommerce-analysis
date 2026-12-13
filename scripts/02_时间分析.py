import pandas as pd

df = pd.read_csv(r'D:\电商运营分析项目\data\raw\olist\olist_orders_dataset.csv', encoding='utf-8')
print(df.shape)
print(df.columns)
print(df.head(5))
print(df[['order_status', 'order_purchase_timestamp','order_approved_at', 'order_delivered_carrier_date']].head(5))

#筛选已送达的订单有几条
delivered=df[df['order_status']=='delivered']
print(len(delivered))#已送达

进行中 = ['shipped', 'invoiced', 'processing', 'created', 'approved']
print(len(df[df['order_status'].isin(进行中)]))#进行中
失败状态 = ['canceled', 'unavailable']
print(len(df[df['order_status'].isin(失败状态)]))#失败订单

已完成 = df[~df['order_status'].isin(进行中)]
print(len(已完成))#已完成订单
print(round(len(delivered) / len(已完成) * 100, 2))#送达率

#按月份看订单量
df['下单时间'] = pd.to_datetime(df['order_purchase_timestamp'])
df['月份'] = df['下单时间'].dt.to_period('M')
print(df['月份'].value_counts().sort_index())
# ===== 限定分析区间：2017-01-01 至 2018-07-31 =====
干净 = df[(df['下单时间'] >= '2017-01-01') & (df['下单时间'] < '2018-08-01')]

print('原数据单量:', len(df))
print('干净区间单量:', len(干净))
print('保留占比:', round(len(干净) / len(df) * 100, 2), '%')

#按干净数据筛选已送达的订单有几条
delivered_new= 干净[干净['order_status'] == 'delivered']
print(len(delivered_new))#已送达

进行中= ['shipped', 'invoiced', 'processing', 'created', 'approved']
print(len(干净[干净['order_status'].isin(进行中)]))#进行中
失败状态 = ['canceled', 'unavailable']
print(len(干净[干净['order_status'].isin(失败状态)]))#失败订单

已完成 = 干净[~干净['order_status'].isin(进行中)]
print(len(已完成))#已完成订单
print(round(len(delivered_new) / len(已完成) * 100, 2))#送达率

# ===== 画月度单量图 =====
import matplotlib
import matplotlib.pyplot as plt

matplotlib.rcParams['font.sans-serif'] = ['SimHei']   # 让中文标题正常显示
matplotlib.rcParams['axes.unicode_minus'] = False     # 让负号正常显示

月份量 = df['月份'].value_counts().sort_index()
全月 = pd.period_range('2016-09', '2018-10', freq='M')  # 补齐 2016-11 这类空月
月份量 = 月份量.reindex(全月, fill_value=0)             # 补上的月份记 0 单

x = list(range(len(月份量)))

plt.figure(figsize=(12, 5))
plt.plot(x, 月份量.values, marker='o', markersize=3, linewidth=1.2, color='#4A90D9')
plt.xticks(x, [str(m) for m in 月份量.index], rotation=90, fontsize=8)
plt.axvspan(-0.5, 3.5, color='#EEEEEE', zorder=0)             # 灰底：2016 年那四个月
plt.axvspan(len(x) - 3.5, len(x) - 0.5, color='#EEEEEE', zorder=0)  # 灰底：2018-08 至 10
plt.title('Olist 月度订单量（原始数据 2016-09 至 2018-10）')
plt.xlabel('月份')
plt.ylabel('订单数')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(r'D:\电商运营分析项目\reports\月度单量_原数据.png', dpi=200)
plt.close()
print('图已保存')

# ===== 画 2018 年 8 月以后的逐日单量 =====
尾部 = df[df['下单时间'] >= '2018-08-01']
日量 = 尾部['下单时间'].dt.date.value_counts().sort_index()

plt.figure(figsize=(11, 4))
plt.bar([str(d) for d in 日量.index], 日量.values, color='#4A90D9')
plt.title('2018 年 8 月至 10 月逐日订单量')
plt.ylabel('订单数')
plt.xticks(rotation=90, fontsize=6)
plt.tight_layout()
plt.savefig(r'D:\电商运营分析项目\reports\尾部日度单量.png', dpi=200)
plt.close()
print('第二张图已保存')

#分析周末低谷，画图
天数 = 干净['下单时间'].dt.date.value_counts()
print('干净区间的天数:', len(天数))
print(天数)
日表 = pd.DataFrame({'日期': pd.to_datetime(天数.index), '单量': 天数.values})
日表['星期'] = 日表['日期'].dt.dayofweek
print(日表.head(10))
名称 = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
日均 = []
for i in range(7):
    v = 日表[日表['星期'] == i]['单量'].mean()
    日均.append(round(v, 1))   # 先把 v 四舍五入保留 1 位小数，再塞进"日均"列表的末尾
    print(名称[i], 日均[-1])    # 打印星期名，和刚塞进去的那个数，中间自动空一格
    #方括号里写负数，表示从后往前数：日均[0]：第一个   日均[1]：第二个   日均[-1]：最后一个   日均[-2]：倒数第二个
plt.figure(figsize=(8, 4))
plt.bar(名称, 日均, color='#4A90D9')
plt.title('Olist 各星期日均订单量（干净区间）')
plt.ylabel('日均订单数')
plt.tight_layout()
plt.savefig(r'D:\电商运营分析项目\reports\星期日均单量.png', dpi=200)
plt.close()
print('第三张图已保存')




