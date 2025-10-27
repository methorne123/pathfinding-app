import streamlit as st
import folium
from streamlit_folium import st_folium
import networkx as nx

st.title("🧭 Ứng dụng Tìm đường - AI Project (Phiên bản 3)")
st.write("Chọn hai điểm trong khu vực **Đống Đa** để tìm đường đi ngắn nhất!")

# Khởi tạo bản đồ
m = folium.Map(location=[21.02, 105.83], zoom_start=13)

# Một số điểm mẫu (tọa độ thực tế quanh quận Đống Đa)
points = {
    "Trường ĐH Thủy Lợi": [21.0065, 105.8303],
    "Văn Miếu Quốc Tử Giám": [21.0280, 105.8355],
    "Hồ Đắc Di": [21.0134, 105.8295],
    "Ngã Tư Sở": [21.0081, 105.8216],
    "Hồ Giảng Võ": [21.0234, 105.8248],
}

# Chọn điểm bắt đầu và kết thúc
start = st.selectbox("🏁 Chọn điểm bắt đầu:", list(points.keys()))
end = st.selectbox("🏠 Chọn điểm kết thúc:", list(points.keys()))

# Tạo đồ thị đơn giản (mỗi điểm nối với nhau)
G = nx.Graph()
for name1, coord1 in points.items():
    for name2, coord2 in points.items():
        if name1 != name2:
            dist = ((coord1[0]-coord2[0])**2 + (coord1[1]-coord2[1])**2)**0.5
            G.add_edge(name1, name2, weight=dist)

# Khi người dùng nhấn nút
if st.button("🔍 Tìm đường"):
    path = nx.shortest_path(G, source=start, target=end, weight='weight')
    st.success(f"Đường đi ngắn nhất: {' → '.join(path)}")

    # Vẽ đường đi
    route_coords = [points[p] for p in path]
    folium.PolyLine(route_coords, color="blue", weight=5).add_to(m)

# Hiển thị các marker
for name, coord in points.items():
    folium.Marker(coord, popup=name).add_to(m)

# Hiển thị bản đồ
st_folium(m, width=700, height=500)
