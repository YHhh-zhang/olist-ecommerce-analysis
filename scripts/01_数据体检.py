# -*- coding: utf-8 -*-
"""
01_数据体检.py

目的：在动手清洗之前，先把 11 张表摸清楚。
     学会这一步，你才知道"该清洗什么"，而不是凭感觉删数据。

检查五件事：
    1. 规模：多少行、多少列、占多少内存
    2. 主键：是不是唯一的（决定能不能当关联键）
    3. 缺失：哪些字段有空值、空多少
    4. 数值与时间：范围合不合理、有没有负数和未来日期
    5. 关联完整性：子表的键在父表里能不能找到（有没有孤儿记录）

输出：reports/01_数据体检报告.md
"""

from pathlib import Path
import pandas as pd

# ---------- 路径：所有脚本都用绝对路径，避免"在我电脑上能跑"的问题 ----------
RAW = Path(r"D:\电商运营分析项目\data\raw\olist")
REPORT = Path(r"D:\电商运营分析项目\reports")
REPORT.mkdir(parents=True, exist_ok=True)

# ---------- 收集输出：既打印到屏幕，也写进报告文件 ----------
lines: list[str] = []


def p(text: str = "") -> None:
    print(text)
    lines.append(str(text))


def section(title: str) -> None:
    p()
    p(f"## {title}")
    p()


# ---------- 读表 ----------
FILES = [
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "product_category_name_translation.csv",
    "olist_marketing_qualified_leads_dataset.csv",
    "olist_closed_deals_dataset.csv",
]

data: dict[str, pd.DataFrame] = {}
for f in FILES:
    data[f] = pd.read_csv(RAW / f)

orders = data["olist_orders_dataset.csv"]
items = data["olist_order_items_dataset.csv"]
payments = data["olist_order_payments_dataset.csv"]
reviews = data["olist_order_reviews_dataset.csv"]
customers = data["olist_customers_dataset.csv"]
products = data["olist_products_dataset.csv"]
sellers = data["olist_sellers_dataset.csv"]
geo = data["olist_geolocation_dataset.csv"]
trans = data["product_category_name_translation.csv"]
mql = data["olist_marketing_qualified_leads_dataset.csv"]
deals = data["olist_closed_deals_dataset.csv"]

p("# Olist 数据体检报告")
p()
p("> 由 scripts/01_数据体检.py 自动生成")

# ============ 1. 规模 ============
section("1. 规模")
p("| 表 | 行数 | 列数 | 内存(MB) |")
p("|---|---:|---:|---:|")
for f in FILES:
    df = data[f]
    mb = df.memory_usage(deep=True).sum() / 1024 / 1024
    p(f"| {f} | {len(df):,} | {df.shape[1]} | {mb:.1f} |")

# ============ 2. 主键唯一性 ============
section("2. 主键唯一性")
keys = {
    "orders": ("olist_orders_dataset.csv", ["order_id"]),
    "customers": ("olist_customers_dataset.csv", ["customer_id"]),
    "products": ("olist_products_dataset.csv", ["product_id"]),
    "sellers": ("olist_sellers_dataset.csv", ["seller_id"]),
    "reviews": ("olist_order_reviews_dataset.csv", ["review_id"]),
    "order_items": ("olist_order_items_dataset.csv", ["order_id", "order_item_id"]),
    "payments": ("olist_order_payments_dataset.csv", ["order_id", "payment_sequential"]),
    "mql": ("olist_marketing_qualified_leads_dataset.csv", ["mql_id"]),
}
p("| 表 | 主键 | 总行数 | 去重后 | 是否唯一 |")
p("|---|---|---:|---:|---|")
for name, (f, cols) in keys.items():
    df = data[f]
    dup = len(df) - len(df.drop_duplicates(subset=cols))
    flag = "唯一" if dup == 0 else f"重复 {dup:,} 行"
    p(f"| {name} | {'+'.join(cols)} | {len(df):,} | {len(df.drop_duplicates(subset=cols)):,} | {flag} |")

# ============ 3. 缺失值 ============
section("3. 缺失值（只列有缺失的字段）")
for f in FILES:
    df = data[f]
    miss = df.isna().sum()
    miss = miss[miss > 0]
    if len(miss) == 0:
        p(f"- **{f}**：无缺失")
        continue
    p(f"- **{f}**")
    for col, n in miss.items():
        p(f"    - `{col}`：{n:,} 条（{n / len(df) * 100:.1f}%）")

