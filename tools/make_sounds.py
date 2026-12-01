"""8비트 효과음·BGM 만들기: assets/sound/*.wav 를 코드로 합성한다 (외부 에셋 없음 → 저작권 걱정 없음)

사용: python tools/make_sounds.py
사각파(펄스)·삼각파·노이즈만 써서 옛 게임기 느낌을 낸다. 22050Hz, 16비트 모노.
BGM 멜로디는 이 파일에서 직접 작곡한 것이다 (코드 진행 + 리듬 패턴).
"""
import math
import os
import random
import struct
import wave

RATE = 22050
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'sound')


# ---------- 파형 ----------
def pulse(phase, duty=0.5):
    return 1.0 if phase % 1.0 < duty else -1.0


def triangle(phase):
    p = phase % 1.0
    return 4 * p - 1 if p < 0.5 else 3 - 4 * p


def note_freq(name):
    """'C5', 'F#4', 'Bb3' → 주파수 (A4 = 440)"""
    names = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    n = names[name[0]]
    rest = name[1:]
    if rest[0] == '#':
        n, rest = n + 1, rest[1:]
    elif rest[0] == 'b':
        n, rest = n - 1, rest[1:]
    midi = 12 * (int(rest) + 1) + n
    return 440.0 * 2 ** ((midi - 69) / 12)


class Track:
    """소리를 겹쳐 그리는 버퍼 (float 샘플)"""

    def __init__(self, seconds):
        self.buf = [0.0] * int(seconds * RATE)

    def tone(self, start, length, freq, wave='pulse', duty=0.5, vol=0.3, attack=0.004, release=0.04,
             slide=None, vibrato=0.0):
        """start초부터 length초 동안 음 하나. slide=끝 주파수(미끄러지듯 바뀜)"""
        i0, n = int(start * RATE), int(length * RATE)
        phase = 0.0
        for k in range(n):
            i = i0 + k
            if i >= len(self.buf):
                break
            t = k / RATE
            f = freq if slide is None else freq + (slide - freq) * (k / n)
            if vibrato:
                f *= 1 + 0.006 * math.sin(2 * math.pi * 5.5 * t) * min(1.0, t / 0.15) * vibrato
            phase += f / RATE
            s = pulse(phase, duty) if wave == 'pulse' else triangle(phase)
            env = min(1.0, t / attack) if attack else 1.0
            left = (n - k) / RATE
            if left < release:
                env *= left / release
            self.buf[i] += s * vol * env

    def noise(self, start, length, vol=0.3, decay=None, lowpass=1.0, seed=1):
        """노이즈. decay=초 단위 감쇠 시간, lowpass 0~1 (작을수록 둔한 소리)"""
        rng = random.Random(seed)
        i0, n = int(start * RATE), int(length * RATE)
        y = 0.0
        for k in range(n):
            i = i0 + k
            if i >= len(self.buf):
                break
            y += (rng.uniform(-1, 1) - y) * lowpass
            env = math.exp(-k / RATE / decay) if decay else 1.0
            tail = min(1.0, (n - k) / (0.01 * RATE))
            self.buf[i] += y * vol * env * tail

    def save(self, name, gain=1.0):
        peak = max(1e-9, max(abs(s) for s in self.buf))
        scale = min(gain, 0.95 / peak) * 32767
        os.makedirs(OUT, exist_ok=True)
        with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(b''.join(struct.pack('<h', int(s * scale)) for s in self.buf))


