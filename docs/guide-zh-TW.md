# Peak Verify 0.1.1 操作手冊

**實驗性工具，僅供教學與初步研究。** 請先閱讀[中英文免責聲明](../DISCLAIMER.md)。結果不代表安全、合規或專業認證。

## 第一次使用

1. 將整份程式解壓縮，使用瀏覽器開啟 PeakVerify.html。電腦不必安裝 Python，也不需要登入。手機若只顯示檔案預覽且按鈕無反應，請改用可執行本機 HTML 的瀏覽器或電腦。
2. 預設四筆合成資料都應相符。按「含錯範例」後，A3 會變成超差。第三筆有 2,000 N，受力面積為 100 mm²，填報 2 MPa，與重算的 20 MPa 相差 18 MPa。
3. 把 A3 最後一欄的 2 改回 20，按「重新核對」。請保留原始紀錄，查清楚錯誤原因後再修正正式資料。
4. 「匯出結果 JSON」可保存網頁檢算摘要。網頁不會保存輸入，重新整理即清除。若需保存原檔、重繪圖及可核對的指紋，使用下方 Python 版。

## 準備 CSV

下載範例或複製 examples/load.csv。第一行保留英文欄名，儲存成 UTF-8、使用半形逗號、不含千分位或單位字串。每檔 1 至 500 筆，上限 1,000,000 位元組。網頁版採無引號簡式格式。數字最長 32 字元，非零數值的絕對值需大於等於 10⁻¹² 且小於 10¹³。

| 欄位 | 含義 | A1 |
|---|---|---|
| case | 不重複代號，英數、底線或短橫線，至多 32 字元 | A1 |
| force_N | 軸向力，可有正負，單位 N | 1000 |
| area_mm2 | 截面積，須為正值，單位 mm² | 100 |
| u_force_N | 力的標準不確定度，非負，單位 N | 6 |
| u_area_mm2 | 面積的標準不確定度，非負，單位 mm² | 0.8 |
| reported_MPa | 填報的平均正應力，單位 MPa | 10 |

不確定度未知時，請勿填零冒充已知。批次範例假定力與面積互不相關。如果相關性不可忽略，請改用「不確定度」頁籤，另填相關係數。以 A1 為例，兩項不確定度對結果的貢獻大小為 0.06 和 0.08 MPa，平方相加後開根號得到 0.10 MPa。

**容差與量測不確定度分開看。** 本範例的容差 0.005 MPa 僅用來比對填報與計算值，假設填報至小數點後兩位。請勿視為工程規範、量測允收標準或材料強度判定。

## 十項功能與範圍

| 功能 | 使用方法 | 限制 |
|---|---|---|
| 量綱比對 | dimension | 比對等式兩側的單位式，不解析整篇數學公式 |
| 單位換算 | convert 或網頁 | 僅乘法比例，未含攝氏溫標位移 |
| 數值誤差 | compare | 與給定參考數值比對，不證明參考值本身正確 |
| 不確定度 | ratio、propagate 或網頁 | 一階近似，通用梯度模式只處理獨立輸入 |
| 來源追溯 | audit | 保存輸入快照、工具版號及指紋，不推斷數據作者 |
| DOI | doi | 預設只驗格式，另加 --online 才查 Crossref |
| 計算重現 | verify | 本版內建一種 CSV 試驗流程 |
| 圖表核對 | verify | 重新產生並逐位元組核對本工具建立的 SVG |
| 常數版本 | constant | 提供 SI-2019 七個定義常數及 IAU-2012-B2 天文單位，尚非完整天文常數表 |
| 完整性 | verify --anchor | 需另外妥善保存原始指紋，不能取代數位簽章 |

## Python 版操作

電腦有 Python 3.10 以上即可。Windows 在解壓縮後含 README.md 的目錄開啟 PowerShell，依序執行下列指令。其他平台可將 py 改為 python3。

```powershell
py -m peakverify audit examples/load.csv output/trial1
py -m peakverify verify output/trial1
py -m peakverify convert 72 km/h m/s
py -m peakverify dimension "N/mm^2" MPa
py -m peakverify ratio 1000 100 6 0.8 --rho 0
```

執行 audit 後，請把 manifest_sha256 的 64 字元數值另存於可信位置。再次核驗時可使用下列格式，將 DIGEST 換成剛才的值。

```powershell
py -m peakverify verify output/trial1 --anchor DIGEST
```

- reproducible 為 true 代表能從目錄中的 CSV 重現這組輸出。
- numeric_pass 為 true 代表填報值均在示範容差內。
- anchor_matches 為 null 代表未提供外部指紋。
- warnings 大於 0 代表分母接近零，需覆核線性近似。
- 無論結果為何，資料有出入時請回查原始紀錄，勿直接覆寫。重做請選新的輸出目錄。

目錄內含輸入檔副本。切勿把私人試驗檔、報告、姓名、聯絡資料或服務密鑰放入公開儲存庫。
