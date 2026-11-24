"""설정 창: 어느 화면에서든 ESC로 띄운다 (push_mode, 아래 화면은 멈춘 채 그대로 보인다)

- 배경음·효과음 음량 0~10단계 (- / + 버튼, 칸 클릭, ←/→ 키는 고른 줄)
- 계속하기(또는 ESC): 창 닫기
- 타이틀로: 플레이 중에 열었을 때만
- 게임 종료
그림 에셋 없이 HUD 패널 색으로 그린다 (TextButton과 같은 픽셀 스타일).
"""
from pico2d import (SDL_KEYDOWN, SDLK_ESCAPE, SDLK_LEFT, SDLK_RIGHT, SDLK_UP, SDLK_DOWN,
                    SDL_MOUSEBUTTONDOWN, SDL_BUTTON_LEFT)

import game_framework
import sound
from ui import img, draw_tl, draw_text, text_width, fill_tl, inside, TextButton

OUTLINE = (36, 25, 92)
FACE = (43, 37, 88)
HIGHLIGHT = (88, 80, 160)
SHADOW = (24, 16, 64)
YELLOW = (255, 210, 63)
TEXT = (235, 235, 250)
DIM_TEXT = (170, 170, 205)
SEG_ON, SEG_OFF = (255, 210, 63), (70, 62, 128)

W, H = 576, 448
LEFT, TOP = (1280 - W) // 2, (720 - H) // 2
ROW_TOPS = (LEFT, TOP + 120), (LEFT, TOP + 200)
LABEL_SIZE = 30
SEG_W, SEG_H, SEG_GAP = 20, 32, 4
SEG_LEFT = LEFT + 232
MINUS_CENTER, PLUS_CENTER = LEFT + 196, SEG_LEFT + 10 * (SEG_W + SEG_GAP) + 36
BUTTON_TOP = TOP + H - 104

in_game = False          # 플레이 화면 위에서 열었으면 '타이틀로'도 보인다
rows = []                # [(이름, 글자, - 버튼, + 버튼)]
buttons = []             # [(동작, 버튼)]
selected = 0             # 키보드로 고른 줄


def open_options():
    """지금 화면 위에 설정 창을 띄운다"""
    global in_game
    import play_mode
    in_game = bool(game_framework.stack) and game_framework.stack[-1] is play_mode
    import sys
    game_framework.push_mode(sys.modules[__name__])


def level(name):
    return sound.music_level if name == 'music' else sound.sfx_level


def set_level(name, value):
    if name == 'music':
        sound.set_levels(music=value)
    else:
        sound.set_levels(sfx=value)
        sound.play('click')          # 바뀐 효과음 크기를 바로 들려준다


def init():
    global rows, buttons, selected
    rows = []
    for (name, label), (_, top) in zip((('music', '배경음'), ('sfx', '효과음')), ROW_TOPS):
        rows.append((name, label, TextButton('-', MINUS_CENTER, top - 4, size=24, pad_x=16),
                     TextButton('+', PLUS_CENTER, top - 4, size=24, pad_x=16)))
    actions = [('resume', '계속하기')] + ([('title', '타이틀로')] if in_game else []) + [('quit', '게임 종료')]
    made = [(key, TextButton(text, 0, BUTTON_TOP, size=28)) for key, text in actions]
    gap = 24
    total = sum(b.w for _, b in made) + gap * (len(made) - 1)
    x = LEFT + (W - total) // 2
    for _, b in made:              # 가운데 정렬로 나란히 놓는다
        b.left = x
        x += b.w + gap
    buttons = made
    selected = 0


def finish():
    pass


def pause():
    pass


def resume():
    pass


def do(action):
    if action == 'resume':
        game_framework.pop_mode()
    elif action == 'title':
        import title_mode
        game_framework.change_mode(title_mode)
    elif action == 'quit':
        game_framework.quit()


def segment_at(x, y, top):
    """음량 칸을 클릭한 위치 → 단계 (1~10), 칸 밖이면 None"""
    for k in range(sound.LEVEL_MAX):
        if inside(x, y, SEG_LEFT + k * (SEG_W + SEG_GAP), top, SEG_W + SEG_GAP, SEG_H):
            return k + 1
    return None


def handle_events(events):
    global selected
    for event in events:
        if event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                do('resume')
                return
            if event.key in (SDLK_UP, SDLK_DOWN):
                selected = 1 - selected
            elif event.key in (SDLK_LEFT, SDLK_RIGHT):
                name = rows[selected][0]
                set_level(name, level(name) + (1 if event.key == SDLK_RIGHT else -1))
            continue
        for i, (name, _, minus, plus) in enumerate(rows):
            if minus.handle_event(event):
                selected = i
                set_level(name, level(name) - 1)
            elif plus.handle_event(event):
                selected = i
                set_level(name, level(name) + 1)
            elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
                k = segment_at(event.x, event.y, ROW_TOPS[i][1])
                if k is not None:
                    selected = i
                    set_level(name, 0 if k == 1 and level(name) == 1 else k)   # 첫 칸을 다시 누르면 0
        for action, button in buttons:
            if button.handle_event(event):
                do(action)
                return


def update(dt):
    pass


def draw_window():
    fill_tl(LEFT + 8, TOP + 8, W, H, SHADOW)                     # 그림자
    fill_tl(LEFT + 4, TOP, W - 8, H, OUTLINE)                    # 테두리 (모서리 한 칸 깎기)
    fill_tl(LEFT, TOP + 4, W, H - 8, OUTLINE)
    fill_tl(LEFT + 8, TOP + 8, W - 16, H - 16, HIGHLIGHT)        # 안쪽 밝은 테
    fill_tl(LEFT + 12, TOP + 12, W - 24, H - 24, FACE)
    fill_tl(LEFT + 12, TOP + 88, W - 24, 4, OUTLINE)             # 제목 아래 구분선


def draw():
    draw_tl(img('windows/dim'), 0, 0)
    draw_window()
    title = '설정'
    draw_text(title, LEFT + (W - text_width(title, 48)) // 2, TOP + 24, 48, YELLOW)

    for i, (name, label, minus, plus) in enumerate(rows):
        top = ROW_TOPS[i][1]
        draw_text(label, LEFT + 40, top + 2, LABEL_SIZE, YELLOW if i == selected else TEXT)
        minus.draw()
        plus.draw()
        n = level(name)
        for k in range(sound.LEVEL_MAX):
            fill_tl(SEG_LEFT + k * (SEG_W + SEG_GAP), top, SEG_W, SEG_H, SEG_ON if k < n else SEG_OFF)

    hint = 'M: 소리 끄기/켜기' + ('  (지금 꺼짐)' if sound.muted else '')
    draw_text(hint, LEFT + (W - text_width(hint, 20)) // 2, TOP + 276, 20, DIM_TEXT)
    for _, button in buttons:
        button.draw()