# ---------- 효과음 ----------
def sfx():
    t = Track(0.06)                                   # 버튼 클릭
    t.tone(0, 0.05, 1320, duty=0.25, vol=0.5, release=0.03)
    t.save('click')

    t = Track(0.14)                                   # 블록 놓기: 짧고 둔탁하게
    t.tone(0, 0.10, 330, duty=0.5, vol=0.5, slide=150, release=0.06)
    t.noise(0, 0.05, vol=0.35, decay=0.02, lowpass=0.35)
    t.save('place')

    t = Track(0.13)                                   # 층 회전: 쉭
    t.noise(0, 0.12, vol=0.5, decay=0.05, lowpass=0.25, seed=3)
    t.tone(0, 0.03, 1800, duty=0.125, vol=0.12, release=0.02)
    t.save('turn')

    t = Track(0.10)                                   # 자동 섞기 (더 작게)
    t.noise(0, 0.09, vol=0.4, decay=0.035, lowpass=0.18, seed=4)
    t.save('shuffle')

    for count, notes in ((1, ['C6', 'E6', 'G6']), (2, ['C6', 'E6', 'G6', 'C7']),
                         (3, ['C6', 'E6', 'G6', 'C7', 'E7', 'G7'])):   # 줄 삭제: 줄이 많을수록 길게
        step = 0.055
        t = Track(step * len(notes) + 0.25)
        for i, n in enumerate(notes):
            last = i == len(notes) - 1
            t.tone(i * step, 0.25 if last else step, note_freq(n), duty=0.25, vol=0.35, release=0.2 if last else 0.02)
            t.tone(i * step, 0.25 if last else step, note_freq(n) * 1.005, duty=0.5, vol=0.12, release=0.2 if last else 0.02)
        t.save('clear%d' % count)

    t = Track(0.32)                                   # 콤보: 올라가는 소리
    t.tone(0, 0.3, 500, duty=0.25, vol=0.3, slide=1500, release=0.08)
    t.tone(0.05, 0.25, 750, wave='tri', vol=0.25, slide=2000, release=0.08)
    t.save('combo')

    t = Track(0.7)                                    # 폭탄 폭발
    t.noise(0, 0.7, vol=0.9, decay=0.18, lowpass=0.12, seed=7)
    t.tone(0, 0.35, 110, duty=0.5, vol=0.4, slide=40, release=0.2)
    t.save('bomb')

    t = Track(0.35)                                   # 강철에 막힘: 깡
    t.tone(0, 0.3, 1870, wave='tri', vol=0.35, release=0.28)
    t.tone(0, 0.3, 2630, wave='tri', vol=0.2, release=0.25)
    t.noise(0, 0.03, vol=0.3, decay=0.01, lowpass=0.9)
    t.save('steel')

    t = Track(0.5)                                    # 해가 뜬다
    for i, n in enumerate(['G5', 'C6', 'E6', 'G6']):
        t.tone(i * 0.07, 0.3, note_freq(n), wave='tri', vol=0.4, release=0.25)
        t.tone(i * 0.07, 0.3, note_freq(n), duty=0.125, vol=0.1, release=0.25)
    t.save('sun')

    t = Track(0.35)                                   # 달이 한 단계 차오름
    t.tone(0, 0.12, note_freq('E6'), wave='tri', vol=0.4, release=0.08)
    t.tone(0.1, 0.24, note_freq('B6'), wave='tri', vol=0.4, release=0.2, vibrato=1)
    t.save('moon_up')

    t = Track(0.7)                                    # 해·달 획득: 반짝
    for i, n in enumerate(['C7', 'G6', 'C7', 'E7', 'G7']):
        t.tone(i * 0.06, 0.4, note_freq(n), duty=0.25, vol=0.22, release=0.35)
        t.tone(i * 0.06, 0.4, note_freq(n) * 2, wave='tri', vol=0.12, release=0.35)
    t.save('collect')

    t = Track(0.16)                                   # 놓을 수 없음
    t.tone(0, 0.07, 196, duty=0.5, vol=0.3, release=0.02)
    t.tone(0.07, 0.08, 147, duty=0.5, vol=0.3, release=0.04)
    t.save('deny')

    t = Track(0.18)                                   # 방해 블록 등장
    t.tone(0, 0.15, 260, duty=0.125, vol=0.25, slide=520, release=0.06)
    t.save('spawn')


