import streamlit as st
import numpy as np
import subprocess
import time
import jieba
import re
import os
import pandas as pd
import altair as alt
import numpy as np
from collections import deque, Counter
from datetime import timedelta
from wordcloud import WordCloud # 引入词云库
import matplotlib.pyplot as plt

# 引入爬虫模块
import crawler 

# --- 配置 ---
# 获取当前脚本(app.py)所在的绝对路径：F:\HotWordSystem\web_ui
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# C++程序的路径
CPP_BINARY_PATH = os.path.join(CURRENT_DIR, "../bin/hotword_core.exe") 
# 输入数据的路径
DATA_FILE_PATH = os.path.join(CURRENT_DIR, "../data/input.txt")
# 敏感词文件的路径
SENSITIVE_FILE_PATH = os.path.join(CURRENT_DIR, "../data/sensitive.txt")

# 字体路径：WordCloud需要中文字体
FONT_PATH = "C:/Windows/Fonts/simhei.ttf" 
if not os.path.exists(FONT_PATH):
    FONT_PATH = None 

st.set_page_config(layout="wide", page_title="热词统计与分析系统")

# --- 辅助函数 ---
def save_sensitive_words(text_input):
    """保存敏感词到文件"""
    words = text_input.replace("\n", " ").replace("，", " ").replace(",", " ").split()
    with open(SENSITIVE_FILE_PATH, 'w', encoding='utf-8') as f:
        f.write("\n".join(words))
    return words

def load_sensitive_words_set():
    """读取敏感词为Set，供Python端使用"""
    if not os.path.exists(SENSITIVE_FILE_PATH): return set()
    with open(SENSITIVE_FILE_PATH, 'r', encoding='utf-8') as f:
        return set(f.read().split())
    
def create_circular_mask(h, w):
    """生成圆形遮罩"""
    center_x, center_y = w // 2, h // 2
    y, x = np.ogrid[:h, :w]
    mask = (x - center_x) ** 2 + (y - center_y) ** 2 > (min(center_x, center_y) - 10) ** 2
    return 255 * mask.astype(int)

def generate_wordcloud(freq_dict):
    """生成词云"""
    if not freq_dict: return None
    #生成圆形蒙版 (800x800)
    mask = create_circular_mask(800, 800)
    try:
        wc = WordCloud(
            font_path=FONT_PATH,        # 字体路径
            width=800, height=800,      # 画布大小
            background_color="white",   # 纯白背景
            mask=mask,                  # 圆形遮罩
            contour_width=3,            # 轮廓线宽
            contour_color="steelblue",  # 轮廓颜色
            colormap="magma",           # 颜色：岩浆色
            max_words=100,              # 词数上限
            scale=2,                    # 2倍高清
            random_state=42             # 固定布局
        ).generate_from_frequencies(freq_dict)
        return wc
    except Exception as e:
        st.error(f"词云生成失败: {e}")
        return None

# --- 侧边栏：全局控制 ---
st.sidebar.title("⚙️ 系统控制台")

# 1. 敏感词管理
st.sidebar.subheader("🛡️ 敏感词管理")
# 读取现有敏感词
if os.path.exists(SENSITIVE_FILE_PATH):
    with open(SENSITIVE_FILE_PATH, 'r', encoding='utf-8') as f:
        default_sensitive = f.read()
else:
    default_sensitive = "脏话 广告"

sensitive_input = st.sidebar.text_area(
    "输入敏感词 (空格或换行分隔)", 
    value=default_sensitive,
    height=100
)
# 实时保存敏感词
current_sensitive_set = set(save_sensitive_words(sensitive_input))
st.sidebar.success(f"已加载 {len(current_sensitive_set)} 个敏感词")

# 2. 其他参数
k_value = st.sidebar.slider("Top-K 阈值", 1, 50, 10)

# --- 主界面 ---
st.title("🔥 热词统计与分析系统 ")
tab1, tab2, tab3, tab4 = st.tabs([
    "🚀 实时流模拟", 
    "📊 历史范围查询", 
    "📈 趋势分析", 
    "🕷️ 视频弹幕爬取"
])

