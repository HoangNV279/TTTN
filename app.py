import streamlit as st
import pandas as pd
import numpy as np
import joblib
import re
import unicodedata
import requests
import folium
from streamlit_folium import st_folium
import warnings
warnings.filterwarnings('ignore')

# 1. CẤU HÌNH STREAMLIT
st.set_page_config(
    page_title="Dự đoán giá nhà",
    page_icon="🏠",
    layout="wide"
)

# 2. LOAD MODEL + PREPROCESSING (1 file duy nhất)
@st.cache_resource
def load_bundle():
    return joblib.load("model_bundle.pkl")


bundle = load_bundle()

model = bundle["model"]
area_mapping = bundle["area_mapping"]
global_mean = bundle["global_mean"]
ohe = bundle["ohe"]
mlb = bundle["mlb"]
scaler = bundle["scaler"]
num_cols = bundle["num_cols"]
cat_cols = bundle["cat_cols"]
feature_columns = bundle["feature_columns"]
characteristic_map = bundle["characteristic_map"]

# 3. HÀM XỬ LÝ TÊN COLUMN
def remove_accents(text):

    text = unicodedata.normalize(
        "NFD",
        str(text)
    )

    text = "".join(
        ch for ch in text
        if unicodedata.category(ch) != "Mn"
    )

    text = text.replace("đ", "d")
    text = text.replace("Đ", "D")

    return text


def clean_column_name(name):

    name = remove_accents(name)

    name = name.replace(",", "_")
    name = name.replace(" ", "_")
    name = name.replace("/", "_")

    name = re.sub(
        r"_+",
        "_",
        name
    )

    return name.strip("_")

# 4. PREPROCESSING INPUT
def preprocess_input(df):

    df = df.copy()
    # Target Encoding area_name
    df["area_encoded"] = (
        df["area_name"]
        .map(area_mapping)
        .fillna(global_mean)
    )

    df = df.drop(
        columns=["area_name"]
    )
    # One-Hot Encoding
    encoded = ohe.transform(
        df[cat_cols]
    )
    encoded_columns = [
        clean_column_name(col)
        for col in ohe.get_feature_names_out(
            cat_cols
        )
    ]
    encoded_df = pd.DataFrame(
        encoded,
        columns=encoded_columns,
        index=df.index
    )
    df = pd.concat(
        [
            df.drop(columns=cat_cols),
            encoded_df
        ],
        axis=1
    )

    # Multi-Hot Encoding
    encoded = mlb.transform(
        df["pty_characteristics"]
    )
    characteristic_columns = [
        clean_column_name(
            f"char_{characteristic_map.get(c, c)}"
        )
        for c in mlb.classes_
    ]
    encoded_df = pd.DataFrame(
        encoded,
        columns=characteristic_columns,
        index=df.index
    )
    df = pd.concat(
        [
            df.drop(
                columns=["pty_characteristics"]
            ),
            encoded_df
        ],
        axis=1
    )

    # StandardScaler
    df[num_cols] = scaler.transform(
        df[num_cols]
    )

    # Đảm bảo đúng thứ tự feature
    df = df.reindex(
        columns=feature_columns,
        fill_value=0
    )
    return df

