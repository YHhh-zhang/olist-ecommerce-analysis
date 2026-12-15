import pandas as pd
import matplotlib
import matplotlib.pyplot as plt

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei']
matplotlib.rcParams['axes.unicode_minus'] = False

路径 = r'D:\电商运营分析项目\data\raw\olist'
订单 = pd.read_csv(路径 + r'\olist_orders_dataset.csv')
订单['下单时间'] = pd.to_datetime(订单['order_purchase_timestamp'])
干净 = 订单[(订单['下单时间'] >= '2017-01-01') & (订单['下单时间'] < '2018-08-01')]
明细 = pd.read_csv(路径 + r'\olist_order_items_dataset.csv')

# 第 1 步：把"人"的编号挂到已送达订单上
客户表 = pd.read_csv(路径 + r'\olist_customers_dataset.csv')

已送达 = 干净[干净['order_status'] == 'delivered'][['order_id', 'customer_id', '下单时间']].copy()
已送达 = 已送达.merge(客户表[['customer_id', 'customer_unique_id']], on='customer_id', how='left')

print('已送达订单:', len(已送达))
print('不同 customer_id:', 已送达['customer_id'].nunique())
print('不同 customer_unique_id:', 已送达['customer_unique_id'].nunique())

# 统一口径：把下单时间归零到"天"，后续所有"买了几次"都按购买日算
已送达['购买日期'] = 已送达['下单时间'].dt.normalize()

# 第 2 步：按人算买了几次（订单口径，仅用于对照，为什么要修正见第 10、11 步）
次数 = 已送达.groupby('customer_unique_id')['order_id'].nunique()

print(次数.head(10))
print('客户数:', len(次数))
print()
print('购买次数分布:')
print(次数.value_counts().sort_index())
print()
print('买 1 次:', (次数 == 1).sum(), '占 %.2f%%' % ((次数 == 1).sum() / len(次数) * 100))
print('买 2 次及以上:', (次数 >= 2).sum(), '占 %.2f%%' % ((次数 >= 2).sum() / len(次数) * 100))

# 第 3 步：复购客户贡献了多少 GMV
单金额 = 明细.groupby('order_id')['price'].sum()
已送达['单金额'] = 已送达['order_id'].map(单金额)

客户 = 已送达.groupby('customer_unique_id').agg(
    购买次数=('购买日期', 'nunique'),   # 购物日口径：同一天多单算 1 次
    总金额=('单金额', 'sum'),
)

复购 = 客户[客户['购买次数'] >= 2]
一次 = 客户[客户['购买次数'] == 1]
总 = 客户['总金额'].sum()

print('复购客户 %d 人 (%.2f%%)，GMV %.2f (%.2f%%)' % (
    len(复购), len(复购)/len(客户)*100,
    复购['总金额'].sum(), 复购['总金额'].sum()/总*100))
print('一次客户 人均 GMV %.2f' % 一次['总金额'].mean())
print('复购客户 人均 GMV %.2f' % 复购['总金额'].mean())
print('倍数 %.2f' % (复购['总金额'].mean()/一次['总金额'].mean()))

# 第 4 步：补上 R —— 最近一次购买距快照日多少天
快照日 = pd.Timestamp('2018-08-01')

客户 = 已送达.groupby('customer_unique_id').agg(
    最近购买=('下单时间', 'max'),
    购买次数=('购买日期', 'nunique'),   # 购物日口径，与第 3 步一致
    总金额=('单金额', 'sum'),
)
客户['R天数'] = (快照日 - 客户['最近购买']).dt.days

print(客户.head())
print()
print('R 天数  最小 %d  中位 %d  均值 %.1f  最大 %d' % (
    客户['R天数'].min(), 客户['R天数'].median(),
    客户['R天数'].mean(), 客户['R天数'].max()))

# 第 5 步：给三个指标打分（1～5 分）
客户['R分'] = pd.qcut(客户['R天数'], 5, labels=[5, 4, 3, 2, 1]).astype(int)

