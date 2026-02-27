import streamlit as st
import math
import random
import json
import re
import time
from openai import OpenAI

# --- 页面配置 ---
st.set_page_config(page_title="AI 分数披萨店 3.0", layout="wide", page_icon="🍕")

# --- 自定义精美样式 (CSS) ---
st.markdown("""
    <style>
    /* 暖色调波点背景，营造餐厅氛围 */
    .stApp { 
        background-color: #fffcf5;
        background-image: radial-gradient(#ffe0b2 2px, transparent 2px);
        background-size: 30px 30px;
    }
    
    /* 居中的披萨展示区与餐盘效果 */
    .pizza-container {
        background: radial-gradient(circle, #ffffff 0%, #f8f9fa 100%);
        padding: 30px; 
        border-radius: 50px;
        box-shadow: 0 15px 35px rgba(0,0,0,0.1), inset 0 0 0 8px #f1f3f5;
        text-align: center;
        margin: 10px auto;
        position: relative;
    }
    
    /* 对话气泡样式升级 */
    .customer-bubble {
        background: #ffffff; 
        border-radius: 25px; 
        padding: 25px 30px; 
        position: relative;
        border: 3px solid #ff9800; 
        box-shadow: 0 10px 25px rgba(255, 152, 0, 0.15);
        margin-bottom: 40px; 
        font-size: 1.25rem; 
        line-height: 1.6;
        color: #333;
    }
    /* 气泡的小尾巴 */
    .customer-bubble::after {
        content: '';
        position: absolute;
        bottom: -20px;
        left: 50px;
        border-width: 20px 20px 0 0;
        border-style: solid;
        border-color: #ff9800 transparent transparent transparent;
    }
    /* 气泡内层修饰尾巴 */
    .customer-bubble::before {
        content: '';
        position: absolute;
        bottom: -15px;
        left: 52px;
        border-width: 16px 16px 0 0;
        border-style: solid;
        border-color: #ffffff transparent transparent transparent;
        z-index: 1;
    }
    
    /* 高亮强调文字 */
    .highlight { 
        color: #e65100; 
        font-weight: 800; 
        font-size: 1.6rem; 
        background: #ffe0b2;
        padding: 2px 10px;
        border-radius: 8px;
    }
    
    /* 侧边栏美化 */
    section[data-testid="stSidebar"] {
        background-color: #fafafa;
        border-right: 2px solid #eee;
    }
    </style>
""", unsafe_allow_html=True)

# --- AI 核心交互逻辑 ---
api_key = st.secrets.get("DOUBAO_API_KEY", "")
client = OpenAI(
    api_key=api_key,
    base_url="https://ark.cn-beijing.volces.com/api/v3",
)

