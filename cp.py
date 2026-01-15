import streamlit as st
import json
import time
import requests

# ================= 配置区域 =================

# 1. 剧本生成 AI (导演)
DIFY_SCRIPT_API_KEY = "app-Y6UUE6G1SXfUeU4xqzEL7KFv" # 替换为生成剧本的 Workflow Key
DIFY_BASE_URL = "http://101.126.136.69:8091/v1" 

# 2. 吐槽伴侣 AI (吃瓜群友) - 【新增配置】
# 请去 Dify 创建第二个 Workflow，定义好输入变量，并填入 Key
DIFY_COMMENT_API_KEY = "app-aOTCNyx2pMjT6wSALBqNriR1" # 替换为你的吐槽 Workflow Key

# ================= 页面样式设计 (保持原样，微调吐槽区) =================
st.set_page_config(page_title="万物皆可CP", layout="wide", page_icon="💘")

st.markdown("""
<style>
    /* ...原有样式保持不变... */
    .card-container { display: flex; gap: 20px; padding: 20px; overflow-x: auto; }
    .relationship-card { background: linear-gradient(135deg, #f6d365 0%, #fda085 100%); border-radius: 15px; padding: 20px; min-width: 200px; color: white; text-align: center; cursor: pointer; transition: transform 0.3s; }
    .relationship-card:hover { transform: scale(1.05); }
    
    .dialogue-box {
        background-color: #fff; border: 4px solid #333; border-radius: 10px; padding: 30px; margin-top: 20px;
        font-family: "Courier New", monospace; box-shadow: 8px 8px 0px #aaa; position: relative; min-height: 150px;
    }
    .dialogue-box p { color: #333; font-size: 20px; line-height: 1.6; }
    .speaker-name {
        background-color: #ffcc00; color: #000; padding: 5px 20px; border: 2px solid #333;
        border-radius: 20px; position: absolute; top: -25px; left: 20px; font-weight: bold; font-size: 18px; z-index: 10;
    }
    .emotion-tag { font-style: italic; color: #666; font-size: 0.9em; display: block; margin-top: 10px;}
    
    /* 聊天气泡样式 */
    .chat-container { margin-top: 20px; padding: 10px; border-top: 1px dashed #ccc; }
    .chat-bubble-user {
        background-color: #cce5ff; padding: 10px 15px; border-radius: 15px 15px 0 15px;
        margin: 5px 0 5px auto; max-width: 80%; text-align: right; color: #004085;
    }
    .chat-bubble-ai {
        background-color: #e2e3e5; padding: 10px 15px; border-radius: 15px 15px 15px 0;
        margin: 5px auto 5px 0; max-width: 80%; text-align: left; color: #383d41; border-left: 5px solid #ffcc00;
    }
</style>
""", unsafe_allow_html=True)

# ================= 状态管理 =================
if 'step' not in st.session_state:
    st.session_state.step = 1
if 'script' not in st.session_state:
    st.session_state.script = []
if 'current_line_index' not in st.session_state:
    st.session_state.current_line_index = -1
if 'conversation_id' not in st.session_state:
    st.session_state.conversation_id = ""
# 修改：聊天历史改为 {index: [], ...} 结构，或者全局列表
# 这里为了让吐槽有连续性，我们使用全局列表，但每条消息记录下当时是在看哪一句
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = [] 

# 关系类型定义 (保持不变)
RELATIONSHIPS = [
    {"name": "欢喜冤家", "desc": "见面就掐，越掐越爱。", "color": "#ff9a9e"},
    {"name": "霸总傲娇", "desc": "强势总裁 vs 口嫌体正直。", "color": "#a18cd1"},
    {"name": "青梅竹马", "desc": "从校服到婚纱。", "color": "#84fab0"},
    {"name": "宿敌相杀", "desc": "立场不同，带血的恋爱。", "color": "#cfd9df"},
    {"name": "人外/跨物种", "desc": "打破生殖隔离的爱。", "color": "#ffecd2"}
]

# ================= 功能函数 =================

def call_script_workflow(inputs):
    """API 1: 调用 Dify 生成剧本"""
    headers = {
        "Authorization": f"Bearer {DIFY_SCRIPT_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "inputs": inputs,
        "response_mode": "blocking",
        "user": "streamlit-director"
    }
    try:
        with st.spinner("正在导演剧本中... 🎬"):
            response = requests.post(f"{DIFY_BASE_URL}/workflows/run", headers=headers, json=data)
            response.raise_for_status()
            raw_json = response.json()['data']['outputs']['script_json']
            return json.loads(raw_json.replace("```json", "").replace("```", ""))
    except Exception as e:
        st.error(f"剧本生成失败: {e}")
        return []
