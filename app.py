import streamlit as st
import math
import random
import json
import re
import time
from openai import OpenAI

# --- 页面配置：设置标题、图标和布局 ---
st.set_page_config(page_title="AI 分数披萨店", layout="wide", page_icon="🍕")

# --- 自定义样式 (CSS) ---
st.markdown("""
    <style>
    .stApp { background: linear-gradient(135deg, #fffcf5 0%, #fff0d1 100%); }
    .pizza-container {
        background-color: #ffffff; padding: 40px; border-radius: 40px;
        box-shadow: 0 20px 50px rgba(0,0,0,0.08); text-align: center;
        border: 4px dashed #ffcc33; margin: 10px;
    }
    .customer-bubble {
        background: white; border-radius: 20px; padding: 25px; position: relative;
        border: 2px solid #ff9800; box-shadow: 8px 8px 0px #ff9800;
        margin-bottom: 30px; font-size: 1.4rem; line-height: 1.5;
    }
    section[data-testid="stSidebar"] { background-color: #f8f9fa; border-right: 1px solid #ddd; }
    .highlight { color: #e67e22; font-weight: bold; }
    </style>
""", unsafe_allow_html=True)

# --- AI 核心交互逻辑 (使用火山引擎/豆包 API) ---
# 从 Streamlit Secrets 中安全读取 API Key
api_key = st.secrets.get("DOUBAO_API_KEY", "")

# 初始化 OpenAI 客户端，指向火山引擎
client = OpenAI(
    api_key=api_key,
    base_url="https://ark.cn-beijing.volces.com/api/v3",
)

def call_ai(prompt, system_instruction):
    """访问豆包模型接口"""
    if not api_key:
        st.error("⚠️ 未检测到 API Key，请在 .streamlit/secrets.toml 中配置 DOUBAO_API_KEY")
        return None
        
    try:
        response = client.chat.completions.create(
            model="ep-20260203141749-992fx", # 使用你指定的模型端点
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7 # 给AI一点创造力
        )
        return response.choices[0].message.content
    except Exception as e:
        st.error(f"AI 调用出错: {e}")
        return None

def get_new_order():
    """让 AI 随机想一个有趣的分数点餐需求，并返回文本和目标小数 (修复了脱节Bug)"""
    sys = """你是一个在披萨店点餐的可爱小学生。你需要通过'分数之分数'的方式点餐（例如：我要1/2的1/4）。
    请务必严格返回 JSON 格式数据，不要包含其他多余字符。
    格式要求：{"text": "带有情绪和情景的点餐话术，包含分数之分数", "value": 最终计算出的小数结果}"""
    
    prompt = "请给我一个点餐需求。保证分母的乘积不超过32。"
    
    res_text = call_ai(prompt, sys)
    if res_text:
        try:
            # 使用正则提取 JSON 内容，防止 AI 加上 Markdown 代码块
            match = re.search(r'\{.*\}', res_text, re.DOTALL)
            if match:
                data = json.loads(match.group(0))
                return data["text"], float(data["value"])
        except json.JSONDecodeError:
            pass
            
    # 默认值兜底
    return "嘿！我要 1/2 的 1/4 那么大的披萨，别切错啦！", 0.125

def get_feedback(user_val, target_val):
    """AI 对切分结果的智能点评"""
    sys = "你是一个吃货评委。根据玩家切的披萨分量是否准确给出评价。语气要幽默，并给出一个关于这个分数的冷知识。"
    status = "非常精准" if abs(user_val - target_val) < 0.02 else "切得不太对"
    prompt = f"目标是 {target_val}，玩家切了 {user_val}。结果是 {status}。请评价并科普。"
    return call_ai(prompt, sys)

