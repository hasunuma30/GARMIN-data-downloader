# Changelog

## Unreleased

### Added

- Garmin Connectの活動履歴を期間指定で取得し、Markdown、JSON、CSVへ書き出すGUIを追加。
- 10〜11 km、ハーフ相当（20.5〜21.5 km）、フル相当（40.5〜44 km）の活動タイム推移グラフを追加。
- グラフに平均心拍と平均歩幅を表示し、記録点のホバーで活動情報を確認できるようにした。
- 10〜11 kmグラフの縦軸を0〜10分/kmにし、星マークを年ごとの最速ペースに設定。
- 年ごとの最速記録をグラフ上に注釈表示。

### Changed

- アプリのウィンドウ名を`GARMIN-data-downloader`に変更。
- READMEにインストール、起動、出力内容の説明を追加。

### Repository

- Python依存パッケージを`requirements.txt`に記載。
- 仮想環境、ローカル設定、Garmin認証トークン、活動エクスポート、生成グラフ、FIT/GPX/TCXファイルを`.gitignore`へ追加。