# 5. HÀM GEOCODING
@st.cache_data(ttl=3600, show_spinner=False)
def geocode_vietnam_address(address_detail, district, province):
    """Tìm Latitude/Longitude từ Địa chỉ cụ thể + Quận/Huyện + Tỉnh/TP."""
    parts = [
        x.strip() for x in [address_detail, district, province]
        if x and x.strip()
    ]
    if not parts:
        return None

    # Thêm Việt Nam để giảm khả năng trả về địa điểm cùng tên ở nước khác.
    query = ", ".join(parts + ["Việt Nam"])

    headers = {
        "User-Agent": "HousePricePredictionStreamlit/1.0"
    }

    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": query,
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": 1,
                "countrycodes": "vn"
            },
            headers=headers,
            timeout=10
        )
        response.raise_for_status()
        results = response.json()

        if results:
            item = results[0]
            return {
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
                "display_name": item.get("display_name", query)
            }
        if len(parts) >= 2:
            query_fallback = ", ".join(parts[1:] + ["Việt Nam"])
            response = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={
                    "q": query_fallback,
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "limit": 1,
                    "countrycodes": "vn"
                },
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            results = response.json()

            if results:
                item = results[0]
                return {
                    "lat": float(item["lat"]),
                    "lon": float(item["lon"]),
                    "display_name": item.get("display_name", query_fallback)
                }

    except requests.RequestException as e:
        st.error(f"Không thể kết nối dịch vụ bản đồ: {e}")

    return None

# 6. KHỞI TẠO SESSION STATE
if "latitude" not in st.session_state:
    st.session_state.latitude = 21.0285
if "longitude" not in st.session_state:
    st.session_state.longitude = 105.8542
if "last_geocoded_query" not in st.session_state:
    st.session_state.last_geocoded_query = ""
if "geocode_status" not in st.session_state:
    st.session_state.geocode_status = None 

if "pending_latitude" in st.session_state:
    st.session_state.latitude = st.session_state.pop("pending_latitude")
if "pending_longitude" in st.session_state:
    st.session_state.longitude = st.session_state.pop("pending_longitude")

# 7. GIAO DIỆN
st.title("🏠 Dự đoán giá nhà")
st.write("Nhập thông tin căn nhà để hệ thống dự đoán giá.")
st.divider()

left_col, right_col = st.columns([1, 1], gap="large")

