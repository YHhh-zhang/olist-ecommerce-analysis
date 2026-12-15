import pandas as pd
import matplotlib
import matplotlib.pyplot as plt

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei']
matplotlib.rcParams['axes.unicode_minus'] = False

路径 = r'D:\电商运营分析项目\data\raw\olist'
订单 = pd.read_csv(路径 + r'\olist_orders_dataset.csv')
订单明细 = pd.read_csv(路径 + r'\olist_order_items_dataset.csv')
商品 = pd.read_csv(路径 + r'\olist_products_dataset.csv')
翻译 = pd.read_csv(路径 + r'\product_category_name_translation.csv')

print(订单明细.columns.tolist())

# ===== 第 2 步：圈出干净区间 =====
订单['下单时间'] = pd.to_datetime(订单['order_purchase_timestamp'])

干净 = 订单[(订单['下单时间'] >= '2017-01-01') & (订单['下单时间'] < '2018-08-01')]

print('干净区间订单：', len(干净))
print('占全量：', round(len(干净) / len(订单) * 100, 2), '%')

# ===== 第 3 步：挑出已送达的订单号 =====
已送达号 = 干净[干净['order_status'] == 'delivered']['order_id']

print('已送达订单：', len(已送达号))
print('类型：', type(已送达号))

# ===== 第 4 步：用订单号筛订单明细 =====
订单明细_区间 = 订单明细[订单明细['order_id'].isin(已送达号)]

print('订单明细全量：', len(订单明细))
print('区间内订单明细：', len(订单明细_区间))
print('保留比例：', round(len(订单明细_区间) / len(订单明细) * 100, 2), '%')
print('覆盖订单数：', 订单明细_区间['order_id'].nunique())

# ===== 第 5 步：按 product_id 去商品表查品类 =====
明细 = 订单明细_区间.merge(商品[['product_id', 'product_category_name']],
                          on='product_id', how='left')

print('挂品类前：', len(订单明细_区间), '行')
print('挂品类后：', len(明细), '行')
print('列数：', len(明细.columns))
print('品类为空：', 明细['product_category_name'].isna().sum())

# ===== 第 6 步：把葡语品类换成英文 =====
明细_完整 = 明细.merge(翻译, on='product_category_name', how='left')

print('行数：', len(明细_完整))
print('英文名为空：', 明细_完整['product_category_name_english'].isna().sum())
空的行 = 明细_完整[明细_完整['product_category_name_english'].isna()]
print(空的行['product_category_name'].value_counts(dropna=False))

空的行 = 明细_完整[明细_完整['product_category_name_english'].isna()]
print(空的行['product_category_name'].value_counts(dropna=False))

# ===== 第 7 步：补齐空值，按品类汇总 =====

# 第一层：有葡语名但缺翻译的，用葡语名顶上
明细_完整['品类'] = 明细_完整['product_category_name_english'].fillna(
    明细_完整['product_category_name']
)

# 第二层：源头就没品类的，单独归为 unknown
明细_完整['品类'] = 明细_完整['品类'].fillna('unknown')

品类GMV = 明细_完整.groupby('品类')['price'].sum().sort_values(ascending=False)

print('品类数：', len(品类GMV))
print('GMV 合计：', round(品类GMV.sum(), 2))
print()
print(品类GMV.head(18))

# ===== 第 8 步：集中度 =====
总 = 品类GMV.sum()

print('Top5 占比：', round(品类GMV.head(5).sum() / 总 * 100, 2), '%')
print('Top10 占比：', round(品类GMV.head(10).sum() / 总 * 100, 2), '%')

累计 = (品类GMV.cumsum() / 总 * 100).round(2)
print()
print(累计.head(20))

不到80 = 累计[累计 < 80]
print('累计还没到 80% 的品类有：', len(不到80), '个')
print('所以第', len(不到80) + 1, '个品类跨过 80%')

#画图
前15 = 品类GMV.head(15)[::-1] / 10000     # ← 单位换成万

plt.figure(figsize=(9, 6.5))
plt.barh(前15.index, 前15.values, color='#4C78A8')

for i, v in enumerate(前15.values):
    plt.text(v, i, f'  {v:.1f}', va='center', fontsize=9)

plt.xlim(0, 前15.max() * 1.15)            # ← 给右边的数字留出空间
plt.title('Olist 各品类 GMV 前 15 名（2017-01 至 2018-07）')
plt.xlabel('GMV（万雷亚尔）')              # ← 单位写在这里
plt.tight_layout()
plt.savefig(r'D:\电商运营分析项目\reports\品类GMV_Top15.png', dpi=200)
plt.close()
print('图已保存')
#累计占比曲线
累计 = (品类GMV.cumsum() / 品类GMV.sum() * 100).values

plt.figure(figsize=(9, 4.8))
plt.plot(range(1, len(累计) + 1), 累计, color='#4C78A8', linewidth=1.8)

# 参考线：灰色虚线，低调存在
plt.axhline(80, color='#999999', linestyle='--', linewidth=1)
plt.axvline(18, color='#999999', linestyle='--', linewidth=1)

# 真实数据点：红点 + 箭头标注
plt.plot([18], [81.36], marker='o', markersize=7, color='#E45756', zorder=5)
plt.annotate('第 18 名：累计 81.4%',
             xy=(18, 81.36), xytext=(27, 66), fontsize=10, color='#E45756',
             arrowprops=dict(arrowstyle='->', color='#E45756', lw=1.2))

plt.title('品类 GMV 累计占比曲线（长尾）')
plt.xlabel('品类排名（按 GMV 从高到低）')
plt.ylabel('累计占比 %')
plt.ylim(0, 105)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(r'D:\电商运营分析项目\reports\品类累计占比.png', dpi=200)
plt.close()
print('第二张图已保存')

