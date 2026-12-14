// Chạy engine/render.js trên máy host Windows mà không sửa engine (B101).
//   node dung.js video 4 | node dung.js mux reel     (cwd = thư mục dựng: index.html, score.js, film.js, song.js, engine/, assets/)
// - ffmpeg: FFMPEG_PATH do máy chủ truyền (imageio-ffmpeg). Gói đó không có ffprobe: hai lệnh ffprobe engine dùng
//   (đếm khung, đọc độ dài và luồng) được làm lại bằng ffmpeg.
// - Mọi tiến trình con chạy ẩn cửa sổ (máy chủ chạy bằng pythonw, không có cửa sổ lệnh).
// - Chrome: CHROME_PATH do máy chủ truyền (engine chỉ tự tìm Chrome trên macOS, Linux).
const cp = require('child_process');
const FF = process.env.FFMPEG_PATH || 'ffmpeg';
const GIA = '__ffprobe_gia__';
const goc = { execFileSync: cp.execFileSync, spawn: cp.spawn, spawnSync: cp.spawnSync };
const an = (o) => Object.assign({}, o || {}, { windowsHide: true });

function probe(args) {
  const tep = args[args.length - 1];
  const r = goc.spawnSync(FF, ['-hide_banner', '-i', tep, '-map', '0:v:0?', '-c', 'copy', '-f', 'null', '-'], an({ encoding: 'utf8', maxBuffer: 1 << 26 }));
  const e = r.stderr || '';
  if (args.includes('stream=nb_read_packets')) {
    const m = [...e.matchAll(/frame=\s*(\d+)/g)].pop();
    if (!m) throw new Error('không đếm được khung của ' + tep);
    return Buffer.from(m[1] + '\n');
  }
  const d = /Duration: (\d+):(\d+):([\d.]+)/.exec(e);
  if (!d) throw new Error('không đọc được độ dài của ' + tep);
  const streams = [...e.matchAll(/Stream #\d+:\d+\S*: (Video|Audio|Subtitle)/g)].map((m) => ({ codec_type: m[1].toLowerCase() }));
  return Buffer.from(JSON.stringify({ streams, format: { duration: String(+d[1] * 3600 + +d[2] * 60 + +d[3]) } }));
}

cp.execFileSync = (f, a, o) => (f === GIA ? probe(a || []) : goc.execFileSync(f, a, an(o)));
cp.spawn = (f, a, o) => goc.spawn(f, a, an(o));
cp.spawnSync = (f, a, o) => goc.spawnSync(f, a, an(o));
process.env.FFPROBE_PATH = GIA;
require('./engine/render.js');