客户['F分'] = pd.cut(客户['购买次数'], bins=[0, 1, 2, 3, 4, 100],
                     labels=[1, 2, 3, 4, 5]).astype(int)

客户['M分'] = pd.qcut(客户['总金额'], 5, labels=[1, 2, 3, 4, 5]).astype(int)

print(客户[['R天数', 'R分', '购买次数', 'F分', '总金额', 'M分']].head())
print()
print('R 分分布:'); print(客户['R分'].value_counts().sort_index())
print('F 分分布:'); print(客户['F分'].value_counts().sort_index())
print('M 分分布:'); print(客户['M分'].value_counts().sort_index())

# 第 6 步：三个分数拼成一个标签
客户['RFM'] = 客户['R分'].astype(str) + 客户['F分'].astype(str) + 客户['M分'].astype(str)

print('标签种类数:', 客户['RFM'].nunique())
print()
print('出现最多的 10 种:')
print(客户['RFM'].value_counts().head(10))

# 第 7 步：先压成高/低三字母，再查表换成中文名
def 分类型(行):
    R = '高' if 行['R分'] >= 4 else '低'
    F = '高' if 行['F分'] >= 4 else '低'
    M = '高' if 行['M分'] >= 4 else '低'
    return R + F + M

客户['RFM类型'] = 客户.apply(分类型, axis=1)

对照 = {
    '高高高': '重要价值',
    '低高高': '重要保持',
    '高低高': '重要发展',
    '低低高': '重要挽留',
    '高高低': '一般价值',
    '低高低': '一般保持',
    '高低低': '一般发展',
    '低低低': '一般挽留',
}
客户['客户类型'] = 客户['RFM类型'].map(对照)

汇总 = 客户.groupby('客户类型').agg(
    人数=('总金额', 'size'),
    GMV=('总金额', 'sum'),
    人均GMV=('总金额', 'mean'),
)
汇总['人数占比%'] = 汇总['人数'] / len(客户) * 100
汇总['GMV占比%'] = 汇总['GMV'] / 客户['总金额'].sum() * 100
print(汇总.sort_values('GMV', ascending=False).round(2))

# 第 8 步：人数占比 vs GMV 占比，成对横向条形
画图 = 汇总.loc[['重要挽留', '重要发展', '一般挽留', '一般发展'],
                ['人数占比%', 'GMV占比%']]
画图.index = ['重要挽留\n（高额·已沉默）', '重要发展\n（高额·活跃）',
              '一般挽留\n（低额·已沉默）', '一般发展\n（低额·活跃）']

ax = 画图.plot(kind='barh', figsize=(9, 5), color=['#9DB4CE', '#2F5D8A'])
ax.invert_yaxis()

for 容器 in ax.containers:
    ax.bar_label(容器, fmt='%.1f%%', padding=2, fontsize=9)

ax.set_xlabel('占比 %')
ax.set_ylabel('')
ax.set_title('客户分层：人数占比 vs GMV 占比（口径：2017-01～2018-07，已送达）')
ax.set_xlim(0, 52)
ax.legend(loc='lower right')
ax.grid(axis='x', alpha=0.3)

fig = ax.figure
fig.text(0.02, 0.015,
         '注一：高价值两类（重要发展＋重要挽留）合计 39.8% 人数 → 76.1% GMV\n'
         '注二：图中仅列示 4 类主体客户，F 高的两类合计 29 人（0.03%）样本过小，未单独列示',
         fontsize=8.5, color='#5A6675', ha='left', va='bottom', linespacing=1.7)

fig.subplots_adjust(bottom=0.20)
plt.savefig(r'D:\电商运营分析项目\reports\客户分层_RFM.png', dpi=200, bbox_inches='tight')
plt.close()
print('客户分层图已保存')

# 第 9 步：集中度对照 —— 三侧用同一把尺子
# 9.1 卖家侧：先限定到"区间内、已送达"的明细

