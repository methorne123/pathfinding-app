# app_algo_map.py
import math
import time

import streamlit as st
from streamlit_folium import st_folium
import folium
import osmnx as ox
import networkx as nx

# ---------- Helpers ----------
def haversine(lat1, lon1, lat2, lon2):
    # Trả về khoảng cách (km) giữa hai điểm (lat, lon)
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return 2 * R * math.asin(math.sqrt(a))

def node_haversine_heuristic(u, v, G):
    # heuristic cho A*
    lat_u, lon_u = G.nodes[u]['y'], G.nodes[u]['x']
    lat_v, lon_v = G.nodes[v]['y'], G.nodes[v]['x']
    return haversine(lat_u, lon_u, lat_v, lon_v) * 1000.0  # trả về mét

def get_graph(place_name="Dong Da, Hanoi, Vietnam", network_type="drive"):
    # tải graph và lưu cache (Streamlit caching)
    return ox.graph_from_place(place_name, network_type=network_type)

# ---------- Basic graph search implementations ----------
def dfs_search(graph, start, goal, max_steps=100000):
    """DFS trả về 1 path (nút-list) nếu tìm thấy, else None. Dùng stack (iterative)."""
    visited = set()
    stack = [(start, [start])]
    steps = 0
    while stack:
        node, path = stack.pop()
        if node == goal:
            return path, steps
        if node in visited:
            continue
        visited.add(node)
        steps += 1
        if steps > max_steps:
            break
        for nbr in graph.neighbors(node):
            if nbr not in visited:
                stack.append((nbr, path + [nbr]))
    return None, steps

def bfs_search(graph, start, goal):
    """BFS trả về đường đi theo số cạnh ít nhất (không xét trọng số)."""
    from collections import deque
    visited = set([start])
    q = deque([(start, [start])])
    steps = 0
    while q:
        node, path = q.popleft()
        if node == goal:
            return path, steps
        steps += 1
        for nbr in graph.neighbors(node):
            if nbr not in visited:
                visited.add(nbr)
                q.append((nbr, path + [nbr]))
    return None, steps

def dijkstra_search(graph, start, goal, weight="length"):
    path = nx.shortest_path(graph, start, goal, weight=weight)
    return path

def astar_search(graph, start, goal, heuristic_fn):
    path = nx.astar_path(graph, start, goal, heuristic=lambda u, v: heuristic_fn(u, v, graph), weight="length")
    return path

# ---------- Streamlit app ----------
st.set_page_config(page_title="Tìm đường - Chọn thuật toán", layout="wide")
st.title("🧭 Ứng dụng Tìm đường (chọn thuật toán): DFS | BFS | Dijkstra | A*")
st.write("Dữ liệu thật từ OpenStreetMap. Bạn có thể chọn địa chỉ hoặc click trên bản đồ để chọn Start/End.")

# Sidebar - cấu hình
with st.sidebar:
    st.header("Cấu hình")
    place_input = st.text_input("Vùng tải bản đồ (place for OSMnx)", "Dong Da, Hanoi, Vietnam")
    network_type = st.selectbox("Loại mạng (network_type)", ["drive", "all_private", "walk", "bike"], index=0)
    load_map_btn = st.button("🔁 Tải/Load lại bản đồ từ OSM")

    st.markdown("---")
    input_mode = st.radio("Chọn cách nhập điểm", ("Click trên bản đồ", "Nhập địa chỉ"))
    algorithm = st.selectbox("Chọn thuật toán", ("Dijkstra (chiều dài)", "A* (heuristic haversine)",
                                                 "BFS (số cạnh ít nhất)", "DFS (thuần tìm đường)"))
    st.markdown("**Giả định tốc độ trung bình (km/h)**")
    avg_speed = st.number_input("Tốc độ (km/h)", min_value=5.0, max_value=120.0, value=30.0, step=5.0)

# Load graph (cached implicitly by st.experimental_memo / caching)
@st.cache_data(show_spinner=False)
def load_graph_cached(place_name, network_type):
    G = get_graph(place_name, network_type)
    # ensure graph has length attributes; OSMnx usually does
    return G

# Load graph when asked or on first run
if 'G' not in st.session_state or load_map_btn:
    with st.spinner("Đang tải/khởi tạo đồ thị từ OSM (có thể mất vài giây)..."):
        try:
            st.session_state.G = load_graph_cached(place_input, network_type)
            st.success("Đã tải xong đồ thị.")
        except Exception as e:
            st.error(f"Lỗi khi tải đồ thị: {e}")
            st.stop()

G = st.session_state.G

# Center map at approximate center of graph
nodes = list(G.nodes)
center_lat = sum(G.nodes[n]['y'] for n in nodes) / len(nodes)
center_lon = sum(G.nodes[n]['x'] for n in nodes) / len(nodes)

# Map creation
m = folium.Map(location=[center_lat, center_lon], zoom_start=14)
# If there are edges we can add them as a layer (optional, can be heavy)
# ox.plot_graph_folium(G, graph_map=m)  # optional heavy call

# Provide UI for input mode
start_node = None
end_node = None
start_coord = None
end_coord = None

if input_mode == "Nhập địa chỉ":
    col1, col2 = st.columns(2)
    with col1:
        start_addr = st.text_input("Địa chỉ bắt đầu (hoặc tên địa điểm):", "Dai hoc Cong Doan, Dong Da, Hanoi")
    with col2:
        end_addr = st.text_input("Địa chỉ đích (hoặc tên địa điểm):", "Van Mieu - Quoc Tu Giam, Dong Da, Hanoi")

    if st.button("🔍 Tìm tọa độ từ địa chỉ"):
        with st.spinner("Geocoding..."):
            try:
                start_coord = ox.geocode(start_addr)
                end_coord = ox.geocode(end_addr)
                st.success(f"Start: {start_coord} | End: {end_coord}")
                # nearest nodes
                start_node = ox.distance.nearest_nodes(G, X=start_coord[1], Y=start_coord[0])
                end_node = ox.distance.nearest_nodes(G, X=end_coord[1], Y=end_coord[0])
            except Exception as e:
                st.error(f"Không geocode được: {e}")

