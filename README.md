# GARMIN-data-downloader

Garmin Connectの活動履歴を取得し、ChatGPTに添付しやすいMarkdown、詳細JSON、CSVで保存するWindows向けPython GUIです。活動履歴から10〜11 km、ハーフマラソン相当、フルマラソン相当のタイム推移グラフも作成できます。

## 起動方法

Python 3.12以降をインストールして、このフォルダでPowerShellを開きます。次のコマンドは、このPCのPython 3.12にライブラリをユーザー単位で入れ、同じPythonでアプリを起動します。

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m pip install --user -r requirements.txt
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" .\garmin_chat_export.py
```

GUIにGarmin Connectのメールアドレス、パスワード、取得期間、保存先を入力します。ChatGPTに共有する場合は `garmin_activities_for_chatgpt.md` を添付してください。個別の元データも必要な分析では `garmin_activities.json` を使えます。「10〜11 km」は10.0〜11.0 km、「ハーフ」は20.5〜21.5 km、「フル」は40.5〜44.0 kmのランニング記録を日付順に表示します。グラフ画像はそれぞれ `garmin_10k_trend.png`、`garmin_half_marathon_trend.png`、`garmin_full_marathon_trend.png` に保存します。各グラフに平均心拍、平均歩幅（cm）の推移を表示します。10〜11 kmの縦軸は0〜10分/kmで、下から上に時間が増えます。星は年ごとの最速ペースを示し、総時間はカーソルを合わせた時に表示します。ハーフとフルの縦軸は活動時間です。点にカーソルを合わせると、その活動の日付、名前、タイム、距離、心拍、歩幅を表示します。値がGarminから取得できない活動では、その指標の点を表示しません。取得期間を広げて全期間の記録を含めると、長い推移を確認できます。

ログイン用トークンはチェックを入れた場合に `%APPDATA%\Garmin Chat Export\tokens` に保存されます。チェックを外すと保存しません。パスワード自体はアプリが終了するまでメモリ上に保持し、取得後に入力欄を消去します。

## 取得内容

指定期間内の活動履歴を取得します。JSONには距離、時間、心拍、ペース、高度などのよく使う列と、Garminが返した元の活動項目を含めます。項目は活動やデバイスによって異なります。グラフは各距離範囲内にある活動の実測時間を表示します。距離やタイムの推定・補正は行いません。

## 接続について

データ取得にはコミュニティ製の `garminconnect` Pythonクライアントを使います。Garminの公式APIではなく、Garmin Connectのログイン画面やAPIの変更で動作しなくなる場合があります。認証情報の送信先はGarminのログインサービスです。


