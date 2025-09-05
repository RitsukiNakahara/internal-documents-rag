from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import json
import logging

# 既存の質問応答システムをインポート
from question2answer import load_vector_store, setup_qa_chain

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="社内文書 質問応答API",
    description="社内PDFドキュメントに対する質問応答システムのAPI",
    version="1.0.0"
)

# CORS設定（フロントエンドからのアクセスを許可）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 本番環境では具体的なドメインを指定
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# リクエスト・レスポンスモデル
class QuestionRequest(BaseModel):
    question: str

class FileInfo(BaseModel):
    ファイル名: str
    URL: str

class QuestionResponse(BaseModel):
    質問: str
    回答: str
    参考ファイル: List[FileInfo]

class ErrorResponse(BaseModel):
    error: str
    detail: str

# グローバル変数としてQAチェーンを保持
qa_chain = None

@app.on_event("startup")
async def startup_event():
    """アプリケーション起動時にベクトルストアとQAチェーンを初期化"""
    global qa_chain
    try:
        logger.info("ベクトルストアを読み込み中...")
        vector_store = load_vector_store()
        if vector_store is None:
            raise Exception("ベクトルストアの読み込みに失敗しました")
        
        logger.info("QAチェーンを設定中...")
        qa_chain = setup_qa_chain(vector_store)
        logger.info("API初期化完了")
        
    except Exception as e:
        logger.error(f"API初期化エラー: {e}")
        raise

@app.get("/")
async def root():
    """APIのルート - ヘルスチェック"""
    return {
        "message": "社内文書 質問応答API",
        "status": "running",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """ヘルスチェックエンドポイント"""
    return {
        "status": "healthy",
        "qa_chain_ready": qa_chain is not None
    }

@app.post("/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    """質問に対する回答を返すメインエンドポイント"""
    try:
        if qa_chain is None:
            raise HTTPException(status_code=500, detail="QAチェーンが初期化されていません")
        
        if not request.question.strip():
            raise HTTPException(status_code=400, detail="質問が空です")
        
        logger.info(f"質問を受信: {request.question}")
        
        # 質問応答の実行
        result = qa_chain({"query": request.question})
        
        # 参考ファイルとURLの抽出
        source_files = []
        for doc in result['source_documents']:
            source_file = doc.metadata.get('source_file', '不明')
            file_url = doc.metadata.get('file_url', '')
            
            # 重複を避けるために既存のファイル情報をチェック
            file_info = FileInfo(ファイル名=source_file, URL=file_url)
            if file_info not in source_files:
                source_files.append(file_info)
        
        response = QuestionResponse(
            質問=request.question,
            回答=result['result'],
            参考ファイル=source_files
        )
        
        logger.info(f"回答を生成: {len(source_files)}個の参考ファイル")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"質問応答エラー: {e}")
        raise HTTPException(status_code=500, detail=f"内部エラー: {str(e)}")

@app.get("/files")
async def list_available_files():
    """利用可能なPDFファイル一覧を返す"""
    try:
        import glob
        pdf_files = glob.glob("*.pdf")
        return {
            "available_files": pdf_files,
            "count": len(pdf_files)
        }
    except Exception as e:
        logger.error(f"ファイル一覧取得エラー: {e}")
        raise HTTPException(status_code=500, detail=f"ファイル一覧取得エラー: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
