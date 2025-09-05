from langchain_community.vectorstores import FAISS
from langchain_openai import AzureOpenAIEmbeddings, AzureChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
import os
import json

from dotenv import load_dotenv
load_dotenv()

def load_vector_store():
    """保存されたベクトルストアを読み込む"""
    try:
        # 環境変数から設定を読み込み
        embedding_deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2023-12-01-preview")
        
        # 埋め込みモデルの設定
        embedding_loader = AzureOpenAIEmbeddings(
            azure_deployment=embedding_deployment,
            openai_api_version=api_version
        )
        
        # ベクトルストアを読み込み
        vector_store = FAISS.load_local("faiss_vector_store", embedding_loader, allow_dangerous_deserialization=True)
        return vector_store
    
    except Exception as e:
        return None

def setup_qa_chain(vector_store):
    """質問応答チェーンを設定する"""
    # 環境変数から設定を読み込み
    chat_deployment = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT")
    api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2023-12-01-preview")
    
    # Azure OpenAI GPTモデルの設定
    llm = AzureChatOpenAI(
        azure_deployment=chat_deployment,
        openai_api_version=api_version,
        temperature=0.1
    )
    
    # カスタムプロンプトテンプレート
    prompt_template = """以下の文書を参考にして、質問に対して正確で詳細な回答を日本語で提供してください。
回答には参考にした文書のファイル名も含めてください。

参考文書:
{context}

質問: {question}

回答:"""

    PROMPT = PromptTemplate(
        template=prompt_template,
        input_variables=["context", "question"]
    )
    
    # RetrievalQAチェーンの作成
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vector_store.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 3}  # 上位3つの関連文書を取得
        ),
        chain_type_kwargs={"prompt": PROMPT},
        return_source_documents=True
    )
    
    return qa_chain

def answer_question(qa_chain, question):
    """質問に対する回答を生成する"""
    try:
        # 質問応答の実行
        result = qa_chain({"query": question})
        
        # 参考ファイルとURLの抽出
        source_files = []
        for doc in result['source_documents']:
            source_file = doc.metadata.get('source_file', '不明')
            file_url = doc.metadata.get('file_url', '')
            
            # 重複を避けるために既存のファイル情報をチェック
            file_info = {"ファイル名": source_file, "URL": file_url}
            if file_info not in source_files:
                source_files.append(file_info)
        
        # JSON形式で出力
        response_data = {
            "質問": question,
            "回答": result['result'],
            "参考ファイル": source_files
        }
        print(json.dumps(response_data, ensure_ascii=False, indent=2))
        
        return result
    
    except Exception as e:
        error_response = {
            "質問": question,
            "エラー": f"回答生成中にエラーが発生しました: {e}",
            "参考ファイル": []
        }
        print(json.dumps(error_response, ensure_ascii=False, indent=2))
        return None

def main():
    """メイン処理"""
    # ベクトルストアを読み込み
    vector_store = load_vector_store()
    if vector_store is None:
        error_response = {
            "エラー": "ベクトルストアが見つかりません。先にpdf2vector.pyを実行してください。",
            "質問": "",
            "回答": "",
            "参考ファイル": []
        }
        print(json.dumps(error_response, ensure_ascii=False, indent=2))
        return
    
    # QAチェーンを設定
    qa_chain = setup_qa_chain(vector_store)
    
    # コマンドライン引数で質問が渡された場合
    import sys
    if len(sys.argv) > 1:
        question = ' '.join(sys.argv[1:])
        answer_question(qa_chain, question)
        return
    
    # インタラクティブモード
    while True:
        try:
            # ユーザーからの質問を受け取り
            question = input("質問を入力してください（終了: quit）: ").strip()
            
            # 終了条件
            if question.lower() in ['quit', 'exit', 'q', '終了']:
                break
            
            # 空の質問をスキップ
            if not question:
                continue
            
            # 質問に回答
            answer_question(qa_chain, question)
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            error_response = {
                "エラー": f"予期しないエラーが発生しました: {e}",
                "質問": question if 'question' in locals() else "",
                "回答": "",
                "参考ファイル": []
            }
            print(json.dumps(error_response, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
