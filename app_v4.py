import streamlit as st
import folium
from streamlit_folium import st_folium
import math

st.title("🗺️ Ứng dụng Tìm Đường Đống Đa (Phiên bản 4)")
st.write("Bấm **2 điểm trên bản đồ** để tìm đường đi ngắn nhất!")

# Tạo bản đồ trung tâm tại Đống Đa
m = folium.Map(location=[21.02, 105.83], zoom_start=13)

# Lấy dữ liệu tương tác từ bản đồ
st_data = st_folium(m, width=700, height=500)

# Lưu danh sách điểm mà người dùng bấm
if "clicked_points" not in st.session_state:
    st.session_state.clicked_points = []

# Khi người dùng bấm vào bản đồ
if st_data and st_data["last_clicked"]:
    lat = st_data["last_clicked"]["lat"]
    lon = st_data["last_clicked"]["lng"]
    if len(st.session_state.clicked_points) < 2:
        st.session_state.clicked_points.append((lat, lon))

# Nếu có điểm, vẽ marker
for i, (lat, lon) in enumerate(st.session_state.clicked_points):
    folium.Marker(
        [lat, lon],
        popup=f"Điểm {i+1}",
        icon=folium.Icon(color="green" if i == 0 else "red")
    ).add_to(m)

# Khi đã có 2 điểm thì tính đường đi
if len(st.session_state.clicked_points) == 2:
    (lat1, lon1), (lat2, lon2) = st.session_state.clicked_points

    # Tính khoảng cách (giả lập đường thẳng)
    distance = math.sqrt((lat1 - lat2) ** 2 + (lon1 - lon2) ** 2) * 111  # km (ước tính)
    folium.PolyLine([st.session_state.clicked_points[0], st.session_state.clicked_points[1]],
                    color="blue", weight=5).add_to(m)

    st.success(f"Khoảng cách ước tính: {distance:.2f} km")

    # Nút reset để chọn lại
    if st.button("🔁 Chọn lại"):
        st.session_state.clicked_points = []

# Hiển thị lại bản đồ cập nhật
st_folium(m, width=700, height=500)
