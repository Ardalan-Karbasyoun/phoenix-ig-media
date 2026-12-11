import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, Solid} from 'remotion';
import {lightLeak} from '@remotion/effects/light-leak';
import tl from '../public/timeline.json';

const NOSUB = new Set(['hook', 'moral', 'skip']);
const GOLD = '#FFC83D';
const isNum = (w: string) => /[$%]|\d/.test(w);

const font = `@font-face{font-family:PB;src:url(${staticFile('Poppins-Bold.ttf')});font-weight:700;}`;

type Word = {w: string; s: number; e: number};
type Page = {words: Word[]; s: number; e: number; spk: string};

// Split each spoken line into short caption pages (max 3 words), timing each word by its length.
const pages: Page[] = [];
for (const g of tl.segs as any[]) {
  if (NOSUB.has(tl.types[g.scene])) continue;
  const ws = String(g.show).split(/\s+/).filter(Boolean);
  const weights = ws.map((w) => w.length + 2);
  const tot = weights.reduce((a, b) => a + b, 0);
  let t = g.start;
  const words: Word[] = ws.map((w, i) => {
    const d = ((g.end - g.start) * weights[i]) / tot;
    const o = {w, s: t, e: t + d};
    t += d;
    return o;
  });
  const SHORT = /^(a|an|the|to|of|in|on|at|and|or|for|my|is|i|it)$/i;
  let chunk: Word[] = [];
  const flush = () => { if (chunk.length) pages.push({words: chunk, s: chunk[0].s, e: chunk[chunk.length - 1].e, spk: g.spk}); chunk = []; };
  words.forEach((w, i) => {
    chunk.push(w);
    const end = /[.,?!:]$/.test(w.w);
    const last = chunk[chunk.length - 1].w.replace(/[^A-Za-z]/g, '');
    if (end || (chunk.length >= 3 && !(SHORT.test(last) && i < words.length - 1)) || chunk.length >= 4) flush();
  });
  flush();
}

const CaptionPage: React.FC<{p: Page}> = ({p}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = p.s + frame / fps;
  const pop = spring({frame, fps, config: {damping: 14, stiffness: 180}});
  return (
    <AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', paddingTop: 300}}>
      {p.spk !== 'N' && (
        <div style={{fontFamily: 'PB', fontSize: 34, letterSpacing: 4, color: '#1b1b1b', background: GOLD, borderRadius: 40,
          padding: '6px 26px', marginBottom: 22, opacity: interpolate(frame, [0, 6], [0, 1], {extrapolateRight: 'clamp'})}}>{p.spk}</div>
      )}
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '0 26px', maxWidth: 960,
        scale: interpolate(pop, [0, 1], [0.7, 1]), translate: `0px ${interpolate(pop, [0, 1], [40, 0])}px`}}>
        {p.words.map((w, i) => {
          const active = t >= w.s && t < w.e + 0.05;
          const k = spring({frame: frame - Math.round((w.s - p.s) * fps), fps, config: {damping: 12, stiffness: 220}});
          const num = isNum(w.w);
          return (
            <span key={i} style={{fontFamily: 'PB', fontSize: num ? 112 : 96, lineHeight: 1.15, textTransform: 'uppercase',
              color: num || active ? GOLD : '#ffffff', scale: active ? interpolate(k, [0, 1], [1, 1.12]) : 1,
              WebkitTextStroke: '10px #111', paintOrder: 'stroke fill',
              textShadow: '0 10px 30px rgba(0,0,0,.55)'}}>{w.w}</span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const Leak: React.FC<{seed: number}> = ({seed}) => {
  const frame = useCurrentFrame();
  const {durationInFrames, width, height} = useVideoConfig();
  return (
    <AbsoluteFill style={{mixBlendMode: 'screen', opacity: 0.85}}>
      <Solid width={width} height={height} color="black"
        effects={[lightLeak({seed, hueShift: 25, progress: interpolate(frame, [0, durationInFrames - 1], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})})]} />
    </AbsoluteFill>
  );
};

// Small whip zoom on every scene cut so cuts feel edited, not static.
const BG: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  let z = 1;
  for (const s of tl.scenes.slice(1)) {
    const d = t - s.start;
    if (d > -0.12 && d < 0.35) z += interpolate(d, [-0.12, 0, 0.35], [0, 0.06, 0], {easing: Easing.out(Easing.cubic)});
  }
  return (
    <AbsoluteFill style={{scale: z}}>
      <OffthreadVideo src={staticFile('bg.mp4')} muted />
    </AbsoluteFill>
  );
};


// "STEP 2 OF 3" badge, top right, like the step counters in top tutorial Reels (Ardalan, Dec 10, 2026).
const steps: {n: number; start: number; sceneEnd: number}[] = (tl as any).steps || [];
const TOTAL = steps.reduce((m, s) => Math.max(m, s.n), 0);
const StepBadge: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (!TOTAL || TOTAL < 2) return null;
  const first = steps[0].start, last = Math.max(...steps.map((s) => s.sceneEnd));
  if (t < first || t > last) return null;
  const cur = steps.filter((s) => s.start <= t + 0.05).reduce((m, s) => Math.max(m, s.n), 0);
  const since = steps.filter((s) => s.n === cur)[0].start;
  const pop = spring({frame: frame - Math.round(since * fps), fps, config: {damping: 11, stiffness: 200}});
  const fade = interpolate(t, [first, first + 0.25, last - 0.3, last], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{alignItems: 'flex-end', justifyContent: 'flex-start', padding: '70px 48px 0 0', opacity: fade}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 16, background: 'rgba(17,17,17,.82)', border: `4px solid ${GOLD}`,
        borderRadius: 26, padding: '12px 26px', scale: interpolate(pop, [0, 1], [0.8, 1]), rotate: '2deg',
        boxShadow: '0 10px 30px rgba(0,0,0,.45)'}}>
        <span style={{fontFamily: 'PB', fontSize: 40, color: '#fff', letterSpacing: 2}}>STEP</span>
        <span style={{fontFamily: 'PB', fontSize: 56, color: GOLD}}>{cur}</span>
        <span style={{fontFamily: 'PB', fontSize: 34, color: '#bbb'}}>OF {TOTAL}</span>
        <div style={{display: 'flex', gap: 8, marginLeft: 6}}>
          {Array.from({length: TOTAL}).map((_, i) => (
            <div key={i} style={{width: 16, height: 16, borderRadius: 8, background: i < cur ? GOLD : 'rgba(255,255,255,.25)'}} />
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const Reel: React.FC = () => {
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <style>{font}</style>
      <BG />
      {pages.map((p, i) => (
        <Sequence key={i} from={Math.round(p.s * fps)} durationInFrames={Math.max(1, Math.round((p.e - p.s) * fps))} layout="none">
          <CaptionPage p={p} />
        </Sequence>
      ))}
      {tl.scenes.slice(1).map((s: any, i: number) => (
        <Sequence key={'l' + i} from={Math.round((s.start - 0.4) * fps)} durationInFrames={Math.round(0.8 * fps)}>
          <Leak seed={i + 3} />
        </Sequence>
      ))}
      <StepBadge />
      <Audio src={staticFile('audio.wav')} />
    </AbsoluteFill>
  );
};
