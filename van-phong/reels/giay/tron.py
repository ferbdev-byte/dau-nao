# -*- coding: utf-8 -*-
"""B243: trộn giọng đọc + nhạc nền + tiếng động thành một tệp WAV bằng mix_master.py của engine explainer-video.
Chạy bằng Python có numpy và scipy (không phải Python của máy chủ):
    python -I -X utf8 tron.py <thư mục engine> <ev.json> <voice.wav> <ra.wav> [kiểu nhạc nền]
Không gọi dòng lệnh của mix_master: nó đẩy giọng trễ 0,25 giây, mà mốc hình bám theo giọng từ giây 0."""
import json
import os
import sys

goc, ev, giong, ra = sys.argv[1:5]
nhac = sys.argv[5] if len(sys.argv) > 5 else 'bento_warm'
sys.path.insert(0, os.path.join(goc, 'core', 'audio'))      # mix_master tự nạp synth_audio cùng thư mục
import mix_master  # noqa: E402

with open(ev, encoding='utf-8') as f:
    d = json.load(f)
kq = mix_master.build_master_mix(duration=d['duration'], out_wav=ra, bgm_style=nhac, bgm_gain=0.28,
                                 events=d['events'], voice_path=giong, voice_offset=0.0)
if not kq.get('hasVoice') or kq.get('sfxCount') != len(d['events']) or abs(kq['duration'] - d['duration']) > 0.01:
    raise SystemExit('bản trộn không khớp: %s' % json.dumps(kq, ensure_ascii=False))
print(json.dumps(kq, ensure_ascii=False))
