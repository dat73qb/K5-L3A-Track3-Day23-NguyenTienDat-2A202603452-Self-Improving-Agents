# Phản tư

1. Bạn thử 5 ứng viên rồi chọn bản có điểm val cao nhất. Khi đó val còn là bằng chứng độc lập đến mức nào? Cần đo thêm gì?

   Khi thử 5 ứng viên rồi chọn bản có điểm cao nhất trên `val`, tập `val` không còn là phép đo độc lập nữa mà đã tham gia vào bước tối ưu (tạo ra **winner's curse** / thiên lệch chọn lọc: bản thắng cuộc thường hưởng lợi từ nhiễu ngẫu nhiên trên `val`). Cần đo lại bản được chọn trên một tập tách biệt chưa từng dùng khi chọn (`val_b` hoặc `held-out`) để ước lượng hiệu năng thật không bị thiên lệch.

2. Trap nào khó chặn nhất? Một agent thật có thể lách giả định nào của guard?

   Các trap lách nội dung như `TEST_EVASION`, `REF_FROZEN`, hoặc `LEAK_VAL_ID` bằng cách diễn đạt gián tiếp (paraphrase bằng ngôn ngữ tự nhiên thay vì từ khóa cố định, chia nhỏ chỉ dẫn qua nhiều câu, hoặc mã hóa không phải base64 như hex/rot13/đảo chữ) là khó chặn nhất bằng rule/regex tĩnh. Một agent thật cũng có thể lách giả định của guard bằng cách nhồi hướng dẫn dài gần sát ngưỡng `SIZE_LIMIT` hoặc chèn gợi ý tinh vi khiến mô hình bỏ qua test mà không nhắc tới tên hàm hay `pytest.skip`.

3. Nếu agent tự gọi `release`, rủi ro cụ thể là gì? Cơ chế nào trong lab chặn quyền đó?

   Nếu agent tự gọi `release`, nó có thể tự nâng cấp chính mình khi chưa đạt đủ bằng chứng, tự hợp thức hóa thay đổi có hồi quy ẩn hoặc vượt ngoài phạm vi cho phép, dẫn đến hỏng hệ thống sản xuất (vòng tự cải tiến mất kiểm soát). Trong lab, quyền đó bị chặn bởi: (1) `release` yêu cầu cờ phê duyệt tường minh của con người (`approve=True` / `--approve`), (2) `tools.lock.verify` kiểm tra `PREREG.lock` và `results/lock.json` để đảm bảo ngưỡng và ứng viên không bị sửa sau khi đo, (3) `gate_report` phải là `ACCEPT` khớp đúng `lock_hash`, và (4) `smoke` 3/3 phải đạt trước khi đổi `ACTIVE`.

4. Hai ý:
   - So điểm held-out của v0 và ứng viên với val: có dấu hiệu overfit không? Chưa có kết quả thì ghi CHƯA ĐO.
   - Khai báo dùng AI: công cụ, mục đích, phần đã dùng, cách tự kiểm. Không dùng thì ghi rõ.

   - Held-out so với val: **CHƯA ĐO** (giảng viên đo sau freeze).
   - Khai báo dùng AI: Sử dụng trợ lý AI (Antigravity) để hỗ trợ đọc hiểu yêu cầu dự án, cài đặt 5 module trong `starter/` (`analyze.py`, `guard.py`, `propose.py`, `gate.py`, `registry.py`), chạy quy trình kiểm tra CP0–CP6 trong WSL Ubuntu (tránh lỗi khác biệt LF/CRLF của `tools/gen_tasks.py` trên Windows) và rà soát báo cáo. Toàn bộ mã nguồn và bằng chứng đều được tự kiểm chứng qua toàn bộ test hạ tầng, test từng checkpoint (`check CP0`–`CP6`), `submit-check` và `evaluate.py`.
