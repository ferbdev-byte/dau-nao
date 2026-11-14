# -*- coding: utf-8 -*-
"""Thợ đọc chữ trong ảnh và bản scan, chạy thành một tiến trình riêng để máy chủ không gánh mô hình nhận dạng.

Nhận mỗi dòng trên stdin là một yêu cầu JSON {"p": đường dẫn, "trang": số trang tối đa}; trả mỗi dòng trên stdout là {"chu": "..."}
hoặc {"loi": "..."}. Mô hình nạp một lần ở yêu cầu đầu tiên.

Hai bộ máy, chọn bằng tham số dòng lệnh:
- easy: EasyOCR tiếng Việt, chạy bằng Python của môi trường riêng app\\ocr-vi. Đọc đúng dấu tiếng Việt.
- paddle: PaddleOCR, dùng khi chưa có môi trường riêng. Đọc đúng số và mã nhưng làm rơi nhiều dấu tiếng Việt."""
import json
import os
import sys

os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')
MAY = []
DUOI_PDF = '.pdf'


def xep_dong(o):
    """EasyOCR trả từng cụm chữ kèm khung, thứ tự lộn xộn. Xếp lại thành dòng: cụm nào cao ngang nhau thì cùng dòng, trong dòng đi từ trái sang.
    o: [(x trái, y giữa, chiều cao, chữ)]. Trả về các dòng chữ."""
    o = sorted(o, key=lambda c: c[1])
    dong, ra = [], []
    for c in o:
        if dong and abs(c[1] - sum(x[1] for x in dong) / len(dong)) > 0.6 * max(c[2], dong[-1][2]):
            ra.append(' '.join(x[3] for x in sorted(dong)))
            dong = []
        dong.append(c)
    if dong:
        ra.append(' '.join(x[3] for x in sorted(dong)))
    return ra


def trang_pdf(p, trang):
    import numpy
    import pypdfium2
    pdf = pypdfium2.PdfDocument(p)
    try:
        for i in range(min(len(pdf), trang)):
            yield numpy.array(pdf[i].render(scale=2).to_pil().convert('RGB'))
    finally:
        pdf.close()


def doc_easy(p, trang):
    if not MAY:
        import easyocr
        MAY.append(easyocr.Reader(['vi', 'en'], gpu=False, verbose=False))
    if p.lower().endswith(DUOI_PDF):
        nguon = trang_pdf(p, trang)
    else:
        import numpy
        from PIL import Image
        with Image.open(p) as im:              # tự mở bằng PIL: đường dẫn có dấu tiếng Việt thì OpenCV trên Windows không mở được
            nguon = [numpy.array(im.convert('RGB'))]
    chu = []
    for anh in nguon:
        kq = [(min(pt[0] for pt in k), (min(pt[1] for pt in k) + max(pt[1] for pt in k)) / 2.0, max(pt[1] for pt in k) - min(pt[1] for pt in k), t)
              for k, t, diem in MAY[0].readtext(anh, detail=1, paragraph=False) if diem >= 0.3 and t.strip()]
        chu.extend(xep_dong(kq))
    return '\n'.join(chu)


def doc_paddle(p, trang):
    if not MAY:
        from paddleocr import PaddleOCR
        # enable_mkldnn=False: bản paddle 3.3 trên CPU lỗi "ConvertPirAttribute2RuntimeAttribute" khi bật oneDNN (gặp ngày 14/11/2026)
        MAY.append(PaddleOCR(lang='vi', use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, enable_mkldnn=False))
    chu = []
    for i, kq in enumerate(MAY[0].predict(p)):
        if i >= trang:
            break
        d = kq.json.get('res', kq.json) if hasattr(kq, 'json') else kq
        chu.extend(str(t) for t, diem in zip(d.get('rec_texts') or [], d.get('rec_scores') or []) if diem >= 0.5)
    return ' '.join(chu)


def main():
    doc = doc_easy if sys.argv[1:2] == ['easy'] else doc_paddle
    ra = sys.stdout
    sys.stdout = sys.stderr                    # thư viện in gì thì đi vào stderr, không lẫn vào câu trả lời
    for dong in sys.stdin:
        try:
            y = json.loads(dong)
            tl = {'chu': doc(y['p'], int(y.get('trang', 3)))}
        except Exception as e:                 # một file hỏng không làm thợ chết
            tl = {'loi': '%s: %s' % (type(e).__name__, e)}
        ra.write(json.dumps(tl, ensure_ascii=True) + '\n')
        ra.flush()


if __name__ == '__main__':
    main()
