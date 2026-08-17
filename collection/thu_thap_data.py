"""
Crawl toàn bộ tin đăng nhà đất từ Chotot ad-listing API.

Cách dùng:
    pip install requests
    python crawl_chotot.py

Kết quả: file nhatot_dataset.csv chứa toàn bộ tin thu được.

Ghi chú:
- Mỗi tổ hợp (region_v2, cg) trả về field "total" = tổng số tin có thể lấy
  (nhatot giới hạn cứng ở 10000, tức tối đa 500 trang với limit=20).
- Script tự đọc "total" từ response đầu tiên và dừng khi o >= total,
  không hard-code số trang.
- page và o luôn đồng bộ: o = (page - 1) * limit
"""

import requests
import time
import csv
import json

BASE_URL = "https://gateway.chotot.com/v1/public/ad-listing"

# Các tổ hợp cần crawl (region_v2, cg) lấy từ 4 URL bạn cung cấp
# region_v2 = 13000: TP.HCM, 12000: (Bình Dương/khu vực khác tuỳ mã bạn dùng)
# cg = 1020: Nhà ở, cg = 1010: (loại BĐS khác, ví dụ đất/căn hộ tuỳ danh mục nhatot)
TARGETS = [
    {"region_v2": 13000, "cg": 1020},
    {"region_v2": 13000, "cg": 1010},
    {"region_v2": 12000, "cg": 1010},
    {"region_v2": 12000, "cg": 1020},
]

LIMIT = 20
FINGERPRINT = "c8591fe0-e862-4780-9e92-329c356c51b4"

COMMON_PARAMS = {
    "st": "s,k",
    "limit": LIMIT,
    "w": 1,
    "fingerprint": FINGERPRINT,
    "include_expired_ads": "true",
    "key_param_included": "true",
    "video_count_included": "true",
}

# Các field cần lấy trực tiếp từ mỗi ad (nếu ad không có field nào đó -> để trống)
FIELDS = [
    "list_time",
    "category_name",
    "size",
    "living_size",
    "floors",
    "rooms",
    "toilets",
    "furnishing_sell",
    "property_legal_document",
    "pty_characteristics",
    "street_name",
    "ward_name",
    "ward_name_v3",
    "area_name",
    "area_v2",
    "region_name",
    "region_name_v3",
    "region_v2",
    "latitude",
    "longitude",
    "location",
    "price",
    "price_million_per_m2",
]

# Các field lấy từ mảng "params" theo id (không nằm trực tiếp ở top-level)
PARAM_FIELDS = {
    "house_type": "house_type",   # label "Loại hình"
    "direction": "direction",     # label "Hướng cửa chính"
}


def get_param_value(ad, param_id):
    """Lấy 'value' trong mảng params ứng với id cho trước (vd house_type, direction)."""
    for p in ad.get("params", []):
        if p.get("id") == param_id:
            return p.get("value")
    return ""


def fetch_page(region_v2, cg, page):
    o = (page - 1) * LIMIT
    params = dict(COMMON_PARAMS)
    params.update({
        "region_v2": region_v2,
        "cg": cg,
        "o": o,
        "page": page,
    })
    resp = requests.get(BASE_URL, params=params, timeout=20)
    resp.raise_for_status()
    return resp.json()


def crawl_target(region_v2, cg, writer):
    page = 1
    collected = 0
    total = None

    while True:
        data = fetch_page(region_v2, cg, page)
        ads = data.get("ads", [])
        if total is None:
            total = data.get("total", 0)
            print(f"[region_v2={region_v2}, cg={cg}] total={total}")

        if not ads:
            break

        for ad in ads:
            row = {f: ad.get(f, "") for f in FIELDS}
            row["house_type"] = get_param_value(ad, "house_type")
            row["direction"] = get_param_value(ad, "direction")
            # pty_characteristics là list -> lưu dạng chuỗi JSON để không vỡ CSV
            if isinstance(row.get("pty_characteristics"), list):
                row["pty_characteristics"] = json.dumps(row["pty_characteristics"], ensure_ascii=False)
            writer.writerow(row)
            collected += 1

        o_next = page * LIMIT  # o của trang kế tiếp
        print(f"  page={page} o={((page-1)*LIMIT)} collected_so_far={collected}/{total}")

        if o_next >= total:
            break

        page += 1
        time.sleep(0.5)  # tránh gọi quá nhanh bị chặn

    return collected


def main():
    fieldnames = ["house_type", "direction"] + FIELDS
    with open("nhatot_dataset.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        grand_total = 0
        for t in TARGETS:
            n = crawl_target(t["region_v2"], t["cg"], writer)
            grand_total += n

        print(f"\nHoàn tất. Tổng số tin thu được: {grand_total}")
        print("Đã lưu vào nhatot_dataset.csv")


if __name__ == "__main__":
    main()