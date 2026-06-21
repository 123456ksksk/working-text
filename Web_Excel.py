import streamlit as st
import pandas as pd
from openai import OpenAI
import os
import base64

# --- 1. 页面基础配置 (必须放第一行) ---
st.set_page_config(page_title="AI 数据万能助手", page_icon="🚀", layout="centered")


# ==================== 2. 全屏背景美化模块 ====================
def set_background(image_file):
    try:
        with open(image_file, "rb") as f:
            encoded_string = base64.b64encode(f.read()).decode()

        # 注入 CSS 魔法
        custom_css = f"""
        <style>
        /* 设置全屏背景图 */
        .stApp {{
            background-image: url("data:image/jpeg;base64,{encoded_string}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
        }}
        /* 给中间的输入框区域加上高级的半透明白色背景（毛玻璃效果），防止文字看不清 */
        .main .block-container {{
            background-color: rgba(255, 255, 255, 0.85); /* 0.85是透明度，可调 */
            border-radius: 15px;
            padding: 3rem;
            box-shadow: 0 10px 20px rgba(0,0,0,0.2);
            margin-top: 2rem;
        }}
        /* 隐藏底部不需要的官方版权声明 */
        footer {{visibility: hidden;}}
        </style>
        """
        st.markdown(custom_css, unsafe_allow_html=True)
    except FileNotFoundError:
        # 如果没找到图片，也不会报错崩溃，只会悄悄提示一句
        pass


# 调用换背景功能（这里填你刚才保存的图片名字）
set_background("bg.jpg")


# ==================== 3. 登录认证模块 ====================
def check_password():
    if 'authenticated' not in st.session_state:
        st.session_state['authenticated'] = False

    if not st.session_state['authenticated']:
        st.title("🔒 欢迎来到 AI 数据万能助手")
        st.markdown("请先输入您的专属账号和密码进行身份验证。")

        username = st.text_input("👤 账号")
        password = st.text_input("🔑 密码", type="password")

        if st.button("登录系统"):
            if username == "123456luo" and password == "20040109luo@":
                st.session_state['authenticated'] = True
                st.rerun()
            else:
                st.error("❌ 账号或密码错误，请重新核对！")
        return False
    return True


# ==================== 4. 核心主程序模块 ====================
if check_password():

    # 配置 OpenAI 客户端
    client = OpenAI(api_key="sk-dadb8f1d0e0143258060e61bd9351369", base_url="https://api.deepseek.com/v1")

    st.title("🚀 AI 数据万能助手")
    st.markdown("---")

    with st.sidebar:
        st.image("https://img.zcool.cn/community/0164c95d045d65a801216b47c0b06b.png@1280w_1l_2o_100sh.png")
        st.info("💡 提示：如果不上传文件，AI将直接为你捏造数据。")
        st.markdown("---")
        if st.button("🚪 退出登录"):
            st.session_state['authenticated'] = False
            st.rerun()

    uploaded_file = st.file_uploader("📂 选择一个现有的 Excel/CSV (可选)", type=['xlsx', 'csv'])
    user_goal = st.text_area("✍️ 在此输入你的处理/生成需求:", height=150,
                             placeholder="例如：生成一份20人的员工花名册...")

    if st.button("🚀 开始全自动处理"):
        if not user_goal:
            st.warning("请先输入需求！")
        else:
            with st.spinner('🤖 AI 正在为你构思并执行数据魔法...'):
                try:
                    output_filename = "处理结果.xlsx"

                    if uploaded_file:
                        df = pd.read_excel(uploaded_file) if uploaded_file.name.endswith('.xlsx') else pd.read_csv(
                            uploaded_file)
                        prompt = f"分析表格列名: {list(df.columns)}。需求: {user_goal}。请严格只输出纯Python代码，不要任何文字解释。最后一步必须使用 df.to_excel('{output_filename}', index=False) 将最终结果保存！数据已读取为 df 变量。"
                    else:
                        prompt = f"需求: {user_goal}。请捏造一些合理的虚构数据，生成pandas DataFrame。请严格只输出纯Python代码，不要任何文字解释。最后一步必须使用 df.to_excel('{output_filename}', index=False) 将最终结果保存！"

                    response = client.chat.completions.create(model="deepseek-chat",
                                                              messages=[{"role": "user", "content": prompt}])
                    code = response.choices[0].message.content.replace("```python", "").replace("```", "").strip()

                    exec(code, {'pd': pd, 'df': df if uploaded_file else None})

                    if os.path.exists(output_filename):
                        st.success("✅ 处理完成！")
                        with open(output_filename, "rb") as f:
                            st.download_button("⬇️ 点击下载生成好的表格", f, file_name=output_filename)
                    else:
                        st.error("⚠️ AI 运行完毕，但未能成功保存文件，请精简需求后重试。")

                except Exception as e:
                    st.error(f"❌ 代码执行出错啦: {e}")