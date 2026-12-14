// NHẠC CỦA REEL (B101): mọi âm thanh đi theo score.js do máy chủ sinh từ kịch bản.   node song.js
// Thể loại, nhịp độ, vòng hợp âm, giai điệu móc lấy từ KB.nhac; tiếng động theo loại cảnh ở từng phách sự kiện (SFX). Không có giọng đọc.
const path = require('path');
const { SR, Bus, reverb } = require('./engine/audio/dsp');
const I = require('./engine/audio/instruments');
const MIX = require('./engine/audio/mix');
const Genre = require('./engine/audio/genres');
const sc = require('./score');
const { BEAT, DURATION, clock, chordAt, placeBar, CANH, SFX, KB } = sc;

const N = Math.ceil(DURATION * SR);
const bus = () => new Bus(N);
const drums = bus(), bass = bus(), pad = bus(), keys = bus(), lead = bus(), brass = bus(), fx = bus(), verb = bus();
const buses = { drums, bass, pad, keys };
const genre = KB.nhac.the_loai;
const bars = CANH[CANH.length - 1].bar1;

// nền nhạc: ô đầu nhẹ (câu hỏi cần nổi), giữa đầy, cảnh "ẦM" ngưng trống, thẻ cuối nhẹ lại
Genre.play(genre, { clock, from: 0, to: 1, chordAt, buses, gain: 0.55, drums: false });
for (const c of CANH) {
  const from = Math.max(1, c.bar0);
  if (from < c.bar1) Genre.play(genre, { clock, from, to: c.bar1, chordAt, buses, gain: c.loai === 'ket' ? 0.6 : c.loai === 'am' ? 0.4 : 0.9, drums: c.loai !== 'am' });
}
// giai điệu móc: marimba ở cảnh kể, kèn đồng ở cảnh chốt và thẻ cuối
const mar = (notes, g) => { for (const n of notes) { lead.addMono(I.marimba(n.midi, { thock: 0.2, seed: n.midi }), n.t, g); verb.addMono(I.marimba(n.midi), n.t, 0.05); } };
mar(placeBar(clock, sc.hook, 0), 0.2);
for (const c of CANH) {
  if (['noi', 'ket', 'dap_an', 'sau', 'dung'].includes(c.loai)) {
    for (const n of placeBar(clock, sc.hook, c.bar0)) { const { L, R } = I.brassNote(n.midi - 12, n.dur * 0.9, { bright: 1, seed: n.midi }); brass.addStereo(L, R, n.t, 0.09); }
  } else if (c.bar1 - c.bar0 >= 2 && c.loai !== 'hook') mar(placeBar(clock, sc.hook, c.bar0 + 1), 0.12);
}
// tiếng động: mỗi phách sự kiện một tiếng hợp với cảnh
const pan = (i) => (i % 2 ? 0.3 : -0.3);
for (const s of SFX) {
  const k = s.k, t = s.t;
  if (k === 'hook') { fx.addMono(I.pop(1800), t + 0.1, 0.7); fx.addMono(I.boing(), t + 0.5, 0.25); }
  else if (k === 'chong') { fx.addMono(I.bwomp(), Math.max(0, t - BEAT), 0.16); fx.addMono(I.thud(120 - s.i * 12, 0.1, 21 + s.i), t, 0.7 + 0.1 * s.i); fx.addMono(I.woodTick(0.8), t, 0.15, pan(s.i)); }
  else if (k === 'am') { fx.addMono(I.subBoom(1.4, 85, 32), t, 0.7); drums.addMono(I.crash(3), t, 0.5); drums.addMono(I.kick({ tail: 0.3, punch: 0.9 }), t, 0.9); }
  else if (k === 'chon') fx.addMono(s.i < 3 ? I.pop(1400 + s.i * 300) : I.woodTick(1 + 0.2 * (s.i - 3)), t, s.i < 3 ? 0.5 : 0.4, pan(s.i));
  else if (k === 'dap_an' || k === 'dung') { if (s.i === 0 || k === 'dung') { fx.addMono(I.ting(88, { seed: 3 }), t, 0.3); fx.addMono(I.ting(93, { seed: 4 }), t + 0.12, 0.25); } }
  else if (k === 'sai') fx.addMono(s.i === 0 ? I.paperFwip() : I.bwomp(), t, s.i === 0 ? 0.3 : 0.35);
  else if (k === 'buoc') fx.addMono(s.i === 0 ? I.whistle(0.3) : I.pop(2000), t, s.i === 0 ? 0.18 : 0.5);
  else if (k === 'sau') fx.addMono(s.i === 0 ? I.noiseSweep(0.5, 600, 5000, { q: 1, pink: true }) : I.ting(96, { seed: 7 }), t, s.i === 0 ? 0.14 : 0.22);
  else if (k === 'ket') fx.addMono(I.pop(2200 + 200 * s.i), t, 0.45);
  else fx.addMono(I.pop(1600), t, 0.4);
}
const am = CANH.find((c) => c.loai === 'am');
if (am) for (const b of [drums, bass, pad, keys, lead, brass]) MIX.gate(b, am.t0 - BEAT * 0.5, am.t0 - 0.005, 0.01); // nín thở trước tiếng ẦM

const room = reverb(verb, { room: 0.5, damp: 0.5 });
const stems = { drums, bass, pad, keys, lead, brass, fx, verb: room };
const GAIN = { drums: 1, bass: 0.8, pad: 0.9, keys: 0.8, lead: 1.4, brass: 2.2, fx: 1.2, verb: 0.4 };
const mix = MIX.mixdown(stems, GAIN, { stemDir: null });
MIX.highpass(mix, 30);
MIX.fadeOut(mix, DURATION - 0.5, DURATION);
const res = MIX.master(mix, 0.8, undefined, { lufs: -14 });
MIX.writeWav(path.join(__dirname, 'out', 'music.wav'), mix);
console.log(`out/music.wav  ${DURATION.toFixed(1)}s  ${res.lufs.toFixed(1)} LUFS  ${genre} ${bars} ô nhịp`);
