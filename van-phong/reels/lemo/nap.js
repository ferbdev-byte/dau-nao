// Nạp bộ vẽ Lemo Mid-century Cartoon (mô-đun ES) thành biến chung cho thu-vien.js, vốn là script thường (B115).
// index.html nạp tệp này dạng type="module"; REEL.init() chờ hai biến này có rồi mới vẽ khung đầu.
import * as TOON from './toon.js';
import * as SCRAPOO from './scrapoo.js';

globalThis.TOON = TOON;
globalThis.SCRAPOO = SCRAPOO;
