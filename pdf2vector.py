from langchain.text_splitter import MarkdownHeaderTextSplitter
from langchain_community.document_loaders import AzureAIDocumentIntelligenceLoader
from langchain_openai import AzureOpenAIEmbeddings
from langchain_community.vectorstores import FAISS
import os
import glob

from dotenv import load_dotenv
load_dotenv()

# 設定：環境変数から設定を読み込み
BASE_URL = os.getenv("BASE_URL", "https://example.com/documents/")
USE_LOCAL_FILE_URL = os.getenv("USE_LOCAL_FILE_URL", "true").lower() == "true"

document_intelligence_endpoint = os.getenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT")
document_intelligence_key = os.getenv("AZURE_DOCUMENT_INTELLIGENCE_KEY")

# PDFファイルを取得
pdf_files = glob.glob("*.pdf")
print(f"見つかったPDFファイル: {pdf_files}")

# 分割対象のヘッダー
headers_to_split_on = [
    ("#", "Header 1"),
    ("##", "Header 2"),
    ("###", "Header 3"),
]
text_splitter = MarkdownHeaderTextSplitter(
    headers_to_split_on=headers_to_split_on)

# 全ての分割されたドキュメントを格納するリスト
all_splits = []

# 各PDFファイルを処理
for pdf_file in pdf_files:
    print(f"処理中: {pdf_file}")
    
    # Document Intelligenceのloaderを設定し、API実行
    document_intelligence_loader = AzureAIDocumentIntelligenceLoader(
        file_path=pdf_file, 
        api_key=document_intelligence_key,
        api_endpoint=document_intelligence_endpoint,
        api_model="prebuilt-layout"
    )
    
    try:
        docs = document_intelligence_loader.load()
        
        if docs and len(docs) > 0:
            docs_string = docs[0].page_content
            splits = text_splitter.split_text(docs_string)
            
            # メタデータにファイル名とURLを追加
            for split in splits:
                split.metadata['source_file'] = pdf_file
                
                # URLの生成方法を選択
                if USE_LOCAL_FILE_URL:
                    # ローカルファイルURL（file://）
                    split.metadata['file_url'] = f"file:///Users/ritsukinakahara/Desktop/ac/{pdf_file}"
                else:
                    # Webサーバー上のURL
                    split.metadata['file_url'] = f"{BASE_URL}{pdf_file}"
            
            all_splits.extend(splits)
            print(f"  {pdf_file}: {len(splits)}個のチャンクに分割")
        else:
            print(f"  {pdf_file}: ドキュメントの読み込みに失敗")
    
    except Exception as e:
        print(f"  {pdf_file}: エラーが発生しました - {e}")

print(f"\n合計分割数: {len(all_splits)}")

# 埋め込みモデルの設定
embedding_deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT")
api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2023-12-01-preview")

embedding_loader = AzureOpenAIEmbeddings(
    azure_deployment=embedding_deployment,
    openai_api_version=api_version
)

# 全てのドキュメントからベクトルストアを作成
if all_splits:
    vector_store = FAISS.from_documents(all_splits, embedding_loader)
    print("ベクトルストアの作成が完了しました")
    
    # ベクトルストアをローカルに保存（オプション）
    vector_store.save_local("faiss_vector_store")
    print("ベクトルストアを'faiss_vector_store'に保存しました")
else:
    print("処理するドキュメントが見つかりませんでした")