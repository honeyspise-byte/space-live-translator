## スペース同時通訳リスナー / Space Live Translator v1.0 (MIT)

海外の X スペースやブラウザ上のライブ配信音声を外側から拾い、`gemini-4-live-translate` で **日本語の音声とリアルタイム対訳字幕** に変換して聞くための軽量ローカルツールです。

A lightweight local web app that captures live audio from a browser tab (such as X Spaces) or microphone and streams real-time speech-to-speech translation plus bilingual subtitles using `gemini-4-live-translate`.

![Space Live Translator v1.0](docs/screenshot-v1.png)

---

## 日本語ガイド

### 主な特徴

- **X 側へ一切干渉しない安全設計**：非公式 API やボットを使わず、Chrome などのタブ音声（`getDisplayMedia` ＋ `suppressLocalAudioPlayback`）を外側から受け取るだけです。普段どおりに視聴するのと同じ状態で使えます。
- **70言語以上の自動判別と同時通訳**：`gemini-4-live-translate`（`v1beta`）を使い、話し終わりを待たず約1〜2秒遅れの日本語音声と字幕を返します。安定ボイス（`Fola`）と話者の声色コピーを切り替えできます。
- **二ヶ国語放送風の音量ミキサー**：Chrome タブ共有時は元のタブ音を自動消音し、初期値で「日本語通訳 `100%` ＋ 原音 `15%`」で聞けます。画面全体共有やマイク入力時は、二重音を防ぐため原音モニターを自動オフにします。
- **60分枠の自動再接続**：連続接続上限（約60分）に近づく `GoAway` を検知し、タブ共有を止めずに裏でセッションをつなぎ直します。
- **対訳タイムラインの保存**：確定した時刻・原文・日本語訳を `.md` ファイルとして1クリック保存できます。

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

### 使い方（3ステップ）

1. 別タブで聞きたい X スペースを開く。
2. この画面の「スペースのタブ音を選んで通訳開始」を押し、X のタブを選んで左下の「タブの音声も共有する」にチェックを入れる。
3. 日本語の声と字幕で聞く。止めるときは「通訳を停止」またはブラウザ上部の「共有を停止」を押す。

### 今後の拡張予定

- **話す側（双方向通訳モード）**：自分のマイクで話した日本語を英語・韓国語・中国語・スペイン語などへリアルタイム音声通訳し、読み上げ・コピペ用の大型カンペ表示および仮想オーディオ出力先切替（`setSinkId`）に対応する拡張を予定しています。

---

## English Guide

### Key Features

- **Zero Platform Interference**: Captures browser tab audio externally via `getDisplayMedia` with `suppressLocalAudioPlayback: true` — no unofficial APIs, no injected bots, no account automation.
- **Real-Time Speech-to-Speech Translation**: Powered by `gemini-4-live-translate` (`v1beta`), auto-detects 70+ spoken languages and streams low-latency translated audio and live dual transcripts (`Fola` preset voice or speaker voice replication).
- **Dual-Audio Style Volume Mixer**: Automatically suppresses raw tab audio on Chrome tab share so you can blend translated speech (`100%` default) over quiet original audio (`15%` default). Automatically mutes the original monitor on full-screen or microphone input to prevent echo.
- **Auto-Reconnect & Markdown Export**: Seamlessly rotates sessions on `GoAway` (~60 min limit) without stopping tab capture, and exports timestamped bilingual transcripts as `.md`.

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
- Open `http://127.0.0.1:8765` in Chrome, click the Start button, pick the tab playing audio, and check **"Share tab audio"**.

### Roadmap

- **Bidirectional Speaking Mode**: Speak Japanese into your microphone and stream real-time translated audio (English, Korean, Chinese, Spanish, French, German) with a large copyable teleprompter card and selectable output devices (`setSinkId`) for virtual audio routing.

---

## 注意事項 / Notes

- **API 利用料 / API Usage**：翻訳には利用者自身の `GEMINI_API_KEY`（Google AI Studio 無料枠、または有料／クレジット枠）を使用します。キー文字列は画面・ログ・リポジトリへ一切出力・保存しません。
- **利用範囲 / Terms & Consent**：個人視聴を目的に、各配信プラットフォームの規約およびお住まいの地域の法令（録音や同意に関するルールなど）を守ってご利用ください。
- **ライセンス / License**：MIT License（詳細は [LICENSE](LICENSE) を参照）。