# Click on map mode
st.markdown("**Hoặc** click trên bản đồ để chọn điểm (bấm lần lượt Start rồi End).")
map_data = st_folium(m, width=800, height=600)

# Manage clicks in session_state
if "clicked_points" not in st.session_state:
    st.session_state.clicked_points = []

if map_data and map_data.get("last_clicked"):
    lat = map_data["last_clicked"]["lat"]
    lon = map_data["last_clicked"]["lng"]
    # when user clicks add point (max 2)
    if len(st.session_state.clicked_points) < 2:
        st.session_state.clicked_points.append((lat, lon))
    # show info
    st.info(f"Clicked: {(lat, lon)}")

# If user clicked, convert to nearest nodes
if st.session_state.clicked_points:
    if len(st.session_state.clicked_points) >= 1:
        start_coord = st.session_state.clicked_points[0]
        start_node = ox.distance.nearest_nodes(G, X=start_coord[1], Y=start_coord[0])
    if len(st.session_state.clicked_points) >= 2:
        end_coord = st.session_state.clicked_points[1]
        end_node = ox.distance.nearest_nodes(G, X=end_coord[1], Y=end_coord[0])

# Show selected points summary
col_a, col_b, col_c = st.columns([1,1,2])
with col_a:
    if start_coord:
        st.success(f"Start coord: {start_coord}")
    else:
        st.write("Start coord: —")
with col_b:
    if end_coord:
        st.success(f"End coord: {end_coord}")
    else:
        st.write("End coord: —")
with col_c:
    if st.button("🔁 Reset chọn"):
        st.session_state.clicked_points = []
        start_coord = end_coord = None
        start_node = end_node = None
        st.experimental_rerun()

# If both start & end are present, show a button to run selected algorithm
if start_node is not None and end_node is not None:
    if st.button("▶️ Tìm đường bằng thuật toán được chọn"):
        # compute path depending on algorithm
        start_time = time.time()
        path = None
        steps_info = None
        try:
            if algorithm.startswith("Dijkstra"):
                path = dijkstra_search(G, start_node, end_node, weight="length")
            elif algorithm.startswith("A*"):
                path = astar_search(G, start_node, end_node, node_haversine_heuristic)
            elif algorithm.startswith("BFS"):
                # convert graph to undirected simple graph without weights for BFS/DFS traversal
                path, steps_info = bfs_search(G, start_node, end_node)
            elif algorithm.startswith("DFS"):
                path, steps_info = dfs_search(G, start_node, end_node)
        except nx.NetworkXNoPath:
            st.error("Không có đường đi nối 2 điểm trên đồ thị OSM.")
        except Exception as e:
            st.error(f"Lỗi khi tìm đường: {e}")

        elapsed = time.time() - start_time

        if path:
            # Draw route on map
            route_coords = [(G.nodes[n]['y'], G.nodes[n]['x']) for n in path]
            folium.PolyLine(route_coords, color="blue", weight=6, opacity=0.8).add_to(m)
            # add markers
            folium.Marker(route_coords[0], tooltip="Start", icon=folium.Icon(color="green")).add_to(m)
            folium.Marker(route_coords[-1], tooltip="End", icon=folium.Icon(color="red")).add_to(m)

            # compute length in meters along path using edge lengths if available
            total_len = 0.0
            for u, v in zip(path[:-1], path[1:]):
                # choose shortest edge between u and v
                try:
                    data = min((edata for _, _, edata in G.edges(u, v, data=True)), key=lambda d: d.get("length", float('inf')))
                    total_len += data.get("length", 0.0)
                except ValueError:
                    # fallback: euclidean distance
                    total_len += haversine(G.nodes[u]['y'], G.nodes[u]['x'], G.nodes[v]['y'], G.nodes[v]['x']) * 1000.0

            est_time_min = (total_len/1000.0) / max(0.1, avg_speed) * 60.0

            st.success(f"✅ Tìm được đường gồm {len(path)} nút.")
            st.write(f"Độ dài tuyến (ước tính theo cạnh): {total_len:.1f} m")
            st.write(f"Thời gian ước tính (với {avg_speed} km/h): {est_time_min:.1f} phút")
            st.write(f"Thời gian thuật toán: {elapsed:.3f} s")
            if steps_info is not None:
                st.write(f"Số bước (thuật toán BFS/DFS nội bộ): {steps_info}")

            # re-show updated map
            st_folium(m, width=900, height=600)
        else:
            st.warning("Không tìm được đường (path is None).")
else:
    st.info("Chọn Start và End bằng click trên bản đồ hoặc điền địa chỉ rồi nhấn 'Tìm tọa độ'.")

st.markdown("---")
st.write("Ghi chú:")
st.write("- DFS/BFS tìm đường theo kết nối (không xét trọng số độ dài). BFS trả về đường có ít cạnh nhất, DFS trả về 1 đường khả dĩ (không tối ưu).")
st.write("- Dijkstra và A* xét trọng số `length` (m) từ OSM và trả về đường ngắn nhất theo chiều dài.")
st.write("- A* sử dụng heuristic Haversine (ước lượng khoảng cách thẳng).")
