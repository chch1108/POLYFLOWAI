# PolyFlowAI Orchestrator

Multi-agent & self-optimizing DLP 樹脂回流分析平台，整合資料策展、批次推論、風險熱圖、主動學習推薦、修正版生成與實驗回饋，協助製程工程師即時掌握層別風險並閉環優化製程參數。

## 特色功能

- **多代理協同流程**：Data Curator、Predictor、Uncertainty、Active Learning、Synthesizer、LLM Recommender 由 Orchestrator 串接，完整呈現「偵測 → 分析 → 建議 → 反饋」循環。
- **批次 ZIP 推論**：自動抽取幾何特徵並計算每層失敗機率、不確定度與疊圖。
- **Coverage 與 Active Learning**：即時 PCA / KMeans 覆蓋率摘要與成本敏感的候選實驗建議。
- **Layer Insight Panel**：從表格點選層別即可觸發疊圖擷取、建議生成與 overlay 展示。
- **修正版生成 (Synth Preview)**：啟發式影像修補 + 參數 Δ wait / Δ lift 建議，支援 demo 視覺化。
- **實驗回饋閉環**：操作員可回填結果以觸發 retrain，Metrics Panel 自動統計 ROC/AUC/F1/Brier/ECE。

## 專案結構

| Path | 說明 |
| --- | --- |
| `backend/app.py` | FastAPI 入口，整合所有代理端點 |
| `backend/*.py` | 子代理（`data_curator.py`/ `acquisition.py`/ `uncertainty.py`/ `synthesizer.py`/ `recommender.py`/ `orchestrator.py` …） |
| `backend/model_artifacts/` | 儲存訓練後的模型與特徵設定 |
| `backend/feedback_logs/` | 操作員回饋紀錄 (`entries.json`) |
| `frontend/src/` | Vue 3 + Vite 單頁 UI（`App.vue` 與各 panel component） |
| `project.md` | 原始架構與需求設計說明 |

## 系統架構與資料流

1. **資料上傳**：工程師於前端上傳切層 ZIP 與製程參數，`/api/predict-zip` 呼叫 Data Curator 進行幾何特徵抽取。
2. **推論與分析**：Predictor Agent 給予 `p_fail` 與 entropy，Uncertainty/Coverage Agent 產生能力地圖，結果寫入前端表格、熱圖、Insight cards。
3. **建議生成**：選擇高風險層後 Orchestrator 會同時抓取 overlay (`/api/overlay/{sequence}`) 與 LLM 建議 (`/api/generate-suggestions`)。
4. **主動學習與覆蓋率**：後端定期對資料集跑 PCA + KMeans 生成 coverage summary，並經 Acquisition Agent 計算成本/資訊比給前端 Active Learning Panel。
5. **修正版與回饋**：`/api/synthesize` 模擬修補，`/api/feedback` 收集實驗結果並觸發 `train_and_save()` retraining pipeline。

## 快速開始

### 0. 需求

- Python >= 3.10
- Node.js >= 18 / npm >= 9
- （可選）Google Generative AI 金鑰，供 `recommender.py` 呼叫 LLM 時使用

### 1. 取得程式碼

```bash
git clone <repo-url> PolyFlowAI
cd PolyFlowAI
```

### 2. 啟動後端（FastAPI）

```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# 如需 LLM，設定環境變數：export GOOGLE_API_KEY=xxx
uvicorn app:app --reload --port 8000
```

主要端點預設跑在 `http://localhost:8000`.

### 3. 啟動前端（Vue 3 / Vite）

```bash
cd ../frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

瀏覽器開啟 `http://localhost:5173` 即可操作整合儀表板。若要部署，使用 `npm run build` 產生靜態檔案後交由任一靜態主機服務。

## API 摘要

| Method | Path | 功能 |
| --- | --- | --- |
| `GET /api/health` | 健康檢查 |
| `POST /api/train` | 重新訓練模型並更新 `model_artifacts` |
| `POST /api/predict-zip` | 上傳 ZIP + 參數，回傳 per-layer 風險、檔名、疊圖 |
| `POST /api/predict-samples` | 以 JSON 傳入特徵，批次推論 |
| `POST /api/generate-suggestions` | 回傳 Layer 建議文字與參數調整 |
| `GET /api/overlay/{idx}` | 取得指定層的 overlay 影像 |
| `GET /api/coverage-map` | Coverage points + summary |
| `GET /api/active-learning` | 最多 6 個成本/資訊比候選實驗 |
| `GET /api/evaluation-metrics` | ROC、AP、F1、Brier、ECE + confusion matrix |
| `POST /api/synthesize` | 生成修正版疊圖與 `suggested_params` |
| `POST /api/feedback` | 寫入操作員實驗結果，觸發閉環 |

詳細 payload 與 sample 可參考 `backend/app.py` 內的 Pydantic model 定義。

## 前端使用指南

- **Hero Card**：快速檢查 API 與 retrain 狀態。`status-pill` 會即時變色。
- **Analytics Grid**：Coverage Dashboard、Active Learning Panel、Metrics Panel 均支援手動 refresh（pill button）。
- **Batch Inference + Manual Predictor**：支援上傳 ZIP / 輸入單筆參數，推論結果會填入 `PredictTable`。
- **Layer 建議區**：點表格列即可自動觸發 overlay & suggestion，`重新擷取` 可重新拉最新資料。
- **Synth Preview + Feedback Modal**：支援 demo 生成修正版、填回實驗結果並顯示 toast 提示。

## 開發筆記

- **模型 artifact**：第一次 `POST /api/train` 會讀取 `data.csv` 重新訓練 RandomForest，並把模型與 scaler 以 `joblib` 存入 `model_artifacts/`.
- **資料集**：`data_curator.load_dataset()` 預設讀 `data.csv`，可自行換成資料庫或 data lake。
- **LLM**：`recommender.py` 內的 `get_llm_recommendation` 目前可 fallback 至 `get_low_risk_message`，若需要連網請設定 `GOOGLE_API_KEY`.
- **UI 打包**：`vite.config.js` 目前輸出到 `frontend/dist/`，若要整合 FastAPI 靜態檔，可使用 `uvicorn` + `StaticFiles` 或部署到 CDN。

## Roadmap

- 升級 Synthesizer 為 diffusion / mask-based pipeline，顯示前後對比。
- 引入資料庫（Postgres 或 DuckDB）取代 CSV，支援多用戶版本控管。
- 監控面板：加入 agent 活動 timeline 與模型漂移告警。
- 自動報告匯出（Markdown / PDF）串接 LLM 總結。