# --- 动态图形引擎 (SVG)：核心数学可视化 ---
def render_pizza_svg(total, selected):
    """动态生成 SVG 披萨图形 (修复了全选Bug)"""
    size = 400
    c = size / 2
    r = 150
    
    svg = f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" style="filter: drop-shadow(0px 15px 15px rgba(0,0,0,0.15));">'
    
    # 披萨底和芝士
    svg += f'<circle cx="{c}" cy="{c}" r="{r+10}" fill="#c4712b" />'
    svg += f'<circle cx="{c}" cy="{c}" r="{r}" fill="#ffcc33" />'
    
    # 腊肠片
    for i in range(8):
        angle = i * 45 + 20
        rad = math.radians(angle)
        sx = c + (r * 0.65) * math.cos(rad)
        sy = c + (r * 0.65) * math.sin(rad)
        svg += f'<circle cx="{sx}" cy="{sy}" r="18" fill="#e44d26" opacity="0.9" />'

    # 切分虚线
    if total > 1:
        for i in range(total):
            angle = i * (360 / total) - 90
            rad = math.radians(angle)
            x_edge = c + r * math.cos(rad)
            y_edge = c + r * math.sin(rad)
            svg += f'<line x1="{c}" y1="{c}" x2="{x_edge}" y2="{y_edge}" stroke="#a0522d" stroke-width="2" stroke-dasharray="5,3" />'

    # 选中的高亮部分 (修复全选时不显示的Bug)
    if selected > 0:
        if selected == total:
            # 全选时直接画一个半透明圆
            svg += f'<circle cx="{c}" cy="{c}" r="{r}" fill="rgba(255, 255, 255, 0.45)" stroke="white" stroke-width="3" />'
        else:
            angle_step = 360 / total
            start_angle = -90
            end_angle = start_angle + (selected * angle_step)
            
            def polar_to_cart(cx, cy, radius, deg):
                rad = math.radians(deg)
                return cx + radius * math.cos(rad), cy + radius * math.sin(rad)

            s_x, s_y = polar_to_cart(c, c, r, start_angle)
            e_x, e_y = polar_to_cart(c, c, r, end_angle)
            
            large_arc = "1" if (selected * angle_step) > 180 else "0"
            path = f"M {c} {c} L {s_x} {s_y} A {r} {r} 0 {large_arc} 1 {e_x} {e_y} Z"
            svg += f'<path d="{path}" fill="rgba(255, 255, 255, 0.45)" stroke="white" stroke-width="3" />'

    svg += '</svg>'
    return svg

# --- 游戏初始化 ---
if 'pizza_game' not in st.session_state:
    st.session_state.pizza_game = {
        'target_val': 0.125, 
        'order_text': "嘿！能给我切 1/2 的 1/4 那么大的披萨吗？我想带回家给妈妈吃！",
        'feedback': "",
        'score': 0
    }

# --- 侧边栏：交互控件 ---
st.sidebar.markdown("### 🛠️ 厨师工具栏")
total_slices = st.sidebar.slider("1. 将披萨平均分成几份？", 1, 32, 8, help="这代表分母")
select_slices = st.sidebar.slider("2. 选取其中的几份？", 0, total_slices, 1, help="这代表分子")

current_fraction = select_slices / total_slices if total_slices > 0 else 0

# --- 主界面布局 ---
st.title("🍕 AI 数学披萨店")
st.write("这是一个融合了 **分数概念**、**动态可视化** 与 **AI 交互** 的智能学习平台。")

left_col, right_col = st.columns([1.3, 1])

with left_col:
    # 顾客要求展示
    st.markdown(f'''
        <div class="customer-bubble">
            <strong>👧 顾客：</strong><br>
            {st.session_state.pizza_game["order_text"]}
        </div>
    ''', unsafe_allow_html=True)
    
    # 核心可视化卡片
    st.markdown('<div class="pizza-container">', unsafe_allow_html=True)
    st.write(render_pizza_svg(total_slices, select_slices), unsafe_allow_html=True)
    st.markdown(f"### 当前进度：<span class='highlight'>{select_slices} / {total_slices}</span>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with right_col:
    st.markdown("### 🛎️ 提交窗口")
    
    if st.button("🚀 打包送出！", use_container_width=True):
        error_margin = abs(current_fraction - st.session_state.pizza_game['target_val'])
        
        if error_margin < 0.02:
            st.success("🎉 太精准了！你真是个天才数学厨师！")
            st.balloons()
            st.session_state.pizza_game['score'] += 20
        else:
            st.warning("⚠️ 哎呀，顾客觉得分量不太对哦，再试一试？")
            
        with st.spinner("AI 顾客正在评价你的手艺..."):
            fb = get_feedback(current_fraction, st.session_state.pizza_game['target_val'])
            if fb:
                st.session_state.pizza_game['feedback'] = fb

    if st.session_state.pizza_game['feedback']:
        st.info(st.session_state.pizza_game['feedback'])

    st.divider()
    
    if st.button("👤 迎接下一位顾客", use_container_width=True):
        with st.spinner("新顾客正在赶来..."):
            new_text, new_target = get_new_order()
            st.session_state.pizza_game['order_text'] = new_text
            st.session_state.pizza_game['target_val'] = new_target
            st.session_state.pizza_game['feedback'] = ""
            st.rerun()

    # 展示成就
    st.metric("🏅 店铺信誉积分", f"{st.session_state.pizza_game['score']} 分")