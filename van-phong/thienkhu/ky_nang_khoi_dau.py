# -*- coding: utf-8 -*-
"""B81: bộ kỹ năng khởi đầu "Hệ thống soạn" cho kho kỹ năng công ty (quy tắc thuần, không đụng đĩa hay mạng).

Mỗi vai một kỹ năng (VAI), thêm một kỹ năng cho việc mua phế liệu. Máy chủ đặt chúng vào thư viện ở trạng thái chờ sếp xem; sếp Giữ, Sửa hay Bỏ
trên Bàn Việc. Chỗ cần mẫu thật của công ty ghi [CẦN CUNG CẤP: ...]. Không soạn kỹ năng về lương, nhân sự, pháp lý cá nhân, không kỹ năng xoá file
(cam)."""
from . import kho_ky_nang as kkn, thoi_quen as tq

VAI = ('hop-dong', 'giay-to', 'cong-no', 'hoa-don', 'bao-cao', 'ke-toan')

_BO = (
    ('hop-dong-doc-va-tom-tat', 'Đọc một hợp đồng mua bán, tóm tắt bên mua, bên bán, hàng, giá, hạn giao và các điều cần để ý.', '''
1. Đọc hết hợp đồng trước khi viết.
2. Ghi một bảng ngắn: tên hai bên, hàng hoá, số lượng, đơn giá, hạn giao, hạn trả tiền.
3. Liệt kê điều khoản khác mẫu của công ty. [CẦN CUNG CẤP: mẫu hợp đồng mua bán chuẩn của công ty]
4. Chỗ nào thiếu hay mờ thì ghi "Cần hỏi lại", không tự đoán.
5. Chỉ tóm tắt và chỉ ra chỗ cần xem. Người phụ trách quyết định ký hay không.'''),
    ('giay-to-dat-ten-va-xep', 'Đặt tên và xếp giấy tờ mới theo quy tắc của công ty: loại giấy, ngày, đối tác.', '''
1. Xem giấy tờ là loại gì: hợp đồng, hoá đơn, phiếu cân, biên bản, báo giá.
2. Đặt tên theo khuôn: loại, ngày (năm tháng ngày), đối tác. [CẦN CUNG CẤP: quy tắc đặt tên file của công ty]
3. Gợi ý thư mục nên để. Không đổi tên hay chuyển file khi người dùng chưa đồng ý.
4. Giấy tờ không rõ loại thì hỏi lại người dùng.'''),
    ('cong-no-doi-chieu', 'Đối chiếu công nợ với một khách hay nhà cung cấp: số đầu kỳ, phát sinh, đã trả, còn nợ.', '''
1. Lấy số đầu kỳ, các lần mua bán trong kỳ và các lần đã trả.
2. Lập bảng đối chiếu: ngày, chứng từ, phát sinh, đã trả, còn lại.
3. Dòng nào lệch với sổ của đối tác thì đánh dấu và ghi lý do có thể.
4. Soạn thư nhắc đối chiếu theo mẫu. [CẦN CUNG CẤP: mẫu thư đối chiếu công nợ của công ty]
5. Không tự gửi thư. Người phụ trách đọc lại rồi gửi.'''),
    ('hoa-don-kiem-tra', 'Kiểm một hoá đơn nhận về: thông tin bên bán, mã số thuế, hàng, đơn giá, thuế suất, tổng tiền.', '''
1. So tên, mã số thuế, địa chỉ bên bán với hợp đồng hay đơn hàng.
2. Cộng lại từng dòng hàng, so với tổng trên hoá đơn.
3. Xem thuế suất có đúng loại hàng không. [CẦN CUNG CẤP: bảng thuế suất các mặt hàng công ty hay mua]
4. Ghi các chỗ sai hay thiếu thành danh sách ngắn để người phụ trách hỏi lại bên bán.'''),
    ('bao-cao-tuan', 'Soạn báo cáo tuần ngắn: việc đã xong, việc đang làm, việc trễ, số liệu chính.', '''
1. Gom các việc trong tuần theo ba nhóm: đã xong, đang làm, trễ hạn.
2. Mỗi việc một dòng: tên việc, người làm, hạn.
3. Thêm số liệu chính của tuần. [CẦN CUNG CẤP: các số liệu sếp muốn xem mỗi tuần]
4. Viết lời thường, câu ngắn, không quá một trang.'''),
    ('ke-toan-phieu-thu-chi', 'Kiểm phiếu thu, phiếu chi: số tiền bằng số và bằng chữ, người nộp hay nhận, lý do, chữ ký.', '''
1. So số tiền bằng số với số tiền bằng chữ.
2. Xem đủ người lập, người nộp hay người nhận, lý do, ngày.
3. So với chứng từ đi kèm (hoá đơn, phiếu cân, hợp đồng).
4. Ghi các phiếu thiếu hay lệch thành danh sách. [CẦN CUNG CẤP: mẫu phiếu thu chi của công ty]
5. Không sửa số trên phiếu. Người phụ trách sửa.'''),
    ('mua-phe-lieu-phieu-mua', 'Lập phiếu mua phế liệu từ phiếu cân: loại hàng, khối lượng, trừ tạp chất, đơn giá, thành tiền.', '''
1. Lấy từ phiếu cân: ngày, biển số xe, cân tổng, cân bì, khối lượng hàng.
2. Trừ tạp chất theo quy định. [CẦN CUNG CẤP: tỉ lệ trừ tạp chất theo từng loại phế liệu]
3. Lấy đơn giá theo bảng giá trong ngày. [CẦN CUNG CẤP: bảng giá mua phế liệu đang dùng]
4. Tính thành tiền, ghi rõ cách tính trên phiếu.
5. Số nào không chắc thì ghi "Cần kiểm lại" để người phụ trách xem.'''),
)


def bo():
    """[(tên, {'SKILL.md': chữ})] của bộ khởi đầu."""
    return [(ten, {'SKILL.md': '---\nname: %s\ndescription: %s\n---\n\n# %s\n\nHệ thống soạn sẵn, sếp xem lại trước khi dùng.\n%s\n' % (ten, mo_ta, ten, than)})
            for ten, mo_ta, than in _BO]


def cam(tep):
    """Lý do không được soạn vào kho (chủ đề lương, nhân sự, pháp lý cá nhân; kỹ năng xoá file), hay '' khi được."""
    chu = '\n'.join(str(v) for v in (tep or {}).values())
    if tq.nhay_cam(chu):
        return 'Chủ đề nhạy cảm (lương, nhân sự, pháp lý cá nhân): hệ thống không soạn.'
    if any(': xoá file (' in x for x in kkn.quet(tep)):
        return 'Kỹ năng xoá file: hệ thống không soạn.'
    return ''