区间明细 = 明细[明细['order_id'].isin(已送达['order_id'])]

卖家金额 = 区间明细.groupby('seller_id')['price'].sum()
卖家金额 = 卖家金额.sort_values(ascending=False)
卖家累计 = 卖家金额.cumsum() / 卖家金额.sum() * 100

print('区间内明细行数:', len(区间明细))
print('卖家数:', len(卖家金额))
print('GMV 合计: %.2f' % 卖家金额.sum())
print()
print('前 3 名卖家累计占比:')
print(卖家累计.head(3).round(2))
print()
前20卖家 = 卖家累计.iloc[int(len(卖家金额) * 0.2) - 1]
print('前 20%% 卖家占 GMV %.2f%%' % 前20卖家)

# 9.2 客户侧：同一套写法，只换一列

客户金额 = 客户['总金额'].sort_values(ascending=False)
客户累计 = 客户金额.cumsum() / 客户金额.sum() * 100

print('客户数:', len(客户金额))
print('GMV 合计: %.2f' % 客户金额.sum())
print()
for p in [1, 5, 10, 20]:
    n = int(len(客户金额) * p / 100)
    print('前 %2d%% 客户（%6d 人）占 GMV %6.2f%%' % (p, n, 客户累计.iloc[n - 1]))

# 9.3 品类侧：还是同一套写法

商品 = pd.read_csv(路径 + r'\olist_products_dataset.csv')
翻译 = pd.read_csv(路径 + r'\product_category_name_translation.csv')

品类明细 = 区间明细.merge(商品[['product_id', 'product_category_name']],
                          on='product_id', how='left')
品类明细 = 品类明细.merge(翻译, on='product_category_name', how='left')
品类明细['品类'] = (品类明细['product_category_name_english']
                   .fillna(品类明细['product_category_name'])
                   .fillna('unknown'))

品类金额 = 品类明细.groupby('品类')['price'].sum().sort_values(ascending=False)
品类累计 = 品类金额.cumsum() / 品类金额.sum() * 100

print('品类数:', len(品类金额))
print('GMV 合计: %.2f' % 品类金额.sum())
print('前 20%% 品类（%d 个）占 GMV %.2f%%' % (
    int(len(品类金额) * 0.2), 品类累计.iloc[int(len(品类金额) * 0.2) - 1]))
print('前 18 名（24%%）占 GMV %.2f%%' % 品类累计.iloc[17])

# 9.4 头部品类是不是被少数卖家撑起来的

print('=== Top5 品类的卖家结构 ===')
for c in 品类金额.head(5).index:
    该品类 = 品类明细[品类明细['品类'] == c]
    卖家数 = 该品类['seller_id'].nunique()
    该品类卖家 = 该品类.groupby('seller_id')['price'].sum()
    最大占比 = 该品类卖家.max() / 该品类['price'].sum() * 100
    print('%-26s GMV %10.2f  卖家 %4d 个  最大卖家占 %5.1f%%' % (
        c, 品类金额[c], 卖家数, 最大占比))

# 9.5 三侧对照表

对照表 = pd.DataFrame({
    '维度': ['卖家（供给侧）', '品类（供给侧）', '客户（需求侧）'],
    '主体数': [len(卖家金额), len(品类金额), len(客户金额)],
    '前20%主体数': [int(len(卖家金额) * 0.2),
                    int(len(品类金额) * 0.2),
                    int(len(客户金额) * 0.2)],
    '前20%占GMV%': [卖家累计.iloc[int(len(卖家金额) * 0.2) - 1],
                    品类累计.iloc[int(len(品类金额) * 0.2) - 1],
                    客户累计.iloc[int(len(客户金额) * 0.2) - 1]],
})
print(对照表.round(2).to_string(index=False))


#复购间隔
# 第 10 步：复购间隔 —— 回头客隔多久回来

