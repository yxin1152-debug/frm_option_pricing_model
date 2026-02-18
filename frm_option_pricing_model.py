import streamlit as st
import pandas as pd
import numpy as np
from scipy.stats import norm
import io

# --- 页面配置 ---
st.set_page_config(page_title="FRM Option Pricing Pro", layout="wide")

# --- 样式美化 ---
st.markdown("""
    <style>
    .main-title { font-size: 36px; font-weight: bold; color: #1E3A8A; text-align: center; }
    .developer-tag { 
        font-size: 24px; font-weight: bold; color: #FF4B4B; 
        text-align: center; border: 2px solid #FF4B4B; 
        padding: 10px; border-radius: 10px; margin-bottom: 20px;
    }
    .stButton>button { width: 100%; border-radius: 5px; height: 3em; background-color: #1E3A8A; color: white; }
    </style>
    """, unsafe_allow_html=True)


# --- 核心逻辑：BSM 模型 ---
def bsm_calculator(S, K, T, r, sigma, option_type='Call'):
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    if option_type == 'Call':
        price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
        delta = norm.cdf(d1)
    else:
        price = K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
        delta = norm.cdf(d1) - 1
    return round(price, 4), round(delta, 4)


# --- 核心逻辑：二叉树模型 (CRR) ---
def binomial_tree(S, K, T, r, sigma, steps, option_type='Call', style='European'):
    dt = T / steps
    u = np.exp(sigma * np.sqrt(dt))
    d = 1 / u
    p = (np.exp(r * dt) - d) / (u - d)

    # 初始化末端价格
    prices = np.zeros(steps + 1)
    for i in range(steps + 1):
        prices[i] = S * (u ** (steps - i)) * (d ** i)

    # 初始化期权价值
    if option_type == 'Call':
        values = np.maximum(prices - K, 0)
    else:
        values = np.maximum(K - prices, 0)

    # 倒推
    for j in range(steps - 1, -1, -1):
        for i in range(j + 1):
            exercise_val = 0
            if option_type == 'Call':
                exercise_val = S * (u ** (j - i)) * (d ** i) - K
            else:
                exercise_val = K - S * (u ** (j - i)) * (d ** i)

            # 期望值
            continuation_val = np.exp(-r * dt) * (p * values[i] + (1 - p) * values[i + 1])

            if style == 'American':
                values[i] = max(exercise_val, continuation_val)
            else:
                values[i] = continuation_val

    return round(values[0], 4)


# --- 侧边栏与页眉 ---
st.markdown('<div class="developer-tag">DEVELOPER: YANG_XIN_PM</div>', unsafe_allow_html=True)
st.markdown('<div class="main-title">FRM 期权定价计算系统</div>', unsafe_allow_html=True)
st.divider()


# --- 模板生成功能 ---
def generate_template(model_type):
    if model_type == "BSM":
        df = pd.DataFrame(columns=['ID', 'S', 'K', 'T', 'r', 'sigma', 'option_type'])
        df.loc[0] = ['Example_1', 100, 105, 0.5, 0.03, 0.2, 'Call']
    else:
        df = pd.DataFrame(columns=['ID', 'S', 'K', 'T', 'r', 'sigma', 'steps', 'option_type', 'style'])
        df.loc[0] = ['Example_1', 100, 105, 0.5, 0.03, 0.2, 50, 'Put', 'American']

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Template')
    return output.getvalue()


# --- 侧边栏功能区 ---
with st.sidebar:
    st.header("📂 数据模板下载")
    st.download_button("下载 BSM 导入模板", generate_template("BSM"), "BSM_Template.xlsx")
    st.download_button("下载 二叉树 导入模板", generate_template("Binomial"), "Binomial_Template.xlsx")

    st.header("⚙️ 模式选择")
    mode = st.radio("计算模式", ["手动输入", "批量上传"])

# --- 主界面逻辑 ---
if mode == "手动输入":
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Black-Scholes-Merton")
        bsm_s = st.number_input("标的价格 (S)", value=100.0)
        bsm_k = st.number_input("执行价格 (K)", value=100.0)
        bsm_t = st.number_input("剩余期限 (T in years)", value=1.0)
        bsm_r = st.number_input("无风险利率 (r)", value=0.05)
        bsm_v = st.number_input("波动率 (sigma)", value=0.2)
        bsm_type = st.selectbox("期权类型", ["Call", "Put"], key="bsm_type")

        if st.button("计算 BSM"):
            price, delta = bsm_calculator(bsm_s, bsm_k, bsm_t, bsm_r, bsm_v, bsm_type)
            st.success(f"期权价格: {price} | Delta: {delta}")

    with col2:
        st.subheader("Binomial Trees (二叉树)")
        bt_s = st.number_input("标的价格 (S)", value=100.0, key="bt_s")
        bt_k = st.number_input("执行价格 (K)", value=100.0, key="bt_k")
        bt_t = st.number_input("剩余期限 (T)", value=1.0, key="bt_t")
        bt_r = st.number_input("无风险利率 (r)", value=0.05, key="bt_r")
        bt_v = st.number_input("波动率 (sigma)", value=0.2, key="bt_v")
        bt_steps = st.slider("步数 (Steps)", 10, 500, 100)
        bt_type = st.selectbox("期权类型", ["Call", "Put"], key="bt_type")
        bt_style = st.selectbox("行权方式", ["European", "American"], key="bt_style")

        if st.button("计算二叉树"):
            price = binomial_tree(bt_s, bt_k, bt_t, bt_r, bt_v, bt_steps, bt_type, bt_style)
            st.success(f"期权价格: {price}")

else:
    st.subheader("批量数据处理")
    uploaded_file = st.file_uploader("导入 .xls, .xlsx 或 .csv 文件", type=['xlsx', 'xls', 'csv'])

    if uploaded_file:
        if uploaded_file.name.endswith('.csv'):
            data = pd.read_csv(uploaded_file)
        else:
            data = pd.read_excel(uploaded_file)

        st.write("预览导入的数据：", data.head())

        model_choice = st.selectbox("请确认该数据的模型类型", ["BSM", "Binomial"])

        if st.button("开始批量计算"):
            results = data.copy()
            try:
                if model_choice == "BSM":
                    results[['Price', 'Delta']] = results.apply(
                        lambda x: bsm_calculator(x['S'], x['K'], x['T'], x['r'], x['sigma'], x['option_type']),
                        axis=1, result_type='expand')
                else:
                    results['Price'] = results.apply(
                        lambda x: binomial_tree(x['S'], x['K'], x['T'], x['r'], x['sigma'], int(x['steps']),
                                                x['option_type'], x['style']),
                        axis=1)

                st.dataframe(results)

                # 下载计算结果
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    results.to_excel(writer, index=False)
                st.download_button("💾 下载计算结果报告", output.getvalue(), "Pricing_Results.xlsx")

            except Exception as e:
                st.error(f"计算出错，请检查输入列名是否与模板一致。错误信息: {e}")