def jingles():
    beat = 0.13                                       # 스테이지 클리어 팡파레
    t = Track(2.2)
    melody = [('C5', 1), ('E5', 1), ('G5', 1), ('C6', 3), ('A5', 1), ('B5', 1), ('C6', 2), ('G5', 1), ('C6', 6)]
    pos = 0
    for n, d in melody:
        t.tone(pos * beat, d * beat, note_freq(n), duty=0.25, vol=0.3, release=0.05 if d < 6 else 0.5, vibrato=1)
        pos += d
    for n, start, d in (('C3', 0, 6), ('F3', 6, 4), ('G3', 10, 2), ('C3', 12, 6)):
        t.tone(start * beat, d * beat, note_freq(n), wave='tri', vol=0.45, release=0.05)
    t.save('stage_clear')

    beat = 0.18                                       # 게임 오버: 내려가는 소리
    t = Track(2.0)
    for i, n in enumerate(['G4', 'F#4', 'F4']):
        t.tone(i * beat * 1.5, beat * 1.4, note_freq(n), duty=0.5, vol=0.3, release=0.05)
    t.tone(beat * 4.5, beat * 5, note_freq('E4'), duty=0.5, vol=0.3, release=0.6, vibrato=2)
    for i, n in enumerate(['C3', 'B2', 'Bb2', 'A2']):
        t.tone(i * beat * 1.5, beat * 1.4 if i < 3 else beat * 5, note_freq(n), wave='tri', vol=0.45, release=0.3)
    t.save('gameover')


