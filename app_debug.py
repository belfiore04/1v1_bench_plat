import streamlit as st
import requests
import json

# ================= 配置区 =================
DIFY_API_KEY = "app-G7ZSYvDKZGKzCvpIIWYXfWh8" 
BASE_URL = "http://101.126.136.69:8091/v1" 
# =========================================

st.set_page_config(
    page_title="AI 角色评估 (扁平化输出)",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 辅助函数：Dify 输出解析 ---
def parse_dify_output_list(raw_input_data):
    """
    Parses Dify workflow's raw output, handling various formats, specifically designed
    to process a list where each item is a JSON string representing an evaluation.
    """
    final_data_list = []
    
    if isinstance(raw_input_data, list):
        for item_str in raw_input_data:
            if isinstance(item_str, str):
                try:
                    final_data_list.append(json.loads(item_str))
                except json.JSONDecodeError as e:
                    st.warning(f"跳过无法解析的内部JSON字符串（格式错误）: {item_str[:100]}... 错误: {e}")
            elif isinstance(item_str, dict): # In case some items are already parsed dicts
                final_data_list.append(item_str)
            else:
                st.warning(f"跳过非字符串或非字典类型的项（内部项）: {item_str}")
    else:
        st.error(f"Dify 工作流输出的'output'字段类型非预期: {type(raw_input_data)}. 期望是一个列表。")
            
    return final_data_list

# 定义通用显示键的顺序
COMMON_DISPLAY_KEYS = [
    "question", "character_answer", "dimension", 
    "ai_score", "ai_score_is_true", "need_human_review"
]

# --- 辅助函数：展示所有字段 ---
def display_all_item_fields(item_data, exclude_keys=None):
    if exclude_keys is None:
        exclude_keys = set()
    
    # 首先显示通用字段，确保顺序和格式一致
    for key in COMMON_DISPLAY_KEYS:
        if key in item_data and key not in exclude_keys:
            value = item_data[key]
            if key == "character_answer":
                # 修正：将 replace 操作的结果先赋值给变量
                formatted_answer = str(value).replace('\n', '<br>')
                st.markdown(f"**角色回答**: \n> {formatted_answer}")
            elif key == "need_human_review":
                st.markdown(f"**需要人工复核**: {'是' if value else '否'}")
            elif key == "ai_score_is_true":
                st.markdown(f"**AI 判定正确**: {'是' if value else '否'}")
            else:
                st.markdown(f"**{key.replace('_', ' ').title()}**: {value}")
            exclude_keys.add(key) # 标记为已显示

    # 然后显示所有其他字段
    for key, value in item_data.items():
        if key not in exclude_keys:
            # 尝试美化键名显示
            display_key = key.replace('_', ' ').title() 
            st.markdown(f"**{display_key}**: {value}")

# --- 辅助函数：展示评估结果 ---
def display_evaluation_results(data_list):
    st.subheader("📊 整体评估明细")
    total_score = 0
    total_count = 0
    for item in data_list:
        score = float(item.get('ai_score', 0))
        total_score += score
        total_count += 1
    
    avg_score = total_score / total_count if total_count > 0 else 0
    st.markdown(f"**综合平均得分**: **{avg_score:.1f} / 4** (注：单题满分为4分)")

    if not data_list:
        st.info("没有评估数据。")
        return

    for i, item in enumerate(data_list):
        # 使用 expander 展示每个项目的详细信息
        with st.expander(f"题目 #{i+1}: {item.get('question', '未知题目')[:50]}...", expanded=False):
            display_all_item_fields(item) # 调用辅助函数展示所有字段

# --- 初始化 Session State ---
if 'workflow_result_data' not in st.session_state:
    st.session_state.workflow_result_data = [] # 直接存储解析后的列表

st.title("🎭 AI 角色扮演自动化评估平台")

# ================= API 调用模式 (默认模式) =================
with st.container():
    col_input, col_action = st.columns([3, 1])
    with col_input:
        character_profile = st.text_area("📝 角色设定", height=150, value="姓名：李云龙\n身份：团长\n性格：粗鲁但有谋略，讲义气。")
    with col_action:
        st.write("") 
        st.write("") 
        btn_start = st.button("🚀 调用 API 开始评估", type="primary", use_container_width=True)

if btn_start:
    if not character_profile.strip():
        st.warning("请先输入角色设定！")
    else:
        with st.spinner("AI 正在工作中..."):
            try:
                headers = {
                    "Authorization": f"Bearer {DIFY_API_KEY}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "inputs": {"character_profile": character_profile},
                    "response_mode": "blocking",
                    "user": "debug-user"
                }
                
                response = requests.post(f"{BASE_URL}/workflows/run", headers=headers, json=payload)
                response.raise_for_status() # 确保 HTTP 错误被捕获
                res_json = response.json()
                
                if res_json.get('data', {}).get('status') == 'succeeded':
                    outputs = res_json.get('data', {}).get('outputs', {})
                    # Dify的 'output' 字段直接返回一个 JSON 字符串列表
                    raw_workflow_output = outputs.get('output', []) 
                    
                    # 使用新的解析函数
                    data_list = parse_dify_output_list(raw_workflow_output)
                    
                    if isinstance(data_list, list) and len(data_list) > 0:
                        st.session_state.workflow_result_data = data_list # 存储解析后的数据列表
                        st.success("✅ 执行成功！")
                    else:
                        st.error("解析结果不是有效的列表或为空。")
                else:
                    st.error(f"工作流失败: {res_json}")
            except Exception as e:
                st.error(f"错误: {e}")

# ================= 公共结果展示区 =================
if st.session_state.workflow_result_data: # 检查是否有数据
    st.divider()
    # 1. 报表板块 (现在是详细的 expender 视图)
    display_evaluation_results(st.session_state.workflow_result_data)
    st.divider()
    # 2. 人工一致性校验板块
    st.subheader("🕵️ 人工一致性校验 (Human Review)")
    
    # 筛选需要复核的题目
    review_items = [
        item for item in st.session_state.workflow_result_data 
        if item.get('need_human_review', False) is True
    ]
    
    if not review_items:
        st.info("ℹ️ 本次没有触发人工抽检。")
    
    if review_items:
        with st.form("human_review_form"):
            human_scores_map = {}
            
            for i, item in enumerate(review_items):
                with st.expander(f"题目 #{i+1}: {item.get('question', '')[:30]}...", expanded=True):
                    # 在人工复核部分也展示所有字段
                    display_all_item_fields(item, exclude_keys={"ai_score"}) # AI score单独显示，所以这里排除

                    c1, c2 = st.columns([2, 1])
                    with c1:
                        st.info(f"🤖 **AI 自动打分**: {item.get('ai_score', 0)}")
                    with c2:
                        val = st.number_input(
                            f"你的评分 (题目{i+1})", 
                            min_value=0, 
                            max_value=4, # 假设单题满分4分
                            step=1,      # 精度改为1（整数）
                            value=int(item.get('ai_score', 0)), # 默认值可以设为AI评分，方便对照
                            key=f"h_score_{i}"
                        )
                        human_scores_map[i] = val
            
            if st.form_submit_button("📊 计算准确率"):
                total_error = 0
                count = len(review_items)
                
                for i, item in enumerate(review_items):
                    ai = float(item.get('ai_score', 0))
                    hu = human_scores_map[i]
                    total_error += abs(ai - hu)
                
                # 计算平均绝对误差
                avg_mae = total_error / count if count > 0 else 0
                # 基于 4 分制的近似一致性百分比
                # 假设误差为0时一致性100%，误差为4时一致性0% (最大误差即满分)
                acc = max(0, 1 - (avg_mae / 4.0)) * 100 
                
                st.success(f"计算完成！AI 与你的评分一致性为：**{acc:.1f}%** (平均绝对误差 {avg_mae:.2f} 分)")

    # 3. 原始数据 (折叠) - 现在显示的是扁平化后的数据
    with st.expander("🔍 查看工作流原始 JSON 数据"):
        st.json(st.session_state.workflow_result_data)

