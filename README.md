# Dự Án Dự Đoán Giá Nhà (Housing Price Prediction)

Dự án này xây dựng một ứng dụng web trực quan sử dụng Streamlit để dự đoán giá nhà tại Việt Nam (tập trung chủ yếu vào khu vực TP. Hồ Chí Minh và Hà Nội). Mô hình máy học được huấn luyện dựa trên dữ liệu thu thập từ các tin đăng bất động sản (Chợ Tốt / Nhà Tốt).

---

## 📂 Cấu Trúc Thư Mục Dự Án

Dưới đây là mô tả chi tiết về các tệp tin và thư mục trong dự án này:

*   **[app.py](file:///d:/DaiHoc/code/python/KHDL/predict_house/app.py)**: Tệp tin chạy chính của ứng dụng web Streamlit. Nó chịu trách nhiệm hiển thị giao diện người dùng (UI), nhận thông tin nhập vào (địa chỉ, số phòng, diện tích, pháp lý,...), xử lý dữ liệu đầu vào thông qua pipeline chuẩn hóa, gọi mô hình dự đoán và hiển thị vị trí căn nhà trên bản đồ tương tác Folium.
*   **[model_bundle.pkl](file:///d:/DaiHoc/code/python/KHDL/predict_house/model_bundle.pkl)**: File đóng gói pipeline huấn luyện và mô hình dự đoán (được lưu bằng `joblib`), bao gồm:
    *   Mô hình học máy dự đoán giá nhà.
    *   Bộ mã hóa One-Hot Encoding (`ohe`) và Multi-Hot Encoding (`mlb`).
    *   Bộ chuẩn hóa StandardScaler (`scaler`).
    *   Bảng ánh xạ Target Encoding cho các khu vực (`area_mapping`).
    *   Danh sách cột đặc trưng (`feature_columns`).
*   **[requirements.txt](file:///d:/DaiHoc/code/python/KHDL/predict_house/requirements.txt)**: Danh sách các thư viện Python cần thiết để chạy dự án.
*   **[collection/](file:///d:/DaiHoc/code/python/KHDL/predict_house/collection)**: Thư mục chứa mã nguồn thu thập dữ liệu:
    *   **[thu_thap_data.py](file:///d:/DaiHoc/code/python/KHDL/predict_house/collection/thu_thap_data.py)**: Script Python dùng để cào dữ liệu tin đăng bất động sản tự động từ API ad-listing công khai của Chợ Tốt.
*   **[dataset/](file:///d:/DaiHoc/code/python/KHDL/predict_house/dataset)**: Thư mục lưu trữ dữ liệu:
    *   **[nhatot_data.csv](file:///d:/DaiHoc/code/python/KHDL/predict_house/dataset/nhatot_data.csv)**: Dữ liệu thô thu thập được từ quá trình crawl.
    *   **[nhatot_dataset_clean.csv](file:///d:/DaiHoc/code/python/KHDL/predict_house/dataset/nhatot_dataset_clean.csv)**: Dữ liệu đã qua làm sạch, loại bỏ ngoại lai và tiền xử lý sẵn sàng cho việc huấn luyện mô hình.
*   **[plots/](file:///d:/DaiHoc/code/python/KHDL/predict_house/plots)**: Chứa toàn bộ các biểu đồ phân tích dữ liệu trực quan sinh động (phân phối giá, độ tương quan tính năng, biểu đồ hộp các thuộc tính, bản đồ mật độ địa lý ở Hà Nội/TP.HCM,...).
*   **[housing_price_prediction.ipynb](file:///d:/DaiHoc/code/python/KHDL/predict_house/housing_price_prediction.ipynb)** và **[nha_tot.ipynb](file:///d:/DaiHoc/code/python/KHDL/predict_house/nha_tot.ipynb)**: Các file Jupyter Notebook chứa quy trình nghiên cứu khoa học dữ liệu bao gồm: khám phá dữ liệu (EDA), kỹ nghệ đặc trưng (Feature Engineering), huấn luyện các mô hình thử nghiệm và đánh giá độ chính xác của mô hình.

---

## 🛠️ Hướng Dẫn Cài Đặt và Chạy Ứng Dụng

### 1. Yêu cầu hệ thống
Máy tính của bạn cần cài đặt sẵn **Python 3.8+**.

### 2. Thiết lập môi trường ảo và cài đặt thư viện
Khuyên dùng môi trường ảo để tránh xung đột thư viện:

```bash
# Tạo môi trường ảo (venv)
python -m venv venv

# Kích hoạt môi trường ảo:
# Trên Windows (Command Prompt / Powershell):
venv\Scripts\activate

# Trên macOS / Linux:
source venv/bin/activate
```

Sau khi kích hoạt môi trường ảo, tiến hành cài đặt các thư viện trong [requirements.txt](file:///d:/DaiHoc/code/python/KHDL/predict_house/requirements.txt):

```bash
pip install -r requirements.txt
```

> **Lưu ý**: Ngoài các thư viện trong `requirements.txt`, ứng dụng còn sử dụng `requests`, `folium` và `streamlit-folium` để hiển thị bản đồ. Bạn có thể cài đặt bổ sung nếu bị báo thiếu thư viện bằng lệnh:
> ```bash
> pip install requests folium streamlit-folium
> ```

### 3. Khởi chạy Web App Streamlit
Để khởi động ứng dụng giao diện web, chạy lệnh sau:

```bash
streamlit run app.py
```

Ứng dụng sẽ tự động mở trên trình duyệt của bạn (thường tại địa chỉ `http://localhost:8501`).

---