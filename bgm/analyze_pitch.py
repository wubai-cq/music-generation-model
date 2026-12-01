# -*- coding: utf-8 -*-
"""Analyze monophonic-ish clips: energy envelope, note events, pitch histogram.

Usage: python analyze_pitch.py <file.wav> [file2.wav ...]
"""
import sys
import wave

import numpy as np

SR = 22050
FRAME = 1024          # ~46ms analysis window for pitch
ENV_FRAME = 512       # ~23ms for energy envelope
NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def load_wav(path):
    with wave.open(path, 'rb') as w:
        assert w.getframerate() == SR, f'{path}: expected {SR}Hz'
        n = w.getnframes()
        raw = w.readframes(n)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def env_rms(x):
    hop = ENV_FRAME
    n = len(x) // hop
    e = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1))
    return e


def detect_f0(seg, sr=SR, fmin=80.0, fmax=1600.0):
    """Autocorrelation pitch of a segment (one f0 value)."""
    seg = seg - seg.mean()
    if np.sqrt((seg ** 2).mean()) < 0.01:
        return None
    corr = np.correlate(seg, seg, 'full')[len(seg) - 1:]
    lag_min = int(sr / fmax)
    lag_max = min(int(sr / fmin), len(corr) - 1)
    if lag_max <= lag_min:
        return None
    peak = np.argmax(corr[lag_min:lag_max]) + lag_min
    if corr[peak] <= 0 or corr[0] <= 0:
        return None
    clarity = corr[peak] / corr[0]
    if clarity < 0.25:
        return None
    return sr / peak


def f0_to_name(f0):
    if f0 is None:
        return None
    midi = 69 + 12 * np.log2(f0 / 440.0)
    m = int(round(midi))
    cents = (midi - m) * 100
    return NOTE_NAMES[m % 12], m // 12 - 1, cents


def analyze(path):
    x = load_wav(path)
    e = env_rms(x)
    peak_e = e.max()
    thr = peak_e * 0.18

    # --- note events from energy envelope ---
    active = e > thr
    events = []
    start = None
    for i, a in enumerate(active):
        if a and start is None:
            start = i
        elif not a and start is not None:
            if (i - start) * ENV_FRAME / SR >= 0.12:
                events.append((start, i))
            start = None
    if start is not None:
        events.append((start, len(active)))

    print(f'== {path}  dur={len(x)/SR:.2f}s  peak={20*np.log10(peak_e+1e-12):.1f}dBFS')
    print(f'   {len(events)} events above 18% peak')

    # --- pitch histogram weighted by event duration ---
    hist = {}
    detail = []
    for s, t in events:
        a, b = s * ENV_FRAME, t * ENV_FRAME
        seg = x[a:b]
        # sample up to 8 frames inside the event
        dur = (b - a) / SR
        best = None
        for off in np.linspace(0, max(0, len(seg) - FRAME - 1), 8):
            f0 = detect_f0(seg[int(off):int(off) + FRAME])
            if f0 is not None:
                best = f0 if best is None else best
        nm = f0_to_name(best) if best else None
        if nm:
            key = nm[0]
            hist[key] = hist.get(key, 0) + dur
            detail.append((a / SR, dur, f'{nm[0]}{nm[1]}+{nm[2]:+.0f}c' if nm else '-'))
        else:
            detail.append((a / SR, dur, '(no f0)'))

    total = sum(hist.values()) + 1e-9
    top = sorted(hist.items(), key=lambda kv: -kv[1])
    print('   pitch-class time share: ' + ', '.join(f'{k}:{v/total*100:.0f}%' for k, v in top[:7]))
    # longest sustained events (candidate phrases)
    detail.sort(key=lambda d: -d[1])
    print('   longest events (start_s, dur_s, pitch):')
    for d in detail[:10]:
        print(f'     {d[0]:7.2f}s  {d[1]:5.2f}s  {d[2]}')


if __name__ == '__main__':
    for p in sys.argv[1:]:
        analyze(p)
