# -*- coding: utf-8 -*-
"""Thợ đọc chữ trong ảnh và bản scan, chạy thành một tiến trình riêng để máy chủ không gánh mô hình nhận dạng.

Nhận mỗi dòng trên stdin là một yêu cầu JSON {"p": đường dẫn, "trang": số trang tối đa}; trả mỗi dòng trên stdout là {"chu": "..."}
hoặc {"loi": "..."}. Mô hình (PaddleOCR, tiếng Việt) nạp một lần ở yêu cầu đầu tiên."""
import json
import os
import sys

os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')
MAY = []


def may():
    if not MAY:
        from paddleocr import PaddleOCR
        # enable_mkldnn=False: bản paddle 3.3 trên CPU lỗi "ConvertPirAttribute2RuntimeAttribute" khi bật oneDNN (gặp ngày 14/11/2026)
        MAY.append(PaddleOCR(lang='vi', use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, enable_mkldnn=False))
    return MAY[0]


def doc(p, trang):
    chu = []
    for i, kq in enumerate(may().predict(p)):
        if i >= trang:
            break
        d = kq.json.get('res', kq.json) if hasattr(kq, 'json') else kq
        chu.extend(str(t) for t, diem in zip(d.get('rec_texts') or [], d.get('rec_scores') or []) if diem >= 0.5)
    return ' '.join(chu)


def main():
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