# ================= Tab 1: 实时流模拟 (C++ Core + WordCloud) =================
with tab1:
    col1, col2 = st.columns([1, 1.5])
    with col1:
        window_size = st.number_input("滑动窗口大小 (秒)", value=600)
        speed = st.slider("流速 (秒/条)", 0.01, 0.5, 0.05)
        run_simulation = st.checkbox("启动实时引擎", value=False)
        
        # 日志区
        log_placeholder = st.empty()

    with col2:
        # 可视化区：分为柱状图和词云
        chart_tabs = st.tabs(["📊 柱状图", "☁️ 实时词云"])
        with chart_tabs[0]:
            bar_chart_ph = st.empty()
        with chart_tabs[1]:
            word_cloud_ph = st.empty()

    if run_simulation:
        process = subprocess.Popen(
            [CPP_BINARY_PATH, str(window_size)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1
        )
        logs = deque(maxlen=10)

        try:
            with open(DATA_FILE_PATH, 'r', encoding='utf-8') as f:
                for line in f:
                    if not run_simulation: break
                    line = line.strip()
                    if not line: continue

                    match = re.match(r'(\[\d+:\d+:\d+\])(.*)', line)
                    if match:
                        ts_str = match.group(1)
                        content = match.group(2)
                        
                        # Python分词预处理
                        words = [w for w in jieba.lcut(content) if len(w) > 1 and w not in current_sensitive_set]
                        
                        # 传输给C++
                        process.stdin.write(f"{ts_str} {' '.join(words)}\n")
                        process.stdin.write(f"[ACTION] QUERY K={k_value}\n")
                        process.stdin.flush()
                        
                        # 读取C++输出
                        hot_words = [] # list of (word, count)
                        reading = False
                        while True:
                            out = process.stdout.readline().strip()
                            if out == "---TOPK_START---":
                                reading = True
                                hot_words = []
                            elif out == "---TOPK_END---":
                                break
                            elif reading:
                                p = out.split()
                                if len(p) >= 2: hot_words.append((p[0], int(p[1])))
                        
                        # --- 更新 UI ---
                        # 1. 日志
                        log_entry = f"{ts_str}\n" + "\n".join([f"{i+1}. {w} ({c})" for i,(w,c) in enumerate(hot_words)])
                        logs.append(log_entry)
                        log_placeholder.text_area("实时日志", "\n\n".join(logs), height=400)

                        if hot_words:
                            # 2. 柱状图
                            df_rt = pd.DataFrame(hot_words, columns=["word", "count"])
                            c = alt.Chart(df_rt).mark_bar().encode(
                                x='count', y=alt.Y('word', sort='-x'), color='count'
                            )
                            bar_chart_ph.altair_chart(c, use_container_width=True)
                            
                            # 3. 词云
                            freq_dict = {w: c for w, c in hot_words}
                            wc_img = generate_wordcloud(freq_dict)
                            if wc_img:
                                word_cloud_ph.image(wc_img.to_array(), use_container_width=True)
                        
                        time.sleep(speed)
        except Exception as e:
            st.error(f"引擎运行错误: {e}")
        finally:
            process.kill()


# --- 通用数据加载 (给Tab 2/3用) ---
@st.cache_data
def load_data_for_analysis():
    records = []
    try:
        with open(DATA_FILE_PATH, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line: continue
                match = re.match(r'(\[\d+:\d+:\d+\])(.*)', line)
                if match:
                    h, m, s = map(int, match.group(1).strip("[]").split(":"))
                    sec = h*3600 + m*60 + s
                    
                    content = match.group(2)
                    words = jieba.lcut(content)
                    for w in words:
                        if len(w) > 1 and w not in current_sensitive_set:
                            records.append({"seconds": sec, "word": w})
    except: return pd.DataFrame()
    return pd.DataFrame(records)

df_all = load_data_for_analysis()

# ================= Tab 2: 历史查询 =================
with tab2:
    if not df_all.empty:
        st.write("### 🕰️ 历史词云与统计")
        min_s, max_s = int(df_all['seconds'].min()), int(df_all['seconds'].max())
        
        # 双端滑块
        time_range = st.slider("选择时间区间", min_s, max_s, (min_s, min(max_s, min_s+600)))
        
        # 过滤
        mask = (df_all['seconds'] >= time_range[0]) & (df_all['seconds'] <= time_range[1])
        filtered = df_all.loc[mask]
        
        if not filtered.empty:
            # 统计
            cnts = filtered['word'].value_counts().head(k_value).reset_index()
            cnts.columns = ['word', 'count']
            
            # 布局：左图右云
            c1, c2 = st.columns(2)
            with c1:
                st.altair_chart(alt.Chart(cnts).mark_bar().encode(
                    x='count', y=alt.Y('word', sort='-x'), color='count'
                ), use_container_width=True)
            with c2:
                # 历史词云
                freq_dict = dict(zip(cnts['word'], cnts['count']))
                wc_img = generate_wordcloud(freq_dict)
                if wc_img:
                    st.image(wc_img.to_array(), use_container_width=True)
        else:
            st.warning("该区间无数据")

# ================= Tab 3: 趋势分析 =================
with tab3:
    if not df_all.empty:
        st.write("### 📈 词频趋势")
        top_words = df_all['word'].value_counts().head(15).index.tolist()
        targets = st.multiselect("选择分析对象", top_words, default=top_words[:2])
        
        if targets:
            sub = df_all[df_all['word'].isin(targets)].copy()
            sub['min'] = sub['seconds'] // 60
            trend = sub.groupby(['word', 'min']).size().reset_index(name='count')
            
            line_c = alt.Chart(trend).mark_line(point=True).encode(
                x=alt.X('min', title='时间 (分)'), 
                y='count', 
                color='word',
                tooltip=['min', 'word', 'count']
            ).interactive()
            st.altair_chart(line_c, use_container_width=True)

# ================= Tab 4: 爬虫 (B站) =================
with tab4:
    st.markdown("### 🕷️ 视频弹幕数据采集")
    st.info("说明：目前完美支持 **Bilibili** 视频。输入视频BV号或链接，爬虫将抓取弹幕并转化为系统标准格式，覆盖现有数据文件。")
    
    col_crawl1, col_crawl2 = st.columns([3, 1])
    with col_crawl1:
        video_input = st.text_input("输入视频链接或BV号 (例如: BV1fK4y1t7Hj)", value="")
    with col_crawl2:
        st.write("") 
        st.write("") 
        start_crawl = st.button("开始抓取 & 覆盖数据")
    
    if start_crawl and video_input:
        # 提取BV号
        bv_match = re.search(r'(BV\w+)', video_input)
        if bv_match:
            bvid = bv_match.group(1)
            with st.spinner(f"正在连接 Bilibili API 抓取 {bvid} ..."):
                success, msg = crawler.fetch_bilibili_danmaku(bvid, DATA_FILE_PATH)
                if success:
                    st.success(f"{msg} 数据已保存至 {DATA_FILE_PATH}")
                    st.balloons()
                    st.markdown("**现在你可以切换到 Tab 1、2、3 对新数据进行分析了！**")
                else:
                    st.error(msg)
        else:
            st.warning("未能识别有效的BV号，请输入如 'BV1xx...' 格式")