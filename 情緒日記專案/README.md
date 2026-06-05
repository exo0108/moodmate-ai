# MoodMate AI

MoodMate AI 是一個可在本機執行的 AI 正念情緒陪伴網站。專案使用 Flask、SQLite、HTML、CSS、JavaScript 與 Chart.js。系統可選擇串接 Gemini API 或 OpenRouter API 產生真正的 AI 回饋；若未設定 API key，會自動使用本機情緒與情境模板 fallback。

## 功能

- 首頁 Landing Page：Modern Boho 波希米亞療癒風格
- 情緒日記：輸入文字與快速情緒選擇
- AI 分析結果：顯示主要情緒、分數、AI 回饋、Affirmation、推薦音樂與播放器 mockup
- 個人化 AI 回饋：依日記內容、情緒分數與情境關鍵字動態產生回饋與每日療癒話語
- Spotify 連動：依日記內容與情緒推薦歌曲，並提供 Spotify 搜尋連結
- 正念呼吸：60 秒倒數與柔和呼吸動畫
- Dashboard：SQLite 歷史資料、一週折線圖、情緒比例圓餅圖、日記時間軸

## 專案結構

```text
情緒日記專案/
├── app.py
├── requirements.txt
├── moodmate.db
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── main.js
│   └── images/
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── diary.html
│   ├── result.html
│   ├── breathing.html
│   └── dashboard.html
└── README.md
```

## 安裝與執行

```bash
cd 情緒日記專案
pip install -r requirements.txt
python app.py
```

開啟瀏覽器進入：

```text
http://127.0.0.1:5000
```

## AI 模擬邏輯

目前在 `app.py` 的 `analyze_emotion()` 會同時參考日記文字與使用者選擇的情緒標籤。情緒按鈕只作為輔助；若文字中出現明確情緒詞，會優先以文字判斷。

- 焦慮：焦慮、擔心、害怕、不安、緊張
- 壓力：壓力、報告、作業、忙、累、崩潰
- 難過：難過、哭、失落、孤單、痛苦
- 開心：開心、快樂、期待、喜歡、幸福
- 平靜：平靜、放鬆、舒服、安穩
- 疲憊：疲憊、沒力、想睡、累死

若未命中關鍵字，會使用使用者快速選擇的情緒；若也沒有選擇，預設為「平靜」。

AI 回饋會再分析六種情境：感情關係、學業壓力、工作壓力、人際壓力、自我懷疑、身心疲憊。回饋由三段組成：先接住情緒、理解目前情境、給一個小行動建議。系統會優先使用 Gemini API；若未設定 Gemini，會再嘗試 OpenRouter API；若兩者都沒有設定，才使用多組本機模板隨機組合。

## Gemini API 設定

若要真的讓外部 AI 讀取完整日記內容並生成回饋，建議使用 Gemini：

```bash
export GEMINI_API_KEY="你的 Gemini API Key"
export GEMINI_MODEL="gemini-flash-lite-latest"
python app.py
```

設定後，每次送出日記時，系統會把完整日記內容、使用者選擇的情緒、系統判斷的主要情緒、情緒分數與情境分類送到 Gemini，並要求模型回傳三段式回饋與一句 Affirmation。

請不要把 API key 寫進 `app.py`、README 或任何會提交到 git 的檔案，建議只用環境變數設定。

## OpenRouter API 設定

若想改用 OpenRouter，也可以設定：

```bash
export OPENROUTER_API_KEY="你的 OpenRouter API Key"
export OPENROUTER_MODEL="你要使用的模型代號"
python app.py
```

若同時設定 Gemini 與 OpenRouter，系統會優先使用 Gemini。

若沒有設定 `GEMINI_API_KEY`，也沒有設定 `OPENROUTER_API_KEY` 與 `OPENROUTER_MODEL`，網站仍可正常運作，但會使用本機 fallback，不是真正外部 AI API。

## Spotify 連動

目前不需要付費 API，也不需要 Spotify Developer 金鑰。系統會在 `recommend_spotify_tracks()` 依情緒與日記關鍵字推薦歌曲，並產生 Spotify 搜尋連結。

若未來要改成真正 Spotify Web API 搜尋，可申請 Spotify Developer 的 `Client ID` 與 `Client Secret`，再把 `recommend_spotify_tracks()` 改成呼叫 Spotify Search API。