# CỘT TRÁI: NHẬP THÔNG TIN
with left_col:
    st.subheader("📋 Thông tin căn nhà")
    input_col1, input_col2 = st.columns(2)
    with input_col1:
        area = st.number_input(
            "Diện tích (m²)",
            min_value=1,
            max_value=5000,
            value=50,
            step=1
        )
        floors = st.number_input(
            "Số tầng",
            min_value=1,
            max_value=100,
            value=3,
            step=1
        )
    with input_col2:

        bedrooms = st.number_input(
            "Số phòng ngủ",
            min_value=1,
            max_value=50,
            value=3,
            step=1
        )
        bathrooms = st.number_input(
            "Số phòng tắm",
            min_value=1,
            max_value=30,
            value=2,
            step=1
        )
    st.subheader("📍 Địa chỉ")

    # Danh sách Quận/Huyện theo Thành phố
    district_options = {
        "Hà Nội": [
            "Ba Đình",
            "Hoàn Kiếm",
            "Tây Hồ",
            "Long Biên",
            "Cầu Giấy",
            "Đống Đa",
            "Hai Bà Trưng",
            "Hoàng Mai",
            "Thanh Xuân",
            "Sóc Sơn",
            "Đông Anh",
            "Gia Lâm",
            "Nam Từ Liêm",
            "Bắc Từ Liêm",
            "Thanh Trì",
            "Mê Linh",
            "Hà Đông",
            "Sơn Tây",
            "Ba Vì",
            "Chương Mỹ",
            "Đan Phượng",
            "Hoài Đức",
            "Mỹ Đức",
            "Phú Xuyên",
            "Phúc Thọ",
            "Quốc Oai",
            "Thạch Thất",
            "Thanh Oai",
            "Thường Tín",
            "Ứng Hòa"
        ],
        "Hồ Chí Minh": [
            "Quận 1",
            "Quận 3",
            "Quận 4",
            "Quận 5",
            "Quận 6",
            "Quận 7",
            "Quận 8",
            "Quận 10",
            "Quận 11",
            "Quận 12",
            "Bình Thạnh",
            "Tân Bình",
            "Tân Phú",
            "Phú Nhuận",
            "Gò Vấp",
            "Bình Tân",
            "Thủ Đức",
            "Bình Chánh",
            "Cần Giờ",
            "Củ Chi",
            "Hóc Môn",
            "Nhà Bè"
        ]
    }

    province_name = st.selectbox(
        "Tỉnh/Thành phố",
        options=["Hà Nội", "Hồ Chí Minh"],
        index=0
    )

    district_name = st.selectbox(
        "Quận/Huyện",
        options=district_options[province_name]
    )

    address_detail = st.text_input(
        "Địa chỉ cụ thể",
        placeholder="Ví dụ: 123 Nguyễn Trãi, Dịch Vọng..."
    )
    
    st.subheader("🏘️ Đặc điểm bất động sản")
    house_type = st.selectbox(
        "Loại nhà",
        [
            "Chung cư",
            "Nhà biệt thự",
            "Nhà mặt phố mặt tiền",
            "Nhà ngõ hẻm",
            "Nhà phố liền kề"
        ]
    )
    furnishing_sell = st.selectbox(
        "Tình trạng nội thất",
        [
            "Bàn giao thô",
            "Hoàn thiện cơ bản",
            "Không xác định",
            "Nội thất cao cấp",
            "Đầy đủ nội thất"
        ]
    )
    property_legal_document = st.selectbox(
        "Pháp lý",
        [
            "Hợp đồng mua bán",
            "Hợp đồng đặt cọc",
            "Không xác định",
            "Sổ hồng riêng",
            "Đang chờ sổ",
            "Đã có sổ"
        ]
    )
    # Dùng tỉnh/thành phố người dùng nhập làm region_name.
    # Đây là tên cột mà model hiện tại đã được train.
    region_name = province_name

    st.subheader("✨ Đặc điểm")

    characteristic_options = {
        1: "Mặt tiền",
        2: "Hẻm xe hơi",
        3: "Nhà nở hậu",
        4: "Nhà tóp hậu",
        5: "Nhà dính quy hoạch / lộ giới",
        6: "Nhà chưa hoàn công",
        7: "Nhà nát",
        8: "Đất chưa chuyển thổ",
        9: "Hiện trạng khác"
    }
    selected_characteristics = st.multiselect(
        "Chọn đặc điểm",
        options=list(characteristic_options.keys()),
        format_func=lambda x: characteristic_options[x]
    )
    st.divider()

# GEOCODE TỰ ĐỘNG (chạy sau khi đã đọc các ô địa chỉ ở cột trái,
# nhưng trước khi tạo widget number_input(key="latitude"/"longitude")
# ở cột phải, để tránh xung đột session_state).
combined_query = ", ".join(
    p.strip() for p in [address_detail, district_name, province_name]
    if p and p.strip()
)
has_min_address = bool(district_name.strip()) and bool(province_name.strip())

if (
    has_min_address
    and combined_query
    and combined_query != st.session_state.last_geocoded_query
):
    with st.spinner("📍 Đang tự động xác định vị trí trên bản đồ..."):
        location = geocode_vietnam_address(
            address_detail,
            district_name,
            province_name
        )

    st.session_state.last_geocoded_query = combined_query

    if location:
        st.session_state.pending_latitude = location["lat"]
        st.session_state.pending_longitude = location["lon"]
        st.session_state.geocode_status = (
            True,
            f"Đã tìm thấy vị trí: {location['display_name']}"
        )
        st.rerun()
    else:
        st.session_state.geocode_status = (
            False,
            "⚠️ Không tìm thấy vị trí cho địa chỉ này. Bạn có thể bấm "
            "trực tiếp lên bản đồ để chọn vị trí thủ công."
        )