def call_commentator_workflow(user_msg, current_line_data):
    """API 2: 调用 Dify Chatflow 进行吐槽回复 (补全变量版)"""
    headers = {
        "Authorization": f"Bearer {DIFY_COMMENT_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # 构造当前这句话的描述
    line_desc = f"【{current_line_data.get('speaker')}】{current_line_data.get('emotion', '')}说：“{current_line_data.get('content')}”"
    
    # ★★★ 1. 补全 Inputs 变量 ★★★
    inputs = {
        # 原有的
        "current_script_line": line_desc,
        "char_a_setting": st.session_state.get('char_a_setting_str', ''),
        "char_b_setting": st.session_state.get('char_b_setting_str', ''),
        "commentor_setting": st.session_state.get('char_c_setting', ''),
        "relationship_type": st.session_state.selected_relation['name'],
        
        # ★ 新增：补上你定义的 script (把 JSON 转成字符串传进去)
        "script": json.dumps(st.session_state.script, ensure_ascii=False),
        
    }
    
    # 2. 构造请求体
    data = {
        "inputs": inputs,           # 这里面包含了你开始节点定义的所有变量
        "query": user_msg,          # Chatflow 必须有的 query，通常也填用户输入
        "response_mode": "blocking",
        "user": "streamlit-watcher",
    }
    
    # 3. 处理 conversation_id (防止空字符串报错)
    if st.session_state.get('conversation_id'):
        data['conversation_id'] = st.session_state.conversation_id
    
    try:
        response = requests.post(f"{DIFY_BASE_URL}/chat-messages", headers=headers, json=data)
        
        # 打印错误详情，如果这次还报错，你能看到具体缺了啥
        if response.status_code != 200:
            st.error(f"Dify 报错: {response.status_code} - {response.text}")
            
        response.raise_for_status()
        result = response.json()
        
        # 记住会话 ID
        if result.get('conversation_id'):
            st.session_state.conversation_id = result.get('conversation_id')
            
        return result.get('answer', '')
        
    except Exception as e:
        return f"（系统）：吐槽AI掉线了... {e}"
# ================= 页面逻辑 =================

# --- 步骤 1: 选择关系 ---
if st.session_state.step == 1:
    st.title("💘 万物皆可 CP - 选择关系模式")
    cols = st.columns(len(RELATIONSHIPS))
    for idx, col in enumerate(cols):
        rel = RELATIONSHIPS[idx]
        with col:
            if st.button(f"❤️ {rel['name']}", key=f"btn_{idx}", use_container_width=True):
                st.session_state.selected_relation = rel
                st.session_state.step = 2
                st.rerun()
            st.markdown(f"<div style='background:{rel['color']};padding:10px;border-radius:5px;height:100px;color:#333;font-size:12px'>{rel['desc']}</div>", unsafe_allow_html=True)

# --- 步骤 2: 角色设定 ---
elif st.session_state.step == 2:
    st.title(f"📝 设定角色 - {st.session_state.selected_relation['name']}")
    c1, c2 = st.columns(2)
    with c1:
        char_a_name = st.text_input("角色A 名字", "伏地魔")
        char_a_desc = st.text_area("角色A 设定", "没有鼻子，暴躁黑魔王。")
    with c2:
        char_b_name = st.text_input("角色B 名字", "林黛玉")
        char_b_desc = st.text_area("角色B 设定", "柔弱，葬花，爱哭。")

    st.divider()
    mode = st.radio("模式", ["独自欣赏", "吃瓜吐槽 (AI陪聊版)"], horizontal=True)
    
    char_c_desc = ""
    if "吃瓜" in mode:
        char_c_desc = st.text_input("吐槽AI的人设", "毒舌网友，喜欢发弹幕，看不惯矫情，爱嗑死对头。")

    if st.button("🎬 开始演出！", type="primary"):
        # 暂存字符串格式的设定，方便传给第二个API
        st.session_state.char_a_setting_str = f"名字:{char_a_name}, 设定:{char_a_desc}"
        st.session_state.char_b_setting_str = f"名字:{char_b_name}, 设定:{char_b_desc}"
        st.session_state.char_c_setting = char_c_desc
        st.session_state.mode = "with_commentary" if "吃瓜" in mode else "pure_watch"
        
        # 这里的输入只给生成剧本的API
        inputs = {
            "relationship_type": st.session_state.selected_relation['name'],
            "char_a_setting": st.session_state.char_a_setting_str,
            "char_b_setting": st.session_state.char_b_setting_str,
            "mode": "pure_watch", # 剧本生成阶段不需要它自己吐槽了，我们用第二个AI来吐槽
            "char_c_setting": char_c_desc
        }
        
        script_data = call_script_workflow(inputs)
        if script_data:
            st.session_state.script = script_data
            st.session_state.current_line_index = -1
            st.session_state.chat_history = [] # 清空之前的聊天
            st.session_state.step = 3
            st.rerun()

# --- 步骤 3: 剧场播放 + 实时吐槽 ---
elif st.session_state.step == 3:
    st.title("📺 剧场播放中...")
    
    # 布局：左边是剧本舞台，右边是吐槽窗口 (如果屏幕够宽)
    # 或者是上下结构，这里用上下结构适应性更好
    
    total_lines = len(st.session_state.script)
    
    # 1. 舞台显示区
    if 0 <= st.session_state.current_line_index < total_lines:
        current_line = st.session_state.script[st.session_state.current_line_index]
        
        st.markdown(f"""
        <div class="dialogue-box">
            <div class="speaker-name">{current_line.get('speaker', '???')}</div>
            <p>{current_line.get('content', '...')}</p>
            <p class="emotion-tag">({current_line.get('emotion', '')})</p>
        </div>
        """, unsafe_allow_html=True)
    elif st.session_state.current_line_index == -1:
        st.info("准备好了吗？点击下方按钮开始...")
    else:
        st.success("剧终！🎉")

    # 2. 控制按钮区
    st.write("---")
    c_prev, c_next = st.columns([1, 5])
    with c_prev:
        if st.button("⬅️ 上一句") and st.session_state.current_line_index > 0:
            st.session_state.current_line_index -= 1
            st.rerun()
    with c_next:
        btn_txt = "点击继续 ▶️" if st.session_state.current_line_index < total_lines - 1 else "结束/重播 🏁"
        if st.button(btn_txt, type="primary", use_container_width=True):
            if st.session_state.current_line_index < total_lines:
                st.session_state.current_line_index += 1
            else:
                # 重置
                st.session_state.step = 1
            st.rerun()

    # 3. 实时吐槽交互区 (仅在吃瓜模式且剧情进行中显示)
    if st.session_state.mode == "with_commentary" and 0 <= st.session_state.current_line_index < total_lines:
        st.markdown("### 🥒 实时吃瓜吐槽")
        st.caption(f"当前吐槽对象：第 {st.session_state.current_line_index + 1} 幕")

        # 显示聊天历史容器
        chat_container = st.container()
        
        # 输入框
        with st.form(key='comment_form', clear_on_submit=True):
            user_input = st.text_input("发弹幕 (回车发送):", placeholder="这句太甜了！/ 这什么鬼剧情...")
            submitted = st.form_submit_button("发送 🚀")
            
            if submitted and user_input:
                # 1. 记录用户发言
                st.session_state.chat_history.append({
                    "role": "user", 
                    "content": user_input,
                    "line_index": st.session_state.current_line_index # 记录是在哪一句发的
                })
                
                # 2. 调用第二个 Dify Workflow
                # 获取当前播放的行数据
                curr_data = st.session_state.script[st.session_state.current_line_index]
                
                with st.spinner("吐槽AI正在组织语言..."):
                    ai_reply = call_commentator_workflow(user_input, curr_data)
                
                # 3. 记录AI发言
                st.session_state.chat_history.append({
                    "role": "ai", 
                    "content": ai_reply,
                    "line_index": st.session_state.current_line_index
                })
                st.rerun()

        # 在容器中渲染历史记录
        with chat_container:
            if not st.session_state.chat_history:
                st.info("暂无吐槽，快来发第一条弹幕吧！")
            else:
                for chat in st.session_state.chat_history:
                    # 可选：如果你只想显示当前这一句的吐槽，可以加 if chat['line_index'] == st.session_state.current_line_index:
                    # 但通常保留所有历史比较好，像聊天记录一样
                    if chat['role'] == 'user':
                        st.markdown(f"<div class='chat-bubble-user'><b>你:</b> {chat['content']}</div>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<div class='chat-bubble-ai'><b>{st.session_state.char_c_setting.split('，')[0]}:</b> {chat['content']}</div>", unsafe_allow_html=True)