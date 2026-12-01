"""
Original Synchronized 12.0s Cinema Noir BGM + Tactile Foley SFX Generator
48kHz Stereo 16-bit PCM WAV — Exact frame-locked sync for 288 frames @ 24fps.
Zero dialogue, zero speech, zero human screams. Pure noir music + realistic SFX.
"""

import os
import wave
import numpy as np

SR = 48000
DUR = 12.0
N = int(SR * DUR)
OUT_WAV = r"D:\code\aimusic\voxel_1994\soundtrack_12s.wav"

rng = np.random.default_rng(199407)


def one_pole_lp(x, cutoff_hz):
    """Fast vectorized FFT low-pass filter (exact & zero clicks)."""
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    H = 1.0 / np.sqrt(1.0 + (freqs / max(cutoff_hz, 1.0)) ** 4)
    return np.fft.irfft(X * H, n=len(x))


def one_pole_hp(x, cutoff_hz):
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    H = 1.0 / np.sqrt(1.0 + (max(cutoff_hz, 1.0) / np.maximum(freqs, 1e-3)) ** 4)
    H[0] = 0.0
    return np.fft.irfft(X * H, n=len(x))


def bandpass(x, lo, hi):
    return one_pole_hp(one_pole_lp(x, hi), lo)


def pink_noise(n):
    w = rng.standard_normal(n)
    W = np.fft.rfft(w)
    f = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = 1.0 / np.maximum(f, 15.0) ** 0.55
    scale[0] = 0.0
    y = np.fft.irfft(W * scale, n=n)
    return y / (np.max(np.abs(y)) + 1e-9)


def add_stereo_reverb(L, R, wet=0.28):
    """Lush dark-alley / cinema hall multi-tap diffused stereo reverb."""
    taps_L = [(0.031, 0.34), (0.067, 0.25), (0.119, 0.18), (0.193, 0.13), (0.311, 0.09), (0.47, 0.05)]
    taps_R = [(0.037, 0.34), (0.079, 0.25), (0.131, 0.18), (0.211, 0.13), (0.347, 0.09), (0.51, 0.05)]
    outL = L.copy()
    outR = R.copy()
    dL = one_pole_lp(L, 2600)
    dR = one_pole_lp(R, 2600)
    for dt, g in taps_L:
        sh = int(dt * SR)
        outL[sh:] += dL[:-sh] * g * wet
        outR[sh:] += dL[:-sh] * g * wet * 0.45
    for dt, g in taps_R:
        sh = int(dt * SR)
        outR[sh:] += dR[:-sh] * g * wet
        outL[sh:] += dR[:-sh] * g * wet * 0.45
    return outL, outR


def place(buf_L, buf_R, sig, t_sec, gain=1.0, pan=0.0):
    """Add mono signal into stereo buffer at t_sec with equal-power pan (-1..+1)."""
    i0 = int(t_sec * SR)
    i1 = min(N, i0 + len(sig))
    if i0 >= N or i1 <= 0:
        return
    src0 = max(0, -i0)
    dst0 = max(0, i0)
    seg = sig[src0:src0 + (i1 - dst0)] * gain
    gl = np.cos((pan + 1.0) * 0.25 * np.pi)
    gr = np.sin((pan + 1.0) * 0.25 * np.pi)
    buf_L[dst0:i1] += seg * gl
    buf_R[dst0:i1] += seg * gr