# ---------- BGM ----------
def song(name, bpm, chords, melody, bass_pattern, hat=True, lead_duty=0.25, lead_vol=0.22, lead_wave='pulse'):
    """chords: 마디별 (베이스 근음, 화음 3음). melody: 16분음 단위 [(음 또는 None, 길이)].
    끝과 처음이 이어지게 정확히 마디 수만큼 만든다 (반복 재생용)."""
    step = 60.0 / bpm / 4                 # 16분음 길이
    bars = len(chords)
    t = Track(bars * 16 * step)
    pos = 0
    for n, d in melody:
        if n:
            t.tone(pos * step, d * step * 0.95, note_freq(n), wave=lead_wave, duty=lead_duty, vol=lead_vol,
                   release=min(0.06, d * step * 0.4), vibrato=1 if d >= 4 else 0)
        pos += d
    assert pos == bars * 16, (name, pos, bars * 16)
    for b, (root, triad) in enumerate(chords):
        base = b * 16
        for s, octave in bass_pattern:                 # 베이스 (삼각파)
            f = note_freq(root) * (2 if octave else 1)
            t.tone((base + s) * step, step * 1.8, f, wave='tri', vol=0.5, release=0.02)
        for k in range(0, 16, 2):                      # 화음 아르페지오 (작은 펄스)
            n = triad[(k // 2) % 3]
            t.tone((base + k) * step, step * 1.6, note_freq(n), duty=0.125, vol=0.06, release=0.03)
        if hat:
            for k in range(16):
                if k % 4 == 0:
                    t.noise((base + k) * step, 0.06, vol=0.25, decay=0.02, lowpass=0.3, seed=b * 16 + k)   # 킥 비슷
                elif k % 2 == 0:
                    t.noise((base + k) * step, 0.03, vol=0.1, decay=0.008, lowpass=0.95, seed=b * 16 + k)   # 하이햇
    t.save(name, gain=1.0)


def bgm():
    # 타이틀·메뉴: 느긋한 C 장조 (C - Am - F - G) ×2, 8마디
    chords = [('C3', ['C5', 'E5', 'G5']), ('A2', ['A4', 'C5', 'E5']), ('F2', ['F4', 'A4', 'C5']), ('G2', ['G4', 'B4', 'D5'])] * 2
    melody = [
        ('E5', 4), ('G5', 2), ('E5', 2), ('D5', 4), ('C5', 4),
        ('C5', 4), ('E5', 2), ('A5', 2), ('G5', 8),
        ('F5', 4), ('A5', 2), ('F5', 2), ('E5', 4), ('C5', 4),
        ('D5', 4), ('E5', 2), ('F5', 2), ('D5', 8),
        ('E5', 4), ('G5', 2), ('C6', 2), ('B5', 4), ('G5', 4),
        ('A5', 4), ('G5', 2), ('E5', 2), ('C5', 8),
        ('F5', 2), ('E5', 2), ('D5', 2), ('C5', 2), ('A4', 4), ('C5', 4),
        ('D5', 4), ('B4', 4), ('C5', 8),
    ]
    song('bgm_title', 100, chords, melody, [(0, 0), (6, 0), (8, 1), (12, 0)], hat=False, lead_duty=0.5, lead_vol=0.18)

    # 플레이: 경쾌한 G 장조 (G - Em - C - D) + (G - Bm - C - D), 8마디
    chords = [('G2', ['G4', 'B4', 'D5']), ('E2', ['E4', 'G4', 'B4']), ('C3', ['C5', 'E5', 'G4']), ('D3', ['D5', 'F#4', 'A4']),
              ('G2', ['G4', 'B4', 'D5']), ('B2', ['B4', 'D5', 'F#4']), ('C3', ['C5', 'E5', 'G4']), ('D3', ['D5', 'F#4', 'A4'])]
    melody = [
        ('D5', 2), ('G5', 2), ('B5', 2), ('A5', 2), ('G5', 4), ('D5', 4),
        ('E5', 2), ('G5', 2), ('B5', 4), ('A5', 2), ('G5', 2), ('E5', 4),
        ('C5', 2), ('E5', 2), ('G5', 2), ('E5', 2), ('C6', 4), ('B5', 2), ('A5', 2),
        ('A5', 4), ('F#5', 2), ('D5', 2), ('A5', 6), (None, 2),
        ('D5', 2), ('G5', 2), ('B5', 2), ('D6', 2), ('C6', 2), ('B5', 2), ('A5', 2), ('G5', 2),
        ('F#5', 2), ('B5', 2), ('D6', 4), ('B5', 2), ('A5', 2), ('F#5', 4),
        ('E5', 2), ('G5', 2), ('C6', 2), ('B5', 2), ('A5', 2), ('G5', 2), ('E5', 2), ('G5', 2),
        ('A5', 4), ('B5', 2), ('A5', 2), ('G5', 8),
    ]
    song('bgm_play', 128, chords, melody, [(0, 0), (4, 1), (6, 0), (8, 0), (12, 1), (14, 0)])



def bgm_space():
    # 우주 (시연 스테이지): 신비로운 A 단조 (Am - F - C - G) + (Am - F - Dm - E), 8마디. 리드는 부드러운 삼각파
    chords = [('A2', ['A4', 'C5', 'E5']), ('F2', ['F4', 'A4', 'C5']), ('C3', ['C5', 'E5', 'G4']), ('G2', ['G4', 'B4', 'D5']),
              ('A2', ['A4', 'C5', 'E5']), ('F2', ['F4', 'A4', 'C5']), ('D3', ['D5', 'F4', 'A4']), ('E2', ['E4', 'G#4', 'B4'])]
    melody = [
        ('E5', 4), ('A5', 4), ('C6', 4), ('B5', 4),
        ('A5', 6), ('G5', 2), ('F5', 4), ('E5', 4),
        ('G5', 4), ('C6', 4), ('E6', 4), ('D6', 4),
        ('D6', 8), ('B5', 4), ('G5', 4),
        ('E5', 2), ('A5', 2), ('C6', 2), ('E6', 2), ('D6', 4), ('C6', 4),
        ('C6', 4), ('A5', 4), ('F5', 4), ('A5', 4),
        ('D6', 4), ('C6', 2), ('A5', 2), ('F5', 4), ('D5', 4),
        ('E5', 4), ('G#5', 4), ('B5', 8),
    ]
    song('bgm_space', 112, chords, melody, [(0, 0), (6, 0), (8, 1), (14, 0)], lead_wave='tri', lead_vol=0.3)


if __name__ == '__main__':
    sfx()
    jingles()
    bgm()
    bgm_space()
    print('saved to', OUT, sorted(os.listdir(OUT)))