# CỘT PHẢI: BẢN ĐỒ + KẾT QUẢ DỰ ĐOÁN
with right_col:

    st.subheader("📍 Vị trí trên bản đồ")

    if st.session_state.geocode_status:
        ok, message = st.session_state.geocode_status
        if ok:
            st.success(message)
        else:
            st.warning(message)

    map_col1, map_col2 = st.columns(2)

    with map_col1:
        latitude = st.number_input(
            "Latitude",
            min_value=-90.0,
            max_value=90.0,
            step=0.000001,
            format="%.6f",
            key="latitude"
        )

    with map_col2:
        longitude = st.number_input(
            "Longitude",
            min_value=-180.0,
            max_value=180.0,
            step=0.000001,
            format="%.6f",
            key="longitude"
        )

    location_map = folium.Map(
        location=[latitude, longitude],
        zoom_start=15,
        control_scale=True
    )

    folium.Marker(
        [latitude, longitude],
        tooltip="Vị trí hiện tại",
        popup=(
            f"Latitude: {latitude:.6f}<br>"
            f"Longitude: {longitude:.6f}"
        ),
        icon=folium.Icon(icon="home", prefix="fa")
    ).add_to(location_map)

    map_data = st_folium(
        location_map,
        width=None,
        height=400,
        returned_objects=["last_clicked"]
    )

    # Bấm lên bản đồ để thay đổi tọa độ thủ công.
    if map_data and map_data.get("last_clicked"):
        clicked = map_data["last_clicked"]
        clicked_lat = float(clicked["lat"])
        clicked_lon = float(clicked["lng"])

        if (
            abs(clicked_lat - st.session_state.latitude) > 1e-7
            or abs(clicked_lon - st.session_state.longitude) > 1e-7
        ):
            # Không gán trực tiếp vào st.session_state.latitude/longitude ở
            # đây vì widget với key đó đã được tạo trong lượt chạy này.
            # Lưu tạm vào pending_* rồi rerun; giá trị được áp dụng ở đầu
            # script (trước khi widget được tạo lại) trong lượt kế tiếp.
            st.session_state.pending_latitude = clicked_lat
            st.session_state.pending_longitude = clicked_lon
            st.rerun()

    st.info(
        f"📌 Tọa độ đang sử dụng: "
        f"**{st.session_state.latitude:.6f}, "
        f"{st.session_state.longitude:.6f}**"
    )

    st.divider()

    st.subheader("💰 Kết quả dự đoán")

    predict_clicked = st.button(
        "🔮 DỰ ĐOÁN GIÁ",
        use_container_width=True
    )

    if predict_clicked:
        if not district_name.strip() or not province_name.strip():
            st.warning(
                "⚠️ Vui lòng nhập Quận/Huyện và Tỉnh/Thành phố."
            )
        else:
            # Tạo dataframe đầu vào
            input_data = {
                "house_type": [house_type],
                "area_log": [np.log1p(float(area))],
                "floors": [float(floors)],
                "bedrooms": [float(bedrooms)],
                "bathrooms": [float(bathrooms)],
                "furnishing_sell": [
                    furnishing_sell
                ],
                "property_legal_document": [
                    property_legal_document
                ],
                "pty_characteristics": [
                    selected_characteristics
                ],
                "area_name": [
                    district_name
                ],
                "region_name": [
                    province_name
                ],

                "latitude": [
                    st.session_state.latitude
                ],

                "longitude": [
                    st.session_state.longitude
                ]
            }

            input_df = pd.DataFrame(input_data)

            try:
                X_input = preprocess_input(input_df)
                pred_log = model.predict(X_input)[0]
                predicted_price = np.expm1(pred_log)
                st.success("✅ Dự đoán thành công!")
                st.metric(
                    label="Giá nhà dự đoán",
                    value=f"{predicted_price:,.2f} tỷ VNĐ"
                )
            except Exception as e:
                st.error(f"❌ Có lỗi xảy ra: {e}")
    else:
        st.caption(
            "Điền thông tin ở cột bên trái rồi bấm "
            "**🔮 DỰ ĐOÁN GIÁ** để xem kết quả tại đây."
        )