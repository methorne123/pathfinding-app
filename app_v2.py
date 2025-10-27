import streamlit as st
import folium
from streamlit_folium import st_folium

# Tiêu đề ứng dụng
st.title("🗺️ Ứng dụng Tìm đường - AI Project (Phiên bản 2)")
st.write("Chào mừng bạn đến với phiên bản tương tự của ứng dụng tìm đường Đống Đa!")

# Tạo bản đồ tại vị trí quận Đống Đa
m = folium.Map(location=[21.02, 105.83], zoom_start=13)

# Hiển thị bản đồ trong giao diện Streamlit
st_data = st_folium(m, width=700, height=500)
