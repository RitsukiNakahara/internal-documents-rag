# 🏢 社内文書 質問応答システム

Azure OpenAIとDocument Intelligenceを使用したRAG（Retrieval-Augmented Generation）システムです。社内PDFドキュメントに対して自然言語で質問し、適切な回答を得ることができます。

## ✨ システム画面

### 📱 メイン画面
システムは直感的なWeb UIを提供し、左側のサイドバーで対応文書一覧とシステム状態を確認できます。

![メイン画面](./images/main_screen.png)

### 💬 質問応答の例

**質問: 「有給休暇の申請方法は？」**

![有給休暇の申請方法について質問](./images/question_example.png)

システムは関連する文書から適切な情報を抽出し、詳細な回答を提供します：

- **申請期間**: 営業日前までに申請
- **申請方法**: 社内システムまたは申請書提出
- **承認プロセス**: 直属の上司による承認
- **急な事情**: 電話またはメールで事前連絡
- **医師の診断書**: 長期休暇の場合は必要

### 📚 対応文書一覧
システムは以下の社内文書に対応しています：

- 📄 オフィスセキュリティ規程
- 📄 経費精算マニュアル
- 📄 備品管理規程
- 📄 年次有給休暇制度のご案内
- 📄 リモートワーク制度のご案内
- 📄 福利厚生制度のご案内

## 🚀 主要機能

### 🔍 高精度検索
- **セマンティック検索**: FAISSベクトルストアによる意味理解に基づく検索
- **関連文書抽出**: 質問に最も関連する文書部分を自動抽出

### 🤖 AI回答生成
- **Azure OpenAI GPT-4**: 最新のAIモデルによる自然な回答生成
- **文脈考慮**: 複数の文書から情報を統合した包括的な回答

### 🌐 多様なインターフェース
- **Web UI**: Streamlitによる直感的なユーザーインターフェース
- **REST API**: FastAPIによるプログラマティックアクセス
- **コマンドライン**: 簡単なCLIツール

### 🔒 セキュリティ対応
- **環境変数管理**: APIキーなどの機密情報を安全に管理
- **アクセス制御**: CORS設定による適切なアクセス制御

## 📋 セットアップ手順

### 1. リポジトリのクローン

```bash
git clone https://github.com/RitsukiNakahara/internal-documents-rag.git
cd internal-documents-rag
```

### 2. 仮想環境の作成と有効化

```bash
python -m venv venv
source venv/bin/activate  # macOS/Linux
# または
venv\Scripts\activate  # Windows
```

### 3. 依存関係のインストール

```bash
pip install langchain langchain-community langchain-openai faiss-cpu python-dotenv fastapi uvicorn streamlit requests pydantic
```

### 4. 環境変数の設定

`.env`ファイルを作成し、以下の環境変数を設定してください：

```env
# Azure Document Intelligence設定
AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=https://your-document-intelligence.cognitiveservices.azure.com/
AZURE_DOCUMENT_INTELLIGENCE_KEY=your-document-intelligence-key

# Azure OpenAI設定
AZURE_OPENAI_ENDPOINT=https://your-openai.openai.azure.com/
AZURE_OPENAI_API_KEY=your-openai-api-key
AZURE_OPENAI_API_VERSION=2023-12-01-preview
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=your-embedding-deployment-name
AZURE_OPENAI_CHAT_DEPLOYMENT=your-chat-deployment-name

# ファイルURL設定
BASE_URL=https://example.com/documents/
USE_LOCAL_FILE_URL=true
```

### 5. PDFドキュメントの準備

```bash
mkdir data
# PDFファイルをdata/フォルダに配置
```

### 6. ベクトルストアの作成

```bash
python pdf2vector.py
```

### 7. システムの起動

#### 🖥️ Web UI（推奨）

```bash
# APIサーバーを起動（バックグラウンド）
python api.py &

# Web UIを起動
streamlit run frontend.py
```

Web UIは `http://localhost:8501` でアクセスできます。

#### 🔧 コマンドライン版

```bash
python question2answer.py "質問内容"
```

#### 🌐 API単体

```bash
python api.py
```

API仕様は `http://localhost:8000/docs` で確認できます。

## 📁 ファイル構成

```
internal-documents-rag/
├── pdf2vector.py          # PDFからベクトルストア作成
├── question2answer.py     # 質問応答コアロジック
├── api.py                # FastAPI REST APIサーバー
├── frontend.py           # Streamlit Web UI
├── .env                  # 環境変数（作成が必要）
├── .gitignore           # Git除外ファイル設定
├── README.md            # このファイル
├── data/                # PDFファイル格納ディレクトリ
├── images/              # READMEスクリーンショット
└── faiss_vector_store/  # ベクトルストア（自動生成）
```

## 🎯 使用方法

### 基本的な流れ

1. **📄 文書の追加**: `data/`フォルダにPDFファイルを配置
2. **🔄 ベクトル化**: `python pdf2vector.py`でPDFをベクトル化
3. **❓質問**: Web UI、API、またはCLIで質問を投げる
4. **💡 回答取得**: 関連文書とともに詳細な回答を取得

### 質問例

- 「有給休暇の申請はいつまでにすればいいですか？」
- 「リモートワークの条件を詳しく教えてください」
- 「セキュリティカードを紛失した場合の対応手順は？」
- 「経費精算で領収書が必要な金額はいくらからですか？」
- 「備品の購入申請はどこに提出すればいいですか？」

## 🔧 技術仕様

### アーキテクチャ

```mermaid
graph TD
    A[PDFファイル] --> B[Document Intelligence]
    B --> C[テキスト抽出]
    C --> D[チャンク分割]
    D --> E[Azure OpenAI Embeddings]
    E --> F[FAISSベクトルストア]
    
    G[ユーザー質問] --> H[埋め込み生成]
    H --> I[ベクトル検索]
    F --> I
    I --> J[関連文書抽出]
    J --> K[Azure OpenAI GPT-4]
    K --> L[回答生成]
```

### 使用技術

- **AI/ML**: Azure OpenAI (GPT-4, text-embedding-ada-002)
- **文書処理**: Azure Document Intelligence
- **ベクトル検索**: FAISS
- **API**: FastAPI
- **フロントエンド**: Streamlit
- **言語**: Python 3.11+