def bowed_string_note(freq, dur, vibrato_hz=4.8, vib_depth=0.006, brightness=1100.0, attack=0.08, release=0.20):
    """Warm expressive noir bowed string voice (detuned saw chorus + organic vibrato)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1.0 + vib_depth * np.sin(2 * np.pi * vibrato_hz * t) * np.minimum(1.0, t / 0.35)
    sig = np.zeros(n)
    for det, w in [(-0.004, 0.35), (0.0, 0.45), (0.0045, 0.35), (1.0, 0.12)]:
        f_inst = freq * (1.0 + det) * vib if det < 0.5 else freq * 2.0 * vib
        phase = 2 * np.pi * np.cumsum(f_inst) / SR
        # Rich bandlimited-ish saw + triangle mix
        saw = (2.0 / np.pi) * np.arctan(np.tan(phase * 0.5))
        sig += w * (0.72 * saw + 0.28 * np.sin(phase))
    sig = one_pole_lp(sig, brightness)
    sig = one_pole_hp(sig, 42.0)
    # Envelope
    env = np.ones(n)
    a_n = min(n, max(1, int(attack * SR)))
    r_n = min(n, max(1, int(release * SR)))
    env[:a_n] = np.linspace(0.0, 1.0, a_n) ** 1.4
    env[n - r_n:] *= np.linspace(1.0, 0.0, r_n) ** 1.6
    return sig * env


def main():
    t = np.arange(N) / SR
    L = np.zeros(N, dtype=np.float64)
    R = np.zeros(N, dtype=np.float64)

    # =========================================================================
    # 1. HEAVY RAIN ENVIRONMENT (Interior 0..4s -> Exterior Open Downpour 4..12s)
    # =========================================================================
    rain_raw_L = pink_noise(N)
    rain_raw_R = pink_noise(N)
    rain_in_L = bandpass(rain_raw_L, 70, 620) * 0.42 + bandpass(rng.standard_normal(N), 1800, 4200) * 0.045
    rain_in_R = bandpass(rain_raw_R, 70, 620) * 0.42 + bandpass(rng.standard_normal(N), 1800, 4200) * 0.045

    rain_out_L = bandpass(rain_raw_L, 120, 7200) * 0.58 + bandpass(rng.standard_normal(N), 2400, 9000) * 0.14
    rain_out_R = bandpass(rain_raw_R, 120, 7200) * 0.58 + bandpass(rng.standard_normal(N), 2400, 9000) * 0.14

    # Smooth acoustic crossfade right at Shot 3 exterior cut (t = 4.00s)
    ext_mix = np.clip((t - 3.94) / 0.12, 0.0, 1.0)
    # Slight rain swell & gentle tail fade at 11.7..12.0s
    tail_env = np.where(t > 11.55, np.clip((12.0 - t) / 0.45, 0.0, 1.0), 1.0)
    L += ((1.0 - ext_mix) * rain_in_L + ext_mix * rain_out_L) * 0.48 * tail_env
    R += ((1.0 - ext_mix) * rain_in_R + ext_mix * rain_out_R) * 0.48 * tail_env

    # =========================================================================
    # 2. CAR ENGINE HUM, WIPERS & WET ASPHALT TIRE RUSH
    # =========================================================================
    # Engine pitch rises smoothly during 5.5..8.8s, then dies after braking 9.0..10.4s
    eng_freq = np.where(t < 5.5, 52.0,
               np.where(t < 8.92, 52.0 + (t - 5.5) * 9.5,
               np.maximum(30.0, 84.0 - (t - 8.92) * 32.0)))
    eng_ph = 2 * np.pi * np.cumsum(eng_freq) / SR
    eng = (0.65 * np.sin(eng_ph) + 0.35 * np.sin(2.0 * eng_ph) + 0.15 * np.sin(3.0 * eng_ph))
    eng = one_pole_lp(eng, 240)
    eng_env = np.where(t < 9.2, 0.15 + 0.08 * ext_mix, np.clip((10.5 - t) / 1.3, 0.0, 0.18))
    L += eng * eng_env
    R += eng * eng_env

    # Wet asphalt rushing tires (exterior 4.0..8.92s)
    tire_noise = bandpass(pink_noise(N), 420, 2600)
    tire_env = np.where((t >= 4.0) & (t < 8.95), np.clip((t - 4.0) / 0.4, 0, 1) * (0.20 + 0.18 * np.clip((t - 5.5) / 3.2, 0, 1)), 0.0)
    # Modulate puddle splashes during 5.5..7.5s fast alley drive
    for sp_t in (5.75, 6.45, 7.15, 7.90):
        sp_n = int(0.55 * SR)
        sp_t_arr = np.arange(sp_n) / SR
        sp = bandpass(rng.standard_normal(sp_n), 550, 4800) * np.exp(-sp_t_arr * 6.5) * (1.0 - np.exp(-sp_t_arr * 55))
        place(L, R, sp, sp_t, gain=0.42, pan=-0.15)
    L += tire_noise * tire_env * 0.45
    R += tire_noise * tire_env * 0.45

    # =========================================================================
    # 3. PRECISION ACTION FOLEY (Shot by Shot — ZERO SPEECH!)
    # =========================================================================
    # [0.60s] Boss wool coat rustle as arm lifts
    n_r = int(0.45 * SR)
    tr = np.arange(n_r) / SR
    rustle = bandpass(rng.standard_normal(n_r), 380, 1600) * np.sin(np.pi * tr / 0.45) ** 2
    place(L, R, rustle, 0.58, gain=0.14, pan=0.15)

    # [1.15s] Crisp subtle sunglasses temple hinge click
    n_c = int(0.06 * SR)
    tc = np.arange(n_c) / SR
    click = (np.sin(2 * np.pi * 2900 * tc) * 0.5 + np.sin(2 * np.pi * 4350 * tc) * 0.35 +
             bandpass(rng.standard_normal(n_c), 1800, 6000) * 0.4) * np.exp(-tc * 115.0)
    place(L, R, click, 1.15, gain=0.22, pan=0.10)

    # [2.05s, 2.88s, 3.72s] Rhythmic heavy windshield wipers ("swish-thud")
    for wt in (2.05, 2.88, 3.72):
        wn = int(0.42 * SR)
        tw = np.arange(wn) / SR
        swish = bandpass(rng.standard_normal(wn), 260, 1150) * np.sin(np.pi * tw / 0.42) ** 1.8
        # Mechanical rubber reversal thud at end of stroke
        thud_t = np.maximum(0.0, tw - 0.34)
        thud = np.where(tw >= 0.34, np.sin(2 * np.pi * 88 * thud_t) * np.exp(-thud_t * 48.0), 0.0)
        place(L, R, swish * 0.22 + thud * 0.26, wt, gain=0.72, pan=-0.12)

    # [2.55s] Subtle steering wheel leather creak
    n_cr = int(0.28 * SR)
    tcr = np.arange(n_cr) / SR
    creak = bandpass(np.sin(2 * np.pi * (170 + 40 * np.sin(18 * tcr)) * tcr), 120, 650) * np.sin(np.pi * tcr / 0.28)
    place(L, R, creak, 2.55, gain=0.09, pan=-0.25)

    # [8.64s..9.18s] Wet asphalt emergency tire screech & skid
    n_sk = int(0.56 * SR)
    tsk = np.arange(n_sk) / SR
    sk_f = 1280 - 240 * (tsk / 0.56) + 38 * np.sin(2 * np.pi * 24 * tsk)
    sk_ph = 2 * np.pi * np.cumsum(sk_f) / SR
    screech = (0.45 * np.sin(sk_ph) + 0.25 * np.sin(2.02 * sk_ph) +
               bandpass(rng.standard_normal(n_sk), 900, 3200) * 0.55)
    screech *= np.sin(np.pi * tsk / 0.56) ** 0.7 * np.exp(-tsk * 1.4)
    place(L, R, screech, 8.64, gain=0.38, pan=-0.15)

    # [8.92s = FRAME 214] MASSIVE VISCERAL CAR BUMPER METALLIC THUD + SUB DROP!
    n_imp = int(1.35 * SR)
    ti = np.arange(n_imp) / SR
    # Sub-bass pitch dive 54Hz -> 24Hz
    sub_f = 24.0 + 36.0 * np.exp(-ti * 10.5)
    sub_boom = np.sin(2 * np.pi * np.cumsum(sub_f) / SR) * np.exp(-ti * 2.8)
    # Heavy metallic sheet-metal fender impact crunch
    metal_ring = (np.sin(2 * np.pi * 118 * ti) * 0.55 + np.sin(2 * np.pi * 243 * ti) * 0.35 +
                  np.sin(2 * np.pi * 412 * ti) * 0.22) * np.exp(-ti * 16.0)
    crunch = bandpass(rng.standard_normal(n_imp), 90, 2400) * np.exp(-ti * 18.0)
    impact_sig = np.tanh((sub_boom * 1.15 + metal_ring * 0.85 + crunch * 0.95) * 1.35)
    place(L, R, impact_sig, 8.91, gain=0.92, pan=0.0)

    # [8.95s] Old black umbrella snap & upward flutter
    n_u = int(0.55 * SR)
    tu = np.arange(n_u) / SR
    umb = bandpass(rng.standard_normal(n_u), 700, 5200) * np.exp(-tu * 7.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 16 * tu))
    place(L, R, umb, 8.95, gain=0.32, pan=-0.35)

    # [9.02s..10.48s] High-speed horizontal airborne whoosh panning Left -> Right!
    n_wh = int(1.48 * SR)
    twh = np.arange(n_wh) / SR
    whoosh_base = bandpass(pink_noise(n_wh), 220, 1400) * (np.sin(np.pi * twh / 1.48) ** 1.2) * 0.42
    pan_curve = np.linspace(-0.65, 0.55, n_wh)
    gl_w = np.cos((pan_curve + 1.0) * 0.25 * np.pi)
    gr_w = np.sin((pan_curve + 1.0) * 0.25 * np.pi)
    i0w = int(9.02 * SR)
    L[i0w:i0w + n_wh] += whoosh_base * gl_w
    R[i0w:i0w + n_wh] += whoosh_base * gr_w

    # [10.54s = FRAME 253] HEAVY BODY-INTO-DEEP-PUDDLE SLAM ("扑通" + BIG WATER SPRAY!)
    n_spl = int(1.05 * SR)
    ts = np.arange(n_spl) / SR
    plop = np.sin(2 * np.pi * (82 * np.exp(-ts * 7.0) + 34) * ts) * np.exp(-ts * 8.5)
    spray = bandpass(rng.standard_normal(n_spl), 600, 7500) * np.exp(-ts * 3.8) * (1.0 - np.exp(-ts * 90))
    place(L, R, plop * 0.85 + spray * 0.72, 10.53, gain=0.82, pan=0.22)

    # [10.60s..11.42s] Wet raincoat skidding/scraping along wet stone pavement
    n_sl = int(0.82 * SR)
    tsl = np.arange(n_sl) / SR
    skid_coat = bandpass(pink_noise(n_sl), 350, 2800) * np.exp(-tsl * 2.6) * (1.0 - np.exp(-tsl * 40))
    place(L, R, skid_coat, 10.60, gain=0.38, pan=0.35)

    # =========================================================================
    # 4. ORIGINAL NOIR SUSPENSE BGM (D Minor / Phrygian — 0.25s Vacuum at 8.66s!)
    # =========================================================================
    bgm_L = np.zeros(N)
    bgm_R = np.zeros(N)

    # 0.0..4.2s: Deep brooding cello drone (D2 + A2)
    drone_d2 = bowed_string_note(73.42, 4.3, vibrato_hz=4.2, brightness=520.0, attack=0.55, release=0.45)
    drone_a2 = bowed_string_note(110.00, 3.8, vibrato_hz=4.6, brightness=680.0, attack=0.85, release=0.55)
    place(bgm_L, bgm_R, drone_d2, 0.0, gain=0.34, pan=-0.18)
    place(bgm_L, bgm_R, drone_a2, 0.5, gain=0.20, pan=0.22)

    # 2.0..4.0s: Tense heartbeat sub-pulse synced with driver profile & wipers
    for hb_t in (2.05, 2.25, 2.88, 3.08, 3.72, 3.92):
        nh = int(0.18 * SR)
        th = np.arange(nh) / SR
        hb = np.sin(2 * np.pi * (46 + 18 * np.exp(-th * 24)) * th) * np.exp(-th * 16.0)
        place(bgm_L, bgm_R, hb, hb_t, gain=0.34, pan=0.0)

    # 4.0..8.64s: Accelerating Noir Suspense Staccato Ostinato (D Phrygian tension!)
    # Notes build urgency & brightness straight up to the 8.65s breathless silence!
    ost_notes = [
        (4.00, 146.83, 0.34), (4.40, 155.56, 0.34), (4.80, 146.83, 0.34), (5.20, 110.00, 0.34),
        (5.55, 146.83, 0.28), (5.88, 155.56, 0.28), (6.20, 174.61, 0.28), (6.50, 155.56, 0.28),
        (6.78, 146.83, 0.24), (7.02, 155.56, 0.24), (7.26, 174.61, 0.24), (7.48, 207.65, 0.24),
        (7.70, 220.00, 0.20), (7.90, 233.08, 0.20), (8.10, 220.00, 0.18), (8.28, 233.08, 0.18),
        (8.46, 293.66, 0.18),
    ]
    for idx, (nt_t, freq, ndur) in enumerate(ost_notes):
        prog = idx / float(len(ost_notes))
        bright = 650.0 + 1800.0 * prog
        note = bowed_string_note(freq, ndur + 0.08, vibrato_hz=5.8, vib_depth=0.008,
                                 brightness=bright, attack=0.025, release=0.10)
        # Double with menacing low D2 pedal stab
        bass = bowed_string_note(73.42, ndur + 0.06, brightness=380 + 300 * prog, attack=0.02, release=0.08)
        pan_o = -0.25 if idx % 2 == 0 else 0.25
        place(bgm_L, bgm_R, note, nt_t, gain=0.18 + 0.14 * prog, pan=pan_o)
        place(bgm_L, bgm_R, bass, nt_t, gain=0.16 + 0.12 * prog, pan=0.0)

    # Rising tension screech riser (7.50..8.65s) -> HARD CUT AT 8.65s FOR 0.25s VACUUM!
    n_ris = int(1.15 * SR)
    tris = np.arange(n_ris) / SR
    rf = 293.66 * (2.0 ** (tris / 1.15))
    riser = one_pole_lp(np.sin(2 * np.pi * np.cumsum(rf) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(rf) / SR), 2200)
    riser *= (tris / 1.15) ** 2.2 * np.where(tris > 1.12, (1.15 - tris) / 0.03, 1.0)
    place(bgm_L, bgm_R, riser, 7.50, gain=0.22, pan=0.0)

    # Hard mute BGM strictly in vacuum window 8.655..8.905s (0.25s breathless terror!)
    vac_mask = np.ones(N)
    v0, v1 = int(8.655 * SR), int(8.905 * SR)
    vac_mask[v0:v1] = 0.0
    bgm_L *= vac_mask
    bgm_R *= vac_mask

    # 8.92s..12.0s: Impact orchestral dark chord + haunting icy high violin harmonic tail!
    hit_d1 = bowed_string_note(73.42, 2.9, vibrato_hz=3.5, brightness=480.0, attack=0.015, release=1.4)
    ghost_hi = bowed_string_note(880.0, 2.85, vibrato_hz=5.4, vib_depth=0.005, brightness=2400.0, attack=0.35, release=1.25)
    ghost_eb = bowed_string_note(622.25, 2.4, vibrato_hz=4.9, vib_depth=0.005, brightness=1900.0, attack=0.45, release=1.10)
    place(bgm_L, bgm_R, hit_d1, 8.92, gain=0.32, pan=0.0)
    place(bgm_L, bgm_R, ghost_hi, 9.10, gain=0.14, pan=-0.28)
    place(bgm_L, bgm_R, ghost_eb, 9.25, gain=0.09, pan=0.32)

    # Add cinematic reverb to BGM (preserving clean vacuum window)
    bgm_L, bgm_R = add_stereo_reverb(bgm_L, bgm_R, wet=0.32)
    # Re-enforce sharp silence dip right before impact for maximum drama
    vac_fade = np.ones(N)
    vac_fade[int(8.66 * SR):int(8.90 * SR)] = 0.05
    bgm_L *= vac_fade
    bgm_R *= vac_fade

    # Master mix + gentle soft-clip cinema limiter (peak -1.0 dBFS)
    mix_L = L + bgm_L * 0.92
    mix_R = R + bgm_R * 0.92
    # Clean fade-in (0.08s) and fade-out (0.25s)
    fi = int(0.08 * SR)
    fo = int(0.25 * SR)
    mix_L[:fi] *= np.linspace(0, 1, fi)
    mix_R[:fi] *= np.linspace(0, 1, fi)
    mix_L[-fo:] *= np.linspace(1, 0, fo)
    mix_R[-fo:] *= np.linspace(1, 0, fo)

    # Soft mastering saturation & peak normalization
    peak = max(np.max(np.abs(mix_L)), np.max(np.abs(mix_R)), 1e-6)
    mix_L = np.tanh((mix_L / peak) * 1.15) * 0.90
    mix_R = np.tanh((mix_R / peak) * 1.15) * 0.90

    stereo = np.stack([mix_L, mix_R], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    print(f"WROTE AUDIO: {OUT_WAV} ({DUR}s, {SR}Hz stereo, peak={np.max(np.abs(stereo)):.3f})")


if __name__ == "__main__":
    main()