复购人 = 次数[次数 >= 2].index
复购单 = 已送达[已送达['customer_unique_id'].isin(复购人)][
    ['customer_unique_id', 'order_id', '下单时间']].copy()
复购单 = 复购单.sort_values(['customer_unique_id', '下单时间'])

复购单['上次下单'] = 复购单.groupby('customer_unique_id')['下单时间'].shift(1)
复购单['间隔天数'] = (复购单['下单时间'] - 复购单['上次下单']).dt.days

间隔 = 复购单['间隔天数'].dropna()

print('复购客户 %d 人，订单 %d 笔，算出间隔 %d 个' % (
    len(复购人), len(复购单), len(间隔)))
print()
print('间隔天数  最小 %.0f  25%% %.0f  中位 %.0f  75%% %.0f  最大 %.0f' % (
    间隔.min(), 间隔.quantile(0.25), 间隔.median(),
    间隔.quantile(0.75), 间隔.max()))
print()
print('间隔 0 天（同一天下两单）:', (间隔 == 0).sum())
print()
print('按区间分布:')
print(pd.cut(间隔, bins=[-1, 0, 7, 30, 60, 90, 180, 365, 10000],
             labels=['当天', '1-7天', '8-30天', '31-60天', '61-90天',
                     '91-180天', '181-365天', '1年以上']).value_counts().sort_index())

# 第 11 步：口径修正 —— 同一天多单算一次购买

购买日 = 已送达[['customer_unique_id', '下单时间']].copy()
购买日['购买日期'] = 购买日['下单时间'].dt.normalize()

购买日 = 购买日.drop_duplicates(subset=['customer_unique_id', '购买日期'])

次数2 = 购买日.groupby('customer_unique_id')['购买日期'].nunique()

print('修正后客户数:', len(次数2))
print('买 1 次:', (次数2 == 1).sum(),
      '占 %.2f%%' % ((次数2 == 1).sum() / len(次数2) * 100))
print('买 2 次及以上:', (次数2 >= 2).sum(),
      '占 %.2f%%' % ((次数2 >= 2).sum() / len(次数2) * 100))
print()
print('购买次数分布（修正后）:')
print(次数2.value_counts().sort_index())

# 第 12 步：购物日口径重算复购贡献与间隔
# （购买日期 已在第 1 步统一生成）

天 = 已送达.groupby(['customer_unique_id', '购买日期'],
                  as_index=False)['单金额'].sum()

客户2 = 天.groupby('customer_unique_id').agg(
    购买天数=('购买日期', 'nunique'),
    总金额=('单金额', 'sum'),
)

复购2 = 客户2[客户2['购买天数'] >= 2]
一次2 = 客户2[客户2['购买天数'] == 1]
总2 = 客户2['总金额'].sum()

print('总 GMV %.2f（应等于 12342450.49）' % 总2)
print()
print('复购客户 %d 人 (%.2f%%)，GMV %.2f (%.2f%%)' % (
    len(复购2), len(复购2) / len(客户2) * 100,
    复购2['总金额'].sum(), 复购2['总金额'].sum() / 总2 * 100))
print('一次客户 人均 %.2f' % 一次2['总金额'].mean())
print('复购客户 人均 %.2f' % 复购2['总金额'].mean())
print('倍数 %.2f' % (复购2['总金额'].mean() / 一次2['总金额'].mean()))
print()
天2 = 天.sort_values(['customer_unique_id', '购买日期'])
天2['上次购买'] = 天2.groupby('customer_unique_id')['购买日期'].shift(1)
天2['间隔天数'] = (天2['购买日期'] - 天2['上次购买']).dt.days
间隔2 = 天2['间隔天数'].dropna()
print('有效间隔 %d 个' % len(间隔2))
print('间隔  最小 %.0f  25%% %.0f  中位 %.0f  75%% %.0f  最大 %.0f' % (
    间隔2.min(), 间隔2.quantile(0.25), 间隔2.median(),
    间隔2.quantile(0.75), 间隔2.max()))
