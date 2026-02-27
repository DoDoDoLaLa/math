import streamlit as st
import math
import random
import json
import re
import time
from openai import OpenAI

# --- 页面配置 ---
st.set_page_config(page_title="AI 分数披萨店 2.0", layout="wide", page_icon="🍕")

# --- 自定义样式 (CSS) ---
st.markdown("""
    <style>
    .stApp { background: linear-gradient(135deg, #fffcf5 0%, #fff0d1 100%); }
    .pizza-container {
        background-color: #ffffff; padding: 20px; border-radius: 40px;
        box-shadow: 0 20px 50px rgba(0,0,0,0.08); text-align: center;
        border: 4px dashed #ffcc33; margin: 10px;
    }
    .customer-bubble {
        background: white; border-radius: 20px; padding: 25px; position: relative;
        border: 2px solid #ff9800; box-shadow: 8px 8px 0px #ff9800;
        margin-bottom: 30px; font-size: 1.2rem; line-height: 1.5;
    }
    .highlight { color: #e67e22; font-weight: bold; font-size: 1.5rem; }
    .pizza-selector { margin-bottom: 20px; }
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

# --- 披萨口味配置 ---
PIZZA_TYPES = {
    "经典腊肠 (Pepperoni)": {"base": "#ffcc33", "topping": "#e44d26", "crust": "#c4712b", "type": "circle"},
    "田园蔬菜 (Veggie)": {"base": "#f4e09b", "topping": "#2ecc71", "crust": "#a0522d", "type": "rect"},
    "夏威夷 (Hawaiian)": {"base": "#ffd700", "topping": "#f1c40f", "crust": "#d35400", "type": "pineapple"},
    "黑松露 (Truffle)": {"base": "#e0e0e0", "topping": "#2c3e50", "crust": "#555555", "type": "dots"}
}

# --- 数学逻辑引擎 (Python 原生) ---
def generate_fraction_problem():
    """本地生成数学问题，不再依赖 AI 生成数字"""
    # 随机生成两个分母，确保乘积 <= 32 且有趣
    den1 = random.choice([2, 3, 4, 5])
    den2 = random.choice([2, 3, 4, 5, 6, 8])
    while den1 * den2 > 32 or den1 * den2 < 4:
        den1 = random.choice([2, 3, 4, 5])
        den2 = random.choice([2, 3, 4, 5, 6, 8])
    
    target_val = 1 / (den1 * den2)
    problem_text = f"我要一份 **{den1}分之1 的 {den2}分之1** 那么大的披萨！"
    return problem_text, target_val

# --- 动态图形引擎 (SVG) ---
def render_pizza_svg(total, selected, pizza_style):
    size = 400
    c = size / 2
    r = 150
    style = PIZZA_TYPES[pizza_style]
    
    svg = f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" style="filter: drop-shadow(0px 10px 10px rgba(0,0,0,0.1));">'
    
    # 饼底
    svg += f'<circle cx="{c}" cy="{c}" r="{r+12}" fill="{style["crust"]}" />'
    svg += f'<circle cx="{c}" cy="{c}" r="{r}" fill="{style["base"]}" />'
    
    # 配料绘制
    random.seed(42) # 固定随机种子让配料位置不动
    for _ in range(12):
        angle = random.randint(0, 360)
        dist = random.randint(30, 120)
        rad = math.radians(angle)
        sx = c + dist * math.cos(rad)
        sy = c + dist * math.sin(rad)
        
        if style["type"] == "circle":
            svg += f'<circle cx="{sx}" cy="{sy}" r="15" fill="{style["topping"]}" opacity="0.9" />'
        elif style["type"] == "rect":
            svg += f'<rect x="{sx-10}" y="{sy-10}" width="20" height="20" rx="3" fill="{style["topping"]}" opacity="0.8" />'
        elif style["type"] == "pineapple":
            svg += f'<path d="M{sx},{sy-15} L{sx+10},{sy} L{sx},{sy+15} L{sx-10},{sy} Z" fill="{style["topping"]}" />'
        else:
            svg += f'<circle cx="{sx}" cy="{sy}" r="8" fill="{style["topping"]}" />'

    # 切分虚线
    if total > 1:
        for i in range(total):
            angle = i * (360 / total) - 90
            rad = math.radians(angle)
            x_edge = c + r * math.cos(rad)
            y_edge = c + r * math.sin(rad)
            svg += f'<line x1="{c}" y1="{c}" x2="{x_edge}" y2="{y_edge}" stroke="rgba(0,0,0,0.2)" stroke-width="2" stroke-dasharray="5,3" />'

    # 高亮选中部分
    if selected > 0:
        if selected == total:
            svg += f'<circle cx="{c}" cy="{c}" r="{r}" fill="rgba(255, 255, 255, 0.4)" stroke="white" stroke-width="3" />'
        else:
            angle_step = 360 / total
            start_angle = -90
            end_angle = start_angle + (selected * angle_step)
            
            s_x = c + r * math.cos(math.radians(start_angle))
            s_y = c + r * math.sin(math.radians(start_angle))
            e_x = c + r * math.cos(math.radians(end_angle))
            e_y = c + r * math.sin(math.radians(end_angle))
            
            large_arc = "1" if (selected * angle_step) > 180 else "0"
            path = f"M {c} {c} L {s_x} {s_y} A {r} {r} 0 {large_arc} 1 {e_x} {e_y} Z"
            svg += f'<path d="{path}" fill="rgba(255, 255, 255, 0.5)" stroke="#fff" stroke-width="4" />'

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
st.sidebar.title("👨‍🍳 厨师操作台")

# 功能 1：切换披萨种类
selected_pizza = st.sidebar.selectbox("1. 选择披萨种类", list(PIZZA_TYPES.keys()))

st.sidebar.divider()

# 分数控制
total_slices = st.sidebar.slider("2. 平均切成几份？(分母)", 1, 32, 8)
select_slices = st.sidebar.slider("3. 拿起几块？(分子)", 0, total_slices, 1)

current_fraction = select_slices / total_slices if total_slices > 0 else 0

# --- 主界面 ---
st.title("🍕 AI 数学披萨店 2.0")

col_main, col_side = st.columns([1.5, 1])

with col_main:
    # 顾客气泡
    st.markdown(f'''
        <div class="customer-bubble">
            <strong>👧 饥饿的小顾客：</strong><br>
            {st.session_state.pizza_game["order_text"]}
        </div>
    ''', unsafe_allow_html=True)

    # 披萨容器
    st.markdown('<div class="pizza-container">', unsafe_allow_html=True)
    st.write(render_pizza_svg(total_slices, select_slices, selected_pizza), unsafe_allow_html=True)
    st.markdown(f"你当前准备的：<span class='highlight'>{select_slices} / {total_slices}</span>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col_side:
    st.markdown("### 🛎️ 提交与评价")
    
    # 功能 2：切披萨动作动作
    if st.button("🚀 咔嚓！打包送出", use_container_width=True):
        st.session_state.pizza_game['is_cutting'] = True
        
        # 模拟切披萨动作
        progress_bar = st.progress(0)
        status_text = st.empty()
        for i in range(101):
            time.sleep(0.01)
            progress_bar.progress(i)
            if i < 30: status_text.text("🔪 正在寻找切刀...")
            elif i < 70: status_text.text("🍕 咔嚓咔嚓... 正在精准切分...")
            else: status_text.text("📦 放入包装盒...")
        
        status_text.empty()
        progress_bar.empty()

        # 判断结果
        target = st.session_state.pizza_game['target_val']
        diff = abs(current_fraction - target)
        
        if diff < 0.01:
            st.success("✅ 完美！切得一点不差！")
            st.balloons()
            st.session_state.pizza_game['score'] += 20
            result_status = "完全正确，非常精准"
        else:
            st.error(f"❌ 哦不，你要的是 {target:.3f}，但切了 {current_fraction:.3f}")
            result_status = "切错了，分量不对"

        # AI 点评 (仅负责对话和科普)
        with st.spinner("AI 顾客正在品尝并写点评..."):
            sys_inst = "你是一个挑剔但有趣的吃货评委。根据玩家切的披萨分量是否准确给出评价。语气要幽默，并给出一个关于这个数字或分数的冷知识。"
            prompt = f"任务：{st.session_state.pizza_game['order_text']}。玩家实际切了 {select_slices}/{total_slices}。判定：{result_status}。请以此写一段简短的互动评价。"
            st.session_state.pizza_game['feedback'] = call_ai(prompt, sys_inst)

    # 显示反馈
    if st.session_state.pizza_game['feedback']:
        st.info(st.session_state.pizza_game['feedback'])

    st.divider()

    # 功能 3：下一位顾客（Python 驱动数字）
    if st.button("👤 迎接下一位顾客", use_container_width=True):
        new_text, new_target = generate_fraction_problem()
        st.session_state.pizza_game['order_text'] = new_text
        st.session_state.pizza_game['target_val'] = new_target
        st.session_state.pizza_game['feedback'] = ""
        st.rerun()

    # 成就
    st.metric("🏅 披萨大师积分", f"{st.session_state.pizza_game['score']} XP")

st.markdown("---")
st.caption("注：分数逻辑由 Python 精准计算，点评由 AI 实时生成。")