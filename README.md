## スペース同時通訳リスナー / Space Live Translator v1.2 (MIT)

海外の X スペースやブラウザ上のライブ配信音声を外側から拾って **日本語の声＋字幕で聞き**、自分の日本語マイク音声を **英語など6言語の音声＋大型カンペへリアルタイム通訳して返す**、軽量ローカル双方向ツールです。上部の切替で **「聞くのみ（シンプル）」** にも1クリックで戻せます。

A lightweight local two-way live translator for browser tabs (such as X Spaces) and microphones, powered by `gemini-4-live-translate`. Listen in Japanese and reply in English, Korean, Chinese, Spanish, French, or German — or switch to **Listen Only** mode in one click.

![Space Live Translator v1.1](docs/screenshot-v1.1.png)

---

## 日本語ガイド

### 主な特徴

- **X 側へ一切干渉しない安全設計**：非公式 API やボットを使わず、Chrome などのタブ音声（`getDisplayMedia` ＋ `suppressLocalAudioPlayback`）を外側から受け取るだけです。普段どおりに視聴するのと同じ状態で使えます。
- **聞く＋話す（双方向）＆ シンプル切替**：画面右上で「聞く＋話す（双方向）」と「聞くのみ（シンプル）」をいつでも切り替えできます。
- **聞く側（相手 → 日本語）**：70言語以上を自動判別し、約1〜2秒遅れの日本語音声と字幕を返します。Chrome タブ共有時は元のタブ音を自動消音し、初期値で「日本語通訳 `100%` ＋ 原音 `15%`」で聞けます。画面全体共有やマイク入力時は二重音防止のため原音モニターを自動オフにします。
- **話す側（日本語 → 6言語）**：英語・韓国語・中国語・スペイン語・フランス語・ドイツ語に対応。`長押し` または `連続トーク` 中だけマイク音声を送り、発話中は聞く側の音量を自動で `25%` に下げます。大型カンペ（1クリックコピー付）を表示し、出力先（`setSinkId`）で `VB-Cable` 等の仮想ケーブルを選べば通訳音声をそのままスペースのマイクへ流せます。
- **60分枠の自動再接続＆対訳メモ保存**：連続接続上限（約60分）に近づく `GoAway` を検知して自動再接続し、聞く・話す双方の確定ログを `.md` ファイルとして1クリック保存できます。
- **選べる通訳ボイス（7種類）**：聞く側・話す側の両方で、`Fola` / `Zephyr` / `Aoede` / `Kore` / `Puck` / `Charon` の6種プリセット音声と「声色をまねる（自動コピー）」をドロップダウンから自由に選べます。
- **リアルタイム使用量メーター**：ヘッダーに通訳時間・推定トークン数・目安コスト（USD/円、当日累計自動保存・1クリックリセット）と Google AI Studio Usage への直リンクを表示します。

### 60秒クイックスタート

必要な環境：

- Python 3.10 以上
- Chromium 系ブラウザ（Google Chrome / Microsoft Edge など）
- Google AI Studio の `GEMINI_API_KEY`（[APIキー発行ページ](https://aistudio.google.com/apikey)）

セットアップ手順：

```bash
pip install -r requirements.txt
```

API キーを環境変数 `GEMINI_API_KEY` に設定するか、`.env.example` を `.env` にコピーして記入します。

Windows (PowerShell):

```powershell
Copy-Item .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

セルフテスト（API キー不要）：

```bash
python server.py --self-test
```

起動方法：

- **Windows**：`start_translator.bat` をダブルクリックすると起動し、`http://127.0.0.1:8765` が自動で開きます。
- **macOS / Linux**：`bash start_translator.sh`
- **手動起動（ポート指定も可）**：`python server.py --port 8765`

### 使い方

**聞く側（スペース → 日本語）**

1. 別タブで聞きたい X スペースを開く。
2. 「スペースのタブ音を選んで通訳開始」を押し、X のタブ＋左下「タブの音声も共有する」にチェックを入れて共有する。
3. 日本語の声と字幕で聞く。

**話す側（日本語 → 英語など）**

1. 相手言語・入力マイク・（必要なら仮想オーディオなどの）出力先を選び、「話すマイクを準備」を押す。
2. 「押している間だけ話す（長押し）」または「連続トーク ON」で日本語を話す。
3. 大型カンペを読み上げるか、出力先に流した通訳音声で会話する。

---

## English Guide

### Key Features

- **Zero Platform Interference**: Captures browser tab audio externally via `getDisplayMedia` with `suppressLocalAudioPlayback: true` — no unofficial APIs, no bots, no account automation.
- **Two-Way Live Translation + Simple Mode**: Toggle between **Listen + Speak (Two-Way)** and **Listen Only (Simple)** at any time.
- **Listen (`Any Language -> JA`)**: Auto-detects 70+ spoken languages via `gemini-4-live-translate` (`v1beta`), blending translated speech (`100%`) over quiet raw tab audio (`15%`). Automatically disables raw monitoring on full-screen or mic input.
- **Speak (`JA -> EN / KO / ZH / ES / FR / DE`)**: Push-to-talk or continuous toggle sends mic audio only while active and automatically ducks the Listen panel to `25%`. Includes a large one-click copyable teleprompter card and selectable output devices (`setSinkId`) for routing into virtual cables like `VB-Cable`.
- **Auto-Reconnect & Shared Markdown Export**: Seamlessly rotates sessions on `GoAway` (~60 min limit) and saves both sides of the conversation to a timestamped `.md` log.
- **7 Selectable Translation Voices**: Choose between 6 preset voices (`Fola`, `Zephyr`, `Aoede`, `Kore`, `Puck`, `Charon`) or automatic speaker voice replication independently for both Listen and Speak panels.
- **Live Token & Cost Meter**: Displays active translation duration, estimated tokens (25 tok/s audio + server `usage_metadata`), and estimated USD/JPY cost in the header with same-day `localStorage` persistence, one-click reset, and a direct link to Google AI Studio Usage.

### 60-Second Quick Start

Requirements: Python 3.10+, a Chromium browser (Chrome / Edge), and a `GEMINI_API_KEY` from [Google AI Studio](https://aistudio.google.com/apikey).

```bash
pip install -r requirements.txt
cp .env.example .env   # Fill in GEMINI_API_KEY (or set env var)
python server.py --self-test
python server.py --port 8765
```

- **Windows one-click launch**: double-click `start_translator.bat`
- **macOS / Linux launch**: `bash start_translator.sh`

---

## 注意事項 / Notes

- **API 利用料 / API Usage**：翻訳には利用者自身の `GEMINI_API_KEY`（Google AI Studio 無料枠、または有料／クレジット枠）を使用します。キー文字列は画面・ログ・リポジトリへ一切出力・保存しません。
- **利用範囲 / Terms & Consent**：個人視聴・双方向会話の補助を目的に、各配信プラットフォームの規約およびお住まいの地域の法令（録音や同意に関するルールなど）を守ってご利用ください。
- **ライセンス / License**：MIT License（詳細は [LICENSE](LICENSE) を参照）。
