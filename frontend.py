import streamlit as st
import requests
import json
import os

# APIサーバーのURL
API_BASE_URL = "http://localhost:8000"

st.set_page_config(page_title="社内文書 質問応答システム", layout="wide")

st.title("🏢 社内文書 質問応答システム")

# APIサーバーの状態チェック
def check_api_health():
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            return data.get("status") == "healthy" and data.get("qa_chain_ready", False)
    except:
        return False

# サイドバーでAPI状態表示
with st.sidebar:
    st.markdown("### 📊 システム状態")
    
    if check_api_health():
        st.success("✅ APIサーバー接続中")
    else:
        st.error("❌ APIサーバーに接続できません")
        st.info("バックエンドサーバーを起動してください:\n```\npython api_server.py\n```")
    
    st.markdown("### 📚 対応文書")
    st.info("📄 オフィスセキュリティ規程")
    st.info("📄 経費精算マニュアル") 
    st.info("📄 備品管理規程")
    st.info("📄 年次有給休暇制度のご案内")
    st.info("📄 リモートワーク制度のご案内")
    st.info("📄 福利厚生制度のご案内")

# 初期メッセージ
if "messages" not in st.session_state:
    st.session_state["messages"] = [
        {
            "role": "assistant", 
            "content": "こんにちは！社内文書に関する質問にお答えします。\n\n例：\n- 有給休暇の申請方法は？\n- リモートワークの条件を教えて\n- セキュリティカードを紛失した場合は？", 
            "referenced_files": []
        }
    ]

def call_api(question: str):
    """FastAPI バックエンドを呼び出す"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/ask",
            json={"question": question},
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json(), None
        else:
            return None, f"APIエラー (ステータス: {response.status_code})"
            
    except requests.exceptions.Timeout:
        return None, "APIの応答がタイムアウトしました"
    except requests.exceptions.ConnectionError:
        return None, "APIサーバーに接続できません"
    except Exception as e:
        return None, f"予期しないエラー: {str(e)}"

def display_file_info(file_info: dict):
    """ファイル情報を表示する関数"""
    file_name = file_info.get("ファイル名", "不明なファイル")
    file_url = file_info.get("URL", "")
    
    st.markdown(f"**📄 ファイル名:** {file_name}")
    
    if file_url:
        if file_url.startswith("file://"):
            # ローカルファイルの場合
            local_path = file_url.replace("file://", "")
            if os.path.exists(local_path):
                file_size = os.path.getsize(local_path)
                st.markdown(f"**📊 ファイルサイズ:** {file_size:,} bytes")
                
                # ダウンロードボタン
                with open(local_path, "rb") as file:
                    st.download_button(
                        label=f"� {file_name} をダウンロード",
                        data=file.read(),
                        file_name=file_name,
                        mime="application/pdf"
                    )
            else:
                st.warning("ファイルがローカルに見つかりません")
        else:
            # Webファイルの場合
            st.markdown(f"**🔗 URL:** [ファイルを開く]({file_url})")
    
    # ファイルタイプに応じた説明
    if file_name.endswith('.pdf'):
        st.info("📄 この文書には重要な社内規定や手続きが記載されています。")

# これまでの会話を表示
for i, msg in enumerate(st.session_state.messages):
    st.chat_message(msg["role"]).write(msg["content"])
    
    # アシスタントのメッセージに参照ファイルがある場合はボタンを表示
    if msg["role"] == "assistant" and msg.get("referenced_files"):
        st.markdown("**📁 参考文書:**")
        
        # ファイルボタンを横並びで表示
        cols = st.columns(min(len(msg["referenced_files"]), 3))
        for j, file_info in enumerate(msg["referenced_files"]):
            file_name = file_info.get("ファイル名", f"ファイル{j+1}")
            col_idx = j % 3
            
            with cols[col_idx]:
                if st.button(f"📄 {file_name}", key=f"file_btn_{i}_{j}"):
                    # ファイル情報をexpanderで表示
                    with st.expander(f"📄 {file_name} の詳細", expanded=True):
                        display_file_info(file_info)

# 入力
if prompt := st.chat_input("質問を入力してください"):
    # ユーザ発話を履歴に追加＆表示
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.chat_message("user").write(prompt)

    # API応答の取得
    with st.spinner("🔍 回答を生成中..."):
        api_response, error = call_api(prompt)
        
        if error:
            ai_response = f"❌ エラーが発生しました: {error}"
            referenced_files = []
        elif api_response:
            ai_response = api_response.get("回答", "回答を取得できませんでした")
            referenced_files = api_response.get("参考ファイル", [])
        else:
            ai_response = "回答を取得できませんでした"
            referenced_files = []

    # AI応答を履歴に追加＆表示
    message_data = {
        "role": "assistant", 
        "content": ai_response,
        "referenced_files": referenced_files
    }
    st.session_state.messages.append(message_data)
    st.chat_message("assistant").write(ai_response)
    
    # 参照ファイルがある場合はボタンを表示
    if referenced_files:
        st.markdown("**📁 参考文書:**")
        
        # ファイルボタンを横並びで表示
        cols = st.columns(min(len(referenced_files), 3))
        for j, file_info in enumerate(referenced_files):
            file_name = file_info.get("ファイル名", f"ファイル{j+1}")
            col_idx = j % 3
            
            with cols[col_idx]:
                if st.button(f"📄 {file_name}", key=f"new_file_btn_{j}"):
                    # ファイル情報をexpanderで表示
                    with st.expander(f"📄 {file_name} の詳細", expanded=True):
                        display_file_info(file_info)
