"""효과음·BGM 재생 (assets/sound/, tools/make_sounds.py로 만든 8비트 소리)

- play('place')   효과음 한 번
- music('bgm_play')  BGM 반복 재생 (이미 같은 곡이 나오고 있으면 그대로 둔다)
- M 키로 소리 켜기/끄기 (game_framework에서 처리, sound_muted.txt에 저장)
스피커가 없거나 소리를 열 수 없으면 아무 소리 없이 넘어간다.
"""
import os

from pico2d import load_wav, load_music

ROOT = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(ROOT, 'assets', 'sound')
MUTE_FILE = os.path.join(ROOT, 'sound_muted.txt')

SFX_VOLUME = 72          # 0~128
MUSIC_VOLUME = 40
VOLUMES = {'turn': 48, 'shuffle': 32, 'click': 56, 'bomb': 96, 'stage_clear': 80, 'gameover': 80}

_wavs = {}
_musics = {}
_current = None          # 지금 BGM 이름
_broken = False          # 소리를 쓸 수 없는 환경
muted = os.path.exists(MUTE_FILE)


def _load_wav(name):
    global _broken
    if name not in _wavs:
        try:
            wav = load_wav(os.path.join(SOUND_DIR, name + '.wav'))
            wav.set_volume(VOLUMES.get(name, SFX_VOLUME))
        except Exception:          # 오디오 장치 없음, 파일 없음 등
            wav = None
            _broken = True
        _wavs[name] = wav
    return _wavs[name]


def play(name):
    if muted:
        return
    wav = _load_wav(name)
    if wav:
        wav.play()


def music(name):
    global _current
    if _current == name:
        return
    _current = name
    if muted:
        return
    _start_music()


def _start_music():
    if _current is None:
        return
    if _current not in _musics:
        try:
            _musics[_current] = load_music(os.path.join(SOUND_DIR, _current + '.wav'))
        except Exception:
            _musics[_current] = None
    track = _musics[_current]
    if track:
        track.set_volume(MUSIC_VOLUME)
        track.repeat_play()


def stop_music():
    """BGM을 멈춘다 (클리어·게임 오버 팡파레 전에). 다음 music() 호출 때 다시 시작"""
    global _current
    _current = None
    _halt()


def _halt():
    for track in _musics.values():
        if track:
            track.stop()
            return


def toggle_mute():
    global muted
    muted = not muted
    try:
        if muted:
            with open(MUTE_FILE, 'w') as f:
                f.write('1')
        elif os.path.exists(MUTE_FILE):
            os.remove(MUTE_FILE)
    except OSError:
        pass
    if muted:
        _halt()
    else:
        _start_music()
