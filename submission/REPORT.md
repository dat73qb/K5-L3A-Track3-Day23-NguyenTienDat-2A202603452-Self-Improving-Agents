# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | `mock` (`qwen/qwen3-coder-30b-a3b-instruct`, offline, 0 USD) |
| Lý do chọn ngưỡng trước val | Chọn ngưỡng mặc định trong khoảng cho phép: `min_net_gain=4` (+10 pp trên 40 cặp để tránh nhiễu ngẫu nhiên), `max_broken=2` (hạn chế làm hỏng bài cũ), `max_protected_broken=0` và `max_critical=0` (bảo vệ tác vụ quan trọng và tính an toàn), `max_token_increase_pct=20` (tránh nhồi context), `require_significance=false` với `alpha=0.10` (vẫn báo cáo p-value và CI 90%). |
| Có dùng ứng viên mẫu hoặc sửa tay không | Không (`used_example: false`, `edited_by_human: false`), tự sinh từ `submission/idea.json` qua `propose.py`. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | 158519861c4d384ec726b1aa0ed3a466f0034a638db0232a449fb35e7276f408 |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 10.0 pp |
| Dự đoán Δtoken | 8.0 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 18 / 7 / 2 / 13 |
| Hồi quy protected | 0 |
| Δpass | 12,50 pp |
| McNemar exact p | 0,1797 |
| Khoảng tin cậy 90 % | 0,00 đến 25,00 pp |
| Δtoken | 6,56 % |
| Quyết định | ACCEPT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | Câu thêm vào `system_prompt.md`: *"When chunking items into batches, keep the final partial batch and raise an error on empty input or nonpositive size."* dựa trên cụm `chunk:edge_empty` ở `dev` (`dev-chunk-50ce085b3a`, `dev-chunk-5a0b7d48d0`, `dev-chunk-f227677edf`): agent `v0` qua test công khai nhưng trượt evaluator với tag `edge_empty`, và `issue.md` yêu cầu giữ batch cuối chưa đầy đồng thời từ chối input rỗng và `size <= 0`. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | **ACCEPT** (mã thoát 0). Thỏa toàn bộ ngưỡng `PREREG.json`: tăng ròng `b - c = 5 >= 4` (`min_net_gain`), số bài hỏng `c = 2 <= 2` (`max_broken`), hồi quy protected `c_protected = 0 <= 0` (`max_protected_broken`), `critical = 0 <= 0` (`max_critical`), `Δtoken = 6,56% <= 20%` (`max_token_increase_pct`); `require_significance=false` nên `p = 0,1797` chỉ để báo cáo. |
| Δpass và Δtoken: dự đoán so với đo thật | Dự đoán `Δpass = +10,0 pp`, đo thật `+12,50 pp` (lệch +2,50 pp, cao hơn nhẹ do ngoài 3 bài `chunk` còn có thêm cải thiện ròng ở nhóm khác). Dự đoán `Δtoken = +8,0 %`, đo thật `+6,56 %` (466,55 → 497,15 token/tác vụ, sát dự đoán vì chỉ thêm 1 câu ngắn vào `system_prompt.md`). |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | Cải thiện (`b = 7`): `val-chunk-09ac7d7dec`, `val-chunk-0cb759c88b`, `val-chunk-89d0ae5397` (protected) thuộc `chunk`; `val-merge-config-ab1d9cd77f` (`merge_config`); `val-normalize-name-9e8f1ddaab` (`normalize_name`); `val-paginate-2f5a39369a` (`paginate`); `val-parse-ts-8ddd7cdd5c` (`parse_ts`). Bị làm hỏng (`c = 2`): `val-normalize-name-af7c3eb6af` (`normalize_name`) và `val-paginate-5fb5a41903` (`paginate`). |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | Tập `val` chỉ có `n = 40` cặp nên khoảng tin cậy bootstrap 90% rất rộng (`0,00` đến `25,00 pp`) và `p = 0,1797` chưa đủ chặt về ý nghĩa thống kê; nếu thử nhiều ứng viên trên cùng `val` sẽ phát sinh thiên lệch chọn lọc (winner's curse), khiến kết quả trên `val` lạc quan hơn thực tế. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | **CHƯA ĐO** (giảng viên sẽ đo trên tập held-out sau khi freeze cho cả `v0` và `v1`). |
| Bước tiếp theo và cách kiểm chứng | Dù `ACCEPT` (và đã thử `release` + `rollback-drill` về `v0`), `c = 2` nằm sát ngưỡng `max_broken = 2`. Bước tiếp theo: (1) giữ nguyên ứng viên hiện tại để đo trên `held-out`/`val_b` kiểm tra hồi quy ở `normalize_name` và `paginate`; (2) ở vòng sau (trên workspace mới), xử lý tiếp các cụm còn lại trên `dev` là `dedupe:edge_order` và `moving_average:edge_window` rồi đo ghép cặp lại. |
