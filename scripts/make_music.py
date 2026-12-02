"""Soft tanpura drone + slow string pad, seamless 96 s loop (original, made from scratch)."""
import numpy as np, wave, sys
SR = 44100; L = 96.0; N = int(SR * L)
t = np.arange(N) / SR
out = np.zeros((N, 2))
rng = np.random.default_rng(7)
C3 = 130.81
def pluck(f0, dur=4.5, bright=1.0):
    n = int(SR * dur); tt = np.arange(n) / SR
    s = np.zeros(n)
    for h in range(1, 18):
        a = (1.0 / h) * (0.8 if h % 2 else 1.0) * np.exp(-tt * (0.6 + 0.25 * h / bright))
        # jawari: slight upward drift of upper partials
        s += a * np.sin(2 * np.pi * f0 * h * (1 + 0.0004 * h) * tt + rng.uniform(0, 6.28))
    env = np.minimum(1, tt / 0.01)
    return s * env
# tanpura cycle: Pa Sa' Sa' Sa (low) every 1.5 s per note -> 6 s cycle, 16 cycles = 96 s
notes = [C3 * 1.5 / 2 * 2 * 0.5 * 2, C3 * 2, C3 * 2, C3]   # G2?? keep simple below
notes = [196.00 / 2 * 2 * 0.75 * 4 / 3, 261.63, 261.63, 130.81]  # Pa(G3=196) handled next line
notes = [196.00, 261.63, 261.63, 130.81]
for cyc in range(16):
    for k, f in enumerate(notes):
        start = int((cyc * 6 + k * 1.5) * SR)
        p = pluck(f) * 0.22
        pan = [0.6, 0.4] if k % 2 else [0.4, 0.6]
        end = start + len(p)
        idx = np.arange(start, end) % N          # wrap tail -> seamless loop
        out[idx, 0] += p * pan[0]; out[idx, 1] += p * pan[1]
# string pad: chords change every 12 s (Cm, Ab, Fm, G-sus) - gentle, emotional
chords = [[130.81, 155.56, 196.0, 261.63], [103.83, 130.81, 155.56, 207.65],
          [87.31, 130.81, 174.61, 207.65], [98.0, 130.81, 146.83, 196.0]]
seg = 12.0
for i in range(int(L / seg)):
    ch = chords[i % 4]
    n = int(SR * seg * 1.5); tt = np.arange(n) / SR
    env = np.clip(tt / 4.0, 0, 1) * np.clip((seg * 1.5 - tt) / 5.0, 0, 1)
    s = np.zeros((n, 2))
    for f in ch:
        for det, ch_ in ((0.997, 0), (1.003, 1)):
            w = np.sin(2 * np.pi * f * det * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * det * tt)
            s[:, ch_] += w * (1 + 0.15 * np.sin(2 * np.pi * 0.2 * tt))
    s *= env[:, None] * 0.05
    start = int(i * seg * SR) - int(SR * 2)
    idx = np.arange(start, start + n) % N
    out[idx] += s
# soft low-pass (one-pole) twice, circular to keep loop seamless
for _ in range(2):
    a = 0.12
    for c in range(2):
        x = out[:, c]; y = np.empty_like(x); prev = x[-1]
        for j in range(len(x)):
            prev = prev + a * (x[j] - prev); y[j] = prev
        out[:, c] = y
out /= np.abs(out).max() / 0.8
pcm = (out * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
