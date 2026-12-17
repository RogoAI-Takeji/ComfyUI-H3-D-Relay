# ComfyUI H3 D Relay

**[配布用 ZIP をダウンロード / Download H3_D_Relay.zip](https://github.com/RogoAI-Takeji/ComfyUI-H3-D-Relay/raw/refs/heads/main/H3_D_Relay.zip)** · [English guide](README.en.md) · [SHA-256](https://github.com/RogoAI-Takeji/ComfyUI-H3-D-Relay/blob/main/SHA256.txt)

老後AIチャンネルの検証で使った D 方式です。P-Image で編集した1枚を MiniMax H3 FL2VA に渡し、5秒ずつ最大6区間をつなぎます。出力は **1024×576、24 fps、最長30秒の無音 MP4** です。

Edit one image with P-Image, then use MiniMax H3 FL2VA to generate up to six 5-second segments. The workflow carries video latents across segment boundaries. Start with one segment to check your setup.

**動画を見ながら試す場合**　17:31 から操作説明、21:45 から5秒テスト、23:15 から6区間の設定、24:48 から完成例です。

上の配布用 ZIP を展開してください。GitHub の「Code → Download ZIP」には配布用 ZIP 自体も含まれます。カスタムノードは一度だけインストールしてください。入力画像・モデル・作例動画は同梱していません。

**最初は「04 / H3 D Start」の segments を 1 にして、5秒だけ試してください。** 配布ファイルの初期値は6（30秒）です。実行する前に、入力画像と2つの文章を自分の素材に合わせます。

## 1　準備

- ComfyUI 0.46.0（Windows、RTX 4060 Ti 16GB）で検証。内蔵のPH3ImageConditioning、MiniMaxH3ImageToVideo、MiniMaxH3SigmaShift、標準サンプラーとPyAVのlibx264が必要です。パッケージにはモデル・入力画像・音声は含みません。
- 展開したフォルダーの中にある ComfyUI-H3-D-Relay のコードを確認し、フォルダーごと ComfyUI/custom_nodes/ の下に置いてください。完成形は ComfyUI/custom_nodes/ComfyUI-H3-D-Relay/__init__.py。すでに同名のフォルダーがあれば上書き前に内容を照合してください。このノードからネットワークへの通信、外部プログラム実行、追加インストールは行いません。
- 同梱の MODELS.txt にある6ファイルを用意してください。モデルの利用条件を各配布元で確認してください。フォルダーを変えている場合はワークフローの各ローダーで選択し直します。OSによりフォルダーの区切り文字も変わります。
- ComfyUIを再起動し、ブラウザーを再読み込み。P_Image_H3_D_30s.json をキャンバスにドラッグするか、ワークフローを開く操作で選びます。

## 2　画像を編集する

1. 左上の01にあるアップロードボタンから、ご自身で使用できる画像を選びます。your_cafe.png は見本のファイル名です。横長16:9推奨。画像はアスペクト比を合わせてから使うと自然です。
2. 02の instruction は変更する内容です。「Edit <Picture 1>. 」に続く英文を置き換えます。例「Edit <Picture 1>. Change only the sweater to a red crew neck knit. Keep the face, hairstyle, posture and background unchanged.」
3. P-Imageは1536×864、seed 3217、Euler、指定シグマ8段階。03のデコード画像はPNG保存とH3の first_frame に分岐。H3に渡すときは前回のPNG経由に合わせて8ビットにそろえます。ファイルの手動読込は不要です。

## 3　動画を作る

1. 04の motion は動き・背景・カメラを指定します。例「summary: A steady camera shot.」に続けて「detailed_description: The subject blinks once and gives a slight nod. Preserve the face, clothing and background. No camera movement.」を改行して入力。元のカフェや人物の具体的な説明を残さないでください。
2. 04の一番下 **segments** を 1 に変更して実行。後続ノードは通過のみ。5秒の出力を再生します。実行中はコンソールの H3 D Relay | start と complete が目印。進捗バーの12ステップが区間ごとに進みます。
3. 問題なければ同じ04の **segments** を 6 に戻し実行。最初の区間から再計算します。区間数は1〜6の整数で変更可能。05の各 **segment** は順番なので、2、3、4、5、6を維持します。seedは4201〜4206、生成後の動作はfixedです。
4. ComfyUIの出力先に H3_D が作られます。H3_D_05s_*.mp4 または H3_D_30s_*.mp4 を確認。編集画像 P_Image_*.png も同じ場所を指定していますが、画像の自動振り分けが有効な環境では別のフォルダーに保存されます。見当たらない場合は出力先で P_Image_ を検索してください。PNGの保存と動画の処理は別の分岐のため、PNGが後から保存されることもあります。MP4ファイル名の末尾は実行ごとに変わります。動画は音声なし、1024×576、24fps。画面にプレイヤーが出ない場合も出力フォルダーを確認してください。

## 4　動画内の「D方式」と同じ処理

- 1区間目はP-Imageの静止画を動画用VAEに入力。動画モデルはFL2VA。12 steps、CFG 1、Euler、simple。中間と終点の指定なし。
- 各回124コマの先頭120コマを採用。119番（0始まり）に対応する時間位置は35。2区間目からは前区間の動画LATENTの位置33、34、35を、−8、−4、0のガイドに設定。先頭の潜在表現をコピーし、先頭のみノイズマスクを0に固定。初期画像の動画用LATENTも再参照します。区間間で次の入力用にピクセル再変換する工程はありません。
- relay ケーブルに参照、直前の内部データ、保存用のコマと設定をまとめています。最後に120×6＝720コマを一度だけMP4に書き出します。位置の計算はこの解像度・長さ用です。ファイルを変えずに使えるのは本設定に限ります。

## 5　困ったとき

- 赤い専用ノードがある → フォルダーが二重になっていないか、起動ログで読み込み失敗がないか確認。ComfyUI本体に必要なH3ノードがあるか確認します。
- Value not in list → 画像モデルと動画モデル、テキストエンコーダー、VAEの各欄を再選択。
- 画像が見つからない → 01で画像を選び直してください。前作の画像や過去の出力は必要ありません。
- メモリー不足 → 他の重い処理を閉じて再試行。segments=1 は時間短縮と動作確認用で、1区間分の必要VRAMは変わりません。6区間は出力用の非圧縮コマだけで約1.2 GiBのメインメモリーを使います。
- 処理を中断すると未完成の区間は保存されません。再起動後の途中再開はできません。モデル・シードが同じでも環境や元画像で結果は変わります。


## 実行時間の目安

検証機では30秒分の処理に約45分かかりました。モデル読み込みの有無や空きメモリーで変わります。

## モデル配布元

各モデルの利用条件は配布元でご確認ください。

| Model | File on Hugging Face |
|---|---|
| P-Image | [p-h3-image_w4a8.safetensors](https://huggingface.co/PrunaAI/P-Image-OSS-Comfy/blob/main/diffusion_models/p-h3-image_w4a8.safetensors) |
| P-Image | [p-h3-image_text_encoder_w4a8.safetensors](https://huggingface.co/PrunaAI/P-Image-OSS-Comfy/blob/main/text_encoders/p-h3-image_text_encoder_w4a8.safetensors) |
| P-Image | [p-h3-image_vae_bf16.safetensors](https://huggingface.co/PrunaAI/P-Image-OSS-Comfy/blob/main/vae/p-h3-image_vae_bf16.safetensors) |
| H3 FL2VA | [minimax_h3_fl2va_pruned_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors) |
| H3 FL2VA | [qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors) |
| H3 FL2VA | [minimax_h3_video_vae_fp16.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/vae/minimax_h3_video_vae_fp16.safetensors) |
