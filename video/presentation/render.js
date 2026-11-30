// node render.js tl.json out.mp4 start end fps   (frames [start,end) piped to ffmpeg)  |  node render.js tl.json --stills t1,t2,... outdir
const { chromium } = require('playwright'); const fs = require('fs'); const { spawn } = require('child_process'); const path = require('path');
(async () => {
  const tl = JSON.parse(fs.readFileSync(process.argv[2])); const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await pg.goto('file://' + path.resolve(__dirname, 'present.html')); await pg.evaluate(t => window.init(t), tl);
  if (process.argv[3] === '--stills') {
    const ts = process.argv[4].split(',').map(Number); const od = process.argv[5]; fs.mkdirSync(od, { recursive: true });
    for (const t of ts) { await pg.evaluate(t => window.render(t), t); await pg.screenshot({ path: `${od}/t${t.toFixed(2)}.png` }); }
    await b.close(); return;
  }
  const out = process.argv[3], fps = +process.argv[6] || 30, f0 = +process.argv[4], f1 = +process.argv[5];
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
    '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-profile:v', 'high', '-level:v', '4.1', '-r', String(fps), out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = f0; f < f1; f++) {
    await pg.evaluate(t => window.render(t), f / fps);
    const buf = await pg.screenshot({ type: 'png' });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 600 === 0) console.error(`[${path.basename(out)}] frame ${f}/${f1}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
})();
