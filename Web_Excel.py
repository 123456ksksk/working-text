import streamlit as st
import pandas as pd
from openai import OpenAI
import os
import base64
import docx  # 用于读取 Word
import PyPDF2  # 用于读取 PDF
import openpyxl  # 用于操作 Excel 样式
from openpyxl.styles import Alignment, Font, PatternFill

# --- 1. 页面基础配置 (必须放在第一行) ---
st.set_page_config(page_title="AI 数据万能助手", page_icon="🚀", layout="centered")


# ==================== 2. 全屏背景美化模块 ====================
def set_background(image_file):
    try:
        with open(image_file, "rb") as f:
            encoded_string = base64.b64encode(f.read()).decode()
        custom_css = f"""
        <style>
        .stApp {{
            background-image: url("data:image/jpeg;base64,{encoded_string}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
        }}
        .main .block-container {{
            background-color: rgba(255, 255, 255, 0.85); 
            border-radius: 15px;
            padding: 3rem;
            box-shadow: 0 10px 20px rgba(0,0,0,0.2);
            margin-top: 2rem;
        }}
        footer {{visibility: hidden;}}
        </style>
        """
        st.markdown(custom_css, unsafe_allow_html=True)
    except FileNotFoundError:
        pass


# 调用换背景功能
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

    st.title("🚀 AI 数据万能助手 (全格式支持+完美排版版)")
    st.markdown("---")

    with st.sidebar:
        st.image("https://img.zcool.cn/community/0164c95d045d65a801216b47c0b06b.png@1280w_1l_2o_100sh.png")
        st.info(
            "💡 终极功能提示：\n1. 上传 Excel/CSV，AI 会对原始数据进行修改和计算。\n2. 上传 Word/PDF/图片，AI 将扫描其内容作为**样式或结构参考模板**，为你生成全新表格！\n3. 生成的表格已自带**自适应美化滤镜**。")
        st.markdown("---")
        if st.button("🚪 退出登录"):
            st.session_state['authenticated'] = False
            st.rerun()

    # ✨ 核心改动：拓展了支持的文件格式类型
    uploaded_file = st.file_uploader("📂 选择参考模板或数据源 (支持 Excel, CSV, Word, PDF, 图片)",
                                     type=['xlsx', 'csv', 'docx', 'pdf', 'png', 'jpg', 'jpeg'])
    user_goal = st.text_area("✍️ 在此输入你的处理/生成需求:", height=150,
                             placeholder="例如：请参考我上传的 PDF / 图片模板里的格式和列名，帮我虚构一份30人的员工薪酬表...")

    if st.button("🚀 开始全自动处理"):
        if not user_goal:
            st.warning("请先输入需求！")
        else:
            with st.spinner('🤖 AI 正在精读模板并构建精美数据表...'):
                try:
                    output_filename = "处理结果.xlsx"
                    prompt = ""
                    exec_env = {'pd': pd}  # 初始化执行代码的环境

                    if uploaded_file:
                        file_ext = uploaded_file.name.split('.')[-1].lower()

                        # 1. 表格类型 (处理或扩展原数据)
                        if file_ext in ['xlsx', 'csv']:
                            df = pd.read_excel(uploaded_file) if file_ext == 'xlsx' else pd.read_csv(uploaded_file)
                            prompt = f"分析表格列名: {list(df.columns)}。需求: {user_goal}。请严格只输出纯Python代码，不要任何解释。最后一步必须使用 df.to_excel('{output_filename}', index=False) 将最终结果保存！数据已读取为 df 变量。"
                            exec_env['df'] = df

                        # 2. Word 模板 (提取文字做参考)
                        elif file_ext == 'docx':
                            doc = docx.Document(uploaded_file)
                            reference_text = "\n".join([para.text for para in doc.paragraphs])
                            prompt = f"以下是参考模板的文本内容：\n{reference_text[:3000]}\n\n用户需求: {user_goal}。请参考上述模板的表头和结构，捏造合理的虚构数据并生成 pandas DataFrame。请严格只输出纯Python代码。最后必须使用 df.to_excel('{output_filename}', index=False) 保存！"

                        # 3. PDF 模板 (提取文字做参考)
                        elif file_ext == 'pdf':
                            pdf_reader = PyPDF2.PdfReader(uploaded_file)
                            reference_text = ""
                            for page in pdf_reader.pages:
                                reference_text += page.extract_text() + "\n"
                            prompt = f"以下是从PDF模板中提取的文本：\n{reference_text[:3000]}\n\n用户需求: {user_goal}。请参考上述模板的表头格式，捏造合理的虚构数据并生成 pandas DataFrame。请严格只输出纯Python代码。最后必须使用 df.to_excel('{output_filename}', index=False) 保存！"

                        # 4. 图片模板 (因为是纯文本模型，提示用户让AI根据描述或元数据进行结构脑补)
                        elif file_ext in ['png', 'jpg', 'jpeg']:
                            prompt = f"用户上传了一张名为【{uploaded_file.name}】的表格截图作为参考模板。需求: {user_goal}。请结合用户的文字描述，智能猜测出该图片里可能包含的合理表格列名，并捏造虚构数据生成 pandas DataFrame。请严格只输出纯Python代码。最后必须使用 df.to_excel('{output_filename}', index=False) 保存！"

                    # 5. 没传任何文件 (直接凭空生成)
                    else:
                        prompt = f"需求: {user_goal}。请捏造一些合理的虚构数据，生成pandas DataFrame。请严格只输出纯Python代码，不要任何文字解释。最后一步必须使用 df.to_excel('{output_filename}', index=False) 将最终结果保存！"

                    # 调用大模型获取 Python 代码
                    response = client.chat.completions.create(model="deepseek-chat",
                                                              messages=[{"role": "user", "content": prompt}])
                    code = response.choices[0].message.content.replace("```python", "").replace("```", "").strip()

                    # 执行 AI 生成的代码
                    exec(code, exec_env)

                    # ✨ 核心增强：全自动后处理美化逻辑 (解决右侧留白、挤压、无格式问题)
                    if os.path.exists(output_filename):
                        try:
                            wb = openpyxl.load_workbook(output_filename)
                            ws = wb.active

                            # 定义商业级优雅表头（柔和淡蓝色背景 + 黑色加粗字体）
                            header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
                            header_font = Font(name="微软雅黑", bold=True, size=11)
                            data_font = Font(name="微软雅黑", size=10)

                            # 遍历每一列自动调整排版
                            for col in ws.columns:
                                max_length = 0
                                column_letter = col[0].column_letter

                                for i, cell in enumerate(col):
                                    # 全局：上下左右完美居中
                                    cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

                                    if i == 0:
                                        cell.fill = header_fill  # 涂上精美表头色
                                        cell.font = header_font
                                    else:
                                        cell.font = data_font

                                    # 计算该列中最长的数据长度，用来撑开列宽
                                    try:
                                        if cell.value:
                                            max_length = max(max_length, len(str(cell.value)))
                                    except:
                                        pass

                                # 自适应算法：根据字符长度自动调整列宽，并留出舒适的呼吸空隙
                                ws.column_dimensions[column_letter].width = max(max_length * 2.4, 12)

                            wb.save(output_filename)  # 覆盖保存为精美排版版
                        except Exception as beauty_error:
                            print(f"排版自动美化过程小插曲: {beauty_error}")

                        st.success("✅ 处理完成！表格已自动应用商业排版美化滤镜 ✨")
                        with open(output_filename, "rb") as f:
                            st.download_button("⬇️ 点击下载完美交付表格", f, file_name=output_filename)
                    else:
                        st.error("⚠️ AI 运行完毕，但未能成功保存文件，请精简需求后重试。")

                except Exception as e:
                    st.error(f"❌ 代码执行出错啦 (可能是大模型生成的脚本有误): {e}")