def call_ai(prompt, system_instruction):
    if not api_key:
        return "⚠️ [演示模式] AI 评价不可用，请配置 API Key。"
    try:
        response = client.chat.completions.create(
            model="ep-20260203141749-992fx",
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"AI 忙碌中: {e}"

# --- 披萨口味配置 (升级为多层/双配料结构) ---
PIZZA_TYPES = {
    "经典腊肠 (Pepperoni)": {
        "base": "#ffcc33", "crust": "#c4712b", 
        "topping1_color": "#e44d26", "topping1_shape": "circle", "topping1_size": 16,
        "topping2_color": "#c0392b", "topping2_shape": "small_dot", "topping2_size": 3
    },
    "田园蔬菜 (Veggie)": {
        "base": "#f4e09b", "crust": "#a0522d", 
        "topping1_color": "#2ecc71", "topping1_shape": "rect", "topping1_size": 15,  # 青椒
        "topping2_color": "#2c3e50", "topping2_shape": "circle", "topping2_size": 6  # 黑橄榄
    },
    "夏威夷 (Hawaiian)": {
        "base": "#ffd700", "crust": "#d35400", 
        "topping1_color": "#f1c40f", "topping1_shape": "triangle", "topping1_size": 14, # 菠萝
        "topping2_color": "#ff7979", "topping2_shape": "rect", "topping2_size": 12      # 火腿
    },
    "黑松露 (Truffle)": {
        "base": "#e8e4d9", "crust": "#555555", 
        "topping1_color": "#333333", "topping1_shape": "blob", "topping1_size": 12,    # 黑松露块
        "topping2_color": "#f5f6fa", "topping2_shape": "ellipse", "topping2_size": 8   # 蘑菇片
    }
}

# --- 数学逻辑引擎 (Python 原生) ---
def generate_fraction_problem():
    """本地生成数学问题，保证乘积 <= 32 且有趣"""
    den1 = random.choice([2, 3, 4, 5])
    den2 = random.choice([2, 3, 4, 5, 6, 8])
    while den1 * den2 > 32 or den1 * den2 < 4:
        den1 = random.choice([2, 3, 4, 5])
        den2 = random.choice([2, 3, 4, 5, 6, 8])
    
    target_val = 1 / (den1 * den2)
    problem_text = f"你好！我要一份 <span style='color:#e65100; font-weight:bold; font-size:1.4rem;'>{den1}分之1</span> 的 <span style='color:#e65100; font-weight:bold; font-size:1.4rem;'>{den2}分之1</span> 那么大的披萨！"
    return problem_text, target_val

# --- 动态图形引擎 (SVG) 几何排列升级 ---
def render_pizza_svg(total, selected, pizza_style):
    size = 420
    c = size / 2
    r = 160
    style = PIZZA_TYPES[pizza_style]
    
    svg = f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" style="filter: drop-shadow(0px 15px 20px rgba(0,0,0,0.15));">'
    
    # 底部餐盘
    svg += f'<circle cx="{c}" cy="{c}" r="{r+40}" fill="#ffffff" stroke="#e0e0e0" stroke-width="2" />'
    svg += f'<circle cx="{c}" cy="{c}" r="{r+30}" fill="none" stroke="#f4f4f4" stroke-width="4" />'
    
    # 披萨饼底与芝士
    svg += f'<circle cx="{c}" cy="{c}" r="{r+12}" fill="{style["crust"]}" />'
    svg += f'<circle cx="{c}" cy="{c}" r="{r}" fill="{style["base"]}" />'
    
    # 均匀的配料分布坐标 (相对半径的比例, 角度)
    # 中心1个，内圈5个，外圈10个，完美避开重叠
    distribution = [
        (0.0, 0), 
        (0.35, 36), (0.35, 108), (0.35, 180), (0.35, 252), (0.35, 324),
        (0.70, 0), (0.70, 36), (0.70, 72), (0.70, 108), (0.70, 144), 
        (0.70, 180), (0.70, 216), (0.70, 252), (0.70, 288), (0.70, 324)
    ]
    
    # 绘制配料
    def draw_topping(shape, color, size, sx, sy, rotation=0):
        if shape == "circle":
            return f'<circle cx="{sx}" cy="{sy}" r="{size}" fill="{color}" opacity="0.9" />'
        elif shape == "rect":
            return f'<rect x="{sx-size}" y="{sy-size}" width="{size*2}" height="{size*2}" rx="4" fill="{color}" transform="rotate({rotation}, {sx}, {sy})" opacity="0.85" />'
        elif shape == "triangle":
            return f'<path d="M{sx},{sy-size} L{sx+size},{sy+size*0.5} L{sx-size},{sy+size*0.5} Z" fill="{color}" transform="rotate({rotation}, {sx}, {sy})" />'
        elif shape == "ellipse":
            return f'<ellipse cx="{sx}" cy="{sy}" rx="{size}" ry="{size*0.7}" fill="{color}" transform="rotate({rotation}, {sx}, {sy})" />'
        elif shape == "small_dot":
            return f'<circle cx="{sx}" cy="{sy}" r="{size}" fill="{color}" />'
        elif shape == "blob":
            # 简单的不规则多边形模拟松露块
            return f'<path d="M{sx},{sy-size} Q{sx+size},{sy-size} {sx+size},{sy} Q{sx+size},{sy+size} {sx},{sy+size} Q{sx-size},{sy+size} {sx-size},{sy} Q{sx-size},{sy-size} {sx},{sy-size} Z" fill="{color}" transform="rotate({rotation}, {sx}, {sy})" />'
        return ""

    # 使用固定的伪随机确保每次旋转角度不同，但位置固定
    for i, (dist_ratio, angle) in enumerate(distribution):
        rad = math.radians(angle)
        sx = c + (r * dist_ratio) * math.cos(rad)
        sy = c + (r * dist_ratio) * math.sin(rad)
        
        # 为了更自然，给固定位置加一点点微小的随机偏移(极小，不会跑偏)
        offset_x = math.sin(i * 13) * 5
        offset_y = math.cos(i * 17) * 5
        fx = sx + offset_x
        fy = sy + offset_y
        
        rot1 = (i * 47) % 360
        rot2 = (i * 73) % 360
        
        # 交替画两种配料，使画面更丰富
        if i % 2 == 0:
            svg += draw_topping(style["topping1_shape"], style["topping1_color"], style["topping1_size"], fx, fy, rot1)
            # 腊肠特例：腊肠上加点小斑点
            if pizza_style == "经典腊肠 (Pepperoni)":
                svg += draw_topping("small_dot", style["topping2_color"], style["topping2_size"], fx-4, fy-4)
                svg += draw_topping("small_dot", style["topping2_color"], style["topping2_size"], fx+5, fy+2)
        else:
            svg += draw_topping(style["topping2_shape"], style["topping2_color"], style["topping2_size"], fx, fy, rot2)

    # 切分虚线
    if total > 1:
        for i in range(total):
            angle = i * (360 / total) - 90
            rad = math.radians(angle)
            x_edge = c + r * math.cos(rad)
            y_edge = c + r * math.sin(rad)
            svg += f'<line x1="{c}" y1="{c}" x2="{x_edge}" y2="{y_edge}" stroke="rgba(0,0,0,0.15)" stroke-width="2.5" stroke-dasharray="8,4" />'

    # 高亮选中部分 (披萨被拿走的效果或高亮)
    if selected > 0:
        if selected == total:
            svg += f'<circle cx="{c}" cy="{c}" r="{r+2}" fill="rgba(255, 255, 255, 0.4)" stroke="#fff" stroke-width="4" />'
        else:
            angle_step = 360 / total
            start_angle = -90
            end_angle = start_angle + (selected * angle_step)
            
            s_x = c + (r+2) * math.cos(math.radians(start_angle))
            s_y = c + (r+2) * math.sin(math.radians(start_angle))
            e_x = c + (r+2) * math.cos(math.radians(end_angle))
            e_y = c + (r+2) * math.sin(math.radians(end_angle))
            
            large_arc = "1" if (selected * angle_step) > 180 else "0"
            path = f"M {c} {c} L {s_x} {s_y} A {r+2} {r+2} 0 {large_arc} 1 {e_x} {e_y} Z"
            svg += f'<path d="{path}" fill="rgba(255, 255, 255, 0.55)" stroke="#ffffff" stroke-width="4" style="filter: drop-shadow(0 0 8px rgba(255,255,255,0.8));"/>'

    svg += '</svg>'
    return svg

# --- 初始化状态 ---
if 'pizza_game' not in st.session_state:
    p_text, p_val = generate_fraction_problem()
    st.session_state.pizza_game = {
        'target_val': p_val,
        'order_text': p_text,
        'feedback': "",
        'score': 0,
        'is_cutting': False
    }

# --- 侧边栏：交互工具 ---
st.sidebar.markdown("## 👨‍🍳 厨师操作台")
st.sidebar.caption("在这里制作让顾客满意的披萨吧！")

# 功能 1：切换披萨种类
selected_pizza = st.sidebar.selectbox("1. 请选择顾客想要的披萨种类", list(PIZZA_TYPES.keys()))

st.sidebar.divider()

# 分数控制
st.sidebar.markdown("#### 📐 切割与分发")
total_slices = st.sidebar.slider("第一步：平均切成几份？(分母)", 1, 32, 6)
select_slices = st.sidebar.slider("第二步：拿起其中的几块？(分子)", 0, total_slices, 1)

current_fraction = select_slices / total_slices if total_slices > 0 else 0

# --- 主界面 ---
col_title, col_score = st.columns([3, 1])
with col_title:
    st.title("🍕 AI 数学披萨店 3.0")
with col_score:
    st.metric("🏅 你的披萨大师积分", f"{st.session_state.pizza_game['score']} XP")

st.markdown("<br>", unsafe_allow_html=True)

col_main, col_side = st.columns([1.6, 1])

with col_main:
    # 顾客气泡
    st.markdown(f'''
        <div class="customer-bubble">
            <div style="font-weight:bold; color:#f39c12; margin-bottom:8px;">👧 饥饿的小顾客：</div>
            {st.session_state.pizza_game["order_text"]}
        </div>
    ''', unsafe_allow_html=True)

    # 披萨容器
    st.markdown('<div class="pizza-container">', unsafe_allow_html=True)
    st.write(render_pizza_svg(total_slices, select_slices, selected_pizza), unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"你当前为顾客准备的份量： <span class='highlight'>{select_slices} / {total_slices}</span>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col_side:
    st.markdown("### 🛎️ 前台提交区")
    st.info("💡 提示：算一算顾客要的分数，然后在左侧操作台将披萨切出正确的大小！")
    
    # 功能 2：切披萨动作动作
    if st.button("🚀 咔嚓！打包送出", use_container_width=True, type="primary"):
        st.session_state.pizza_game['is_cutting'] = True
        
        # 模拟切披萨动作
        progress_bar = st.progress(0)
        status_text = st.empty()
        for i in range(101):
            time.sleep(0.01)
            progress_bar.progress(i)
            if i < 30: status_text.markdown("**🔪 正在寻找最锋利的切刀...**")
            elif i < 70: status_text.markdown("**🍕 咔嚓咔嚓... 正在沿着虚线精准切分...**")
            else: status_text.markdown("**📦 放入精美的披萨包装盒...**")
        
        status_text.empty()
        progress_bar.empty()

        # 判断结果
        target = st.session_state.pizza_game['target_val']
        diff = abs(current_fraction - target)
        
        if diff < 0.01:
            st.success("✅ 完美！切得一点不差！顾客非常满意！")
            st.balloons()
            st.session_state.pizza_game['score'] += 20
            result_status = "完全正确，非常精准"
        else:
            st.error(f"❌ 哦不，计算有误！你要的是 {target:.3f}，但切了 {current_fraction:.3f}")
            result_status = "切错了，分量不对"

        # AI 点评
        with st.spinner("🤖 AI 顾客正在品尝并写点评..."):
            sys_inst = "你是一个挑剔但非常有趣的吃货美食家。根据玩家切的披萨分量是否准确给出评价。语气要幽默，并给出一个关于这个数学分数的冷知识。"
            clean_order_text = re.sub(r'<[^>]+>', '', st.session_state.pizza_game['order_text']) # 去除 HTML 标签给 AI
            prompt = f"任务：{clean_order_text}。玩家实际切了 {select_slices}/{total_slices}。判定：{result_status}。请以此写一段简短的互动评价。"
            st.session_state.pizza_game['feedback'] = call_ai(prompt, sys_inst)

    # 显示反馈
    if st.session_state.pizza_game['feedback']:
        st.success(st.session_state.pizza_game['feedback'])

    st.divider()

    # 功能 3：下一位顾客
    if st.button("🔔 迎接下一位顾客", use_container_width=True):
        new_text, new_target = generate_fraction_problem()
        st.session_state.pizza_game['order_text'] = new_text
        st.session_state.pizza_game['target_val'] = new_target
        st.session_state.pizza_game['feedback'] = ""
        st.rerun()

st.markdown("---")
st.caption("✨ 3.0 版本更新：更美观的 UI 设计 | 同心圆配料布局算法 | 双重视觉配料方案")