# ============ 4. 时间与数值 ============
section("4. 时间范围与数值异常")
time_cols = [
    ("orders", "order_purchase_timestamp"),
    ("orders", "order_approved_at"),
    ("orders", "order_delivered_carrier_date"),
    ("orders", "order_delivered_customer_date"),
    ("orders", "order_estimated_delivery_date"),
    ("items", "shipping_limit_date"),
    ("reviews", "review_creation_date"),
    ("mql", "first_contact_date"),
    ("deals", "won_date"),
]
lookup = {"orders": orders, "items": items, "reviews": reviews, "mql": mql, "deals": deals}
for name, col in time_cols:
    s = pd.to_datetime(lookup[name][col], errors="coerce")
    p(f"- `{name}.{col}`：{s.min()} ~ {s.max()}，无法解析 {s.isna().sum():,} 条")

p()
p("数值字段异常检查：")
p(f"- `items.price` <= 0：{(items['price'] <= 0).sum():,} 条；最小 {items['price'].min():.2f}")
p(f"- `items.freight_value` < 0：{(items['freight_value'] < 0).sum():,} 条")
p(f"- `payments.payment_value` <= 0：{(payments['payment_value'] <= 0).sum():,} 条")
p(f"- `products.product_weight_g` 为空：{products['product_weight_g'].isna().sum():,} 条")

p()
p("订单状态分布：")
for status, n in orders["order_status"].value_counts().items():
    p(f"- {status}：{n:,}（{n / len(orders) * 100:.2f}%）")

# ============ 5. 关联完整性 ============
section("5. 关联完整性（子表键在父表中找不到 = 孤儿记录）")


def orphan_check(child_name: str, child: pd.DataFrame, ccol: str,
                 parent_name: str, parent: pd.DataFrame, pcol: str) -> None:
    child_keys = set(child[ccol].dropna())
    parent_keys = set(parent[pcol].dropna())
    orphan = child_keys - parent_keys
    p(f"- `{child_name}.{ccol}` → `{parent_name}.{pcol}`：孤儿 {len(orphan):,} 个")


orphan_check("order_items", items, "order_id", "orders", orders, "order_id")
orphan_check("order_items", items, "product_id", "products", products, "product_id")
orphan_check("order_items", items, "seller_id", "sellers", sellers, "seller_id")
orphan_check("payments", payments, "order_id", "orders", orders, "order_id")
orphan_check("reviews", reviews, "order_id", "orders", orders, "order_id")

merged = orders.merge(customers, on="customer_id", how="left")
p(f"- `orders` 关联 `customers` 后丢失客户信息：{merged['customer_unique_id'].isna().sum():,} 条")

# 品类翻译覆盖率
prod_cat = set(products["product_category_name"].dropna())
trans_cat = set(trans["product_category_name"])
p(f"- 商品品类有 {len(prod_cat)} 种，翻译表覆盖 {len(prod_cat & trans_cat)} 种，"
  f"缺翻译 {len(prod_cat - trans_cat)} 种")

# ============ 6. 业务口径提示 ============
section("6. 写分析前必须先想清楚的三个口径问题")
p("1. **GMV 算不算运费？** 本项目的口径是：GMV = 商品金额(price) + 运费(freight_value)，"
  "即用户实际支付给平台的商品相关金额；支付表另有 payment_value，含分期，可与订单表交叉校验。")
p("2. **哪些订单算有效订单？** `order_status` 里只有 delivered 是真正完成的，"
  "shipped/processing/invoiced 属于在途，canceled/unavailable 是流失。做 GMV 时至少要区分"
  "「下单口径」和「成交口径」。")
p("3. **时间字段截断。** 数据最后两个月（2018-09、2018-10）订单量骤降，不是业务下滑，"
  "而是数据抓取时点造成的截断，做趋势图时要么剔除，要么在图注里说明。")

# ---------- 写文件 ----------
out_file = REPORT / "01_数据体检报告.md"
out_file.write_text("\n".join(lines), encoding="utf-8")
print(f"\n报告已保存：{out_file}")