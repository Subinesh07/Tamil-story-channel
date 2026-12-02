"""Original background themes, synthesised from scratch (no samples) -> full commercial rights.
One per story mood: family drama, village/warm, mystery/suspense, hopeful."""
import numpy as np, wave, sys
from scipy.signal import lfilter
SR = 44100; L = 96.0; N = int(SR * L); rng = np.random.default_rng(11)

def pluck(f0, dur, bright, decay):
    n = int(SR * dur); tt = np.arange(n) / SR; s = np.zeros(n)
    for h in range(1, 14):
        s += (1.0 / h) * np.exp(-tt * (decay + 0.25 * h / bright)) * np.sin(2*np.pi*f0*h*(1+0.0004*h)*tt + rng.uniform(0, 6.28))
    return s * np.minimum(1, tt / 0.01)

def flute(f0, dur):
    n = int(SR * dur); tt = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2*np.pi*5*tt) * np.clip(tt/0.6, 0, 1)
    s = np.sin(2*np.pi*f0*vib*tt) + 0.25*np.sin(4*np.pi*f0*vib*tt) + 0.03*rng.standard_normal(n)
    env = np.clip(tt/0.25, 0, 1) * np.clip((dur-tt)/0.6, 0, 1)
    return s * env

def build(drone, chords, seg, pad_amp, drone_amp, decay, melody=None, pulse=None):
    out = np.zeros((N, 2))
    step = 6.0 / len(drone)
    for cyc in range(int(L / 6)):
        for k, f in enumerate(drone):
            st = int((cyc*6 + k*step) * SR); p = pluck(f, 4.5, 1.0, decay) * drone_amp
            idx = np.arange(st, st+len(p)) % N; out[idx, 0] += p*(0.6 if k%2 else 0.4); out[idx, 1] += p*(0.4 if k%2 else 0.6)
    for i in range(int(L/seg)):
        ch = chords[i % len(chords)]; n = int(SR*seg*1.5); tt = np.arange(n)/SR
        env = np.clip(tt/4, 0, 1) * np.clip((seg*1.5-tt)/5, 0, 1); s = np.zeros((n, 2))
        for f in ch:
            for det, c in ((0.997, 0), (1.003, 1)):
                s[:, c] += (np.sin(2*np.pi*f*det*tt) + 0.3*np.sin(4*np.pi*f*det*tt)) * (1+0.15*np.sin(2*np.pi*0.2*tt))
        st = int(i*seg*SR) - SR*2; idx = np.arange(st, st+n) % N; out[idx] += s * env[:, None] * pad_amp
    if melody:
        for at, f, d in melody:
            p = flute(f, d) * 0.06; st = int(at*SR); idx = np.arange(st, st+len(p)) % N
            out[idx, 0] += p*0.55; out[idx, 1] += p*0.45
    if pulse:   # soft low heartbeat for suspense
        for k in range(int(L / pulse)):
            n = int(SR*0.5); tt = np.arange(n)/SR; p = np.sin(2*np.pi*55*tt)*np.exp(-tt*9)*0.25
            st = int(k*pulse*SR); idx = np.arange(st, st+n) % N; out[idx] += p[:, None]
    for c in range(2):
        x = np.concatenate([out[-SR:, c], out[:, c]])
        out[:, c] = lfilter([0.12], [1, -0.88], lfilter([0.12], [1, -0.88], x))[SR:]
    return out / (np.abs(out).max() / 0.8)

def save(a, path):
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a*32767).astype(np.int16).tobytes())

T = sys.argv[1]
# village / warm (major, flute phrases) - grandfather stories, gentle moral tales
save(build([196.0, 293.66, 293.66, 146.83], [[146.83,185.0,220.0,293.66],[130.81,164.81,196.0,261.63],[110.0,146.83,185.0,220.0],[123.47,146.83,196.0,246.94]],
           12, 0.045, 0.18, 0.5,
           melody=[(t0 + o, f, 1.6) for t0 in range(0, 96, 24) for o, f in ((2, 587.33), (3.6, 659.25), (5.2, 739.99), (7, 659.25), (9, 587.33))]),
     f"{T}/village.wav")
# mystery / suspense (low drone, diminished pad, heartbeat)
save(build([110.0, 116.54, 110.0, 82.41], [[110.0,130.81,155.56,185.0],[103.83,123.47,146.83,174.61]], 16, 0.05, 0.16, 0.9, pulse=1.6),
     f"{T}/mystery.wav")
# hopeful (rising major progression, brighter, slower decay)
save(build([261.63, 392.0, 392.0, 196.0], [[130.81,164.81,196.0,261.63],[110.0,130.81,164.81,220.0],[87.31,130.81,174.61,220.0],[98.0,146.83,196.0,246.94]],
           12, 0.05, 0.17, 0.45), f"{T}/hopeful.wav")
