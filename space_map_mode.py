"""우주 스테이지 선택: 행성 5개가 점선 길로 이어진 맵 (assets/pixel/maps/MAPS_GUIDE 시안의 '맵 화면')

- 배경 maps/space/map_bg (길이 그려져 있다), 제목 (16, 16), 뒤로 아이콘 (1192, 16)
- 노드(80x96)는 발판 중심 - (40, 76)에 그린다: 깬 행성 node_cleared, 지금 도전할 행성 node_current_0/1(깜빡임),
  열린 행성 node_open, 잠긴 행성 node_locked. 앞 행성을 깨야 다음 행성이 열린다.
- 지금 도전할 행성 위에 고른 캐릭터가 서 있다 (발판 중심 - (64, 124)에 128x128)
- 마지막으로 마우스를 올린 행성(처음엔 지금 행성)의 이름표와 별을 발판 아래에 보여 준다
- 깬 행성에 이야기가 있으면(달 기지·고리 행성·별무리) 이름표 근처 '스토리 보기'로 다시 본다
- 열린 행성을 누르면 바로 플레이. F1: 마우스를 올린(없으면 지금) 행성 편집 (잠겨 있어도)
"""
import sys

from pico2d import SDL_KEYDOWN, SDLK_ESCAPE, SDLK_F1, SDLK_RETURN, SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_BUTTON_LEFT

import game_framework
import sound
import stage_data
import story_data
from mascot import Mascot
from ui import img, draw_tl, draw_hint_bar, text_width, inside, Button, TextButton

NODES = [(256, 512), (488, 368), (712, 512), (928, 344), (1136, 168)]   # 발판 중심 (스테이지 1~5)
NODE_W, NODE_H = 80, 96
BLINK = 0.4
NOTICE_TIME = 1.4
REGION = 2                 # story_data.REGIONS의 우주

back_button = None
mascot = None
hover = None               # 마우스가 올라간 노드 번호 (0~4)
focus = 0                  # 이름표를 보여 줄 노드 (마지막으로 마우스를 올린 노드, 처음엔 지금 노드)
story_button = None        # focus 행성의 '스토리 보기' (깬 행성에 이야기가 있을 때만)
progress = {}
edited = set()
timer = 0.0
notice, notice_timer = '', 0.0


def stage_of(i):
    return story_data.first_stage(REGION) + i


def cleared(i):
    return progress.get(stage_of(i), {}).get('stars', 0) > 0


def unlocked(i):
    return i == 0 or cleared(i - 1)


def current():
    """지금 도전할 행성: 아직 안 깬 첫 행성 (모두 깼으면 마지막)"""
    for i in range(len(NODES)):
        if not cleared(i):
            return i
    return len(NODES) - 1


def node_at(x, y):
    for i, (cx, cy) in enumerate(NODES):
        if inside(x, y, cx - NODE_W // 2, cy - 76, NODE_W, NODE_H):
            return i
    return None


def play(i):
    global notice, notice_timer
    if not unlocked(i):
        notice, notice_timer = '앞 행성을 먼저 지나가야 해요!', NOTICE_TIME
        return
    if stage_of(i) not in edited:
        notice, notice_timer = '아직 맵이 없는 행성이에요', NOTICE_TIME
        return
    import play_mode
    play_mode.stage = stage_of(i)
    game_framework.change_mode(play_mode)


def replay_ids(i):
    """i번 행성에서 다시 볼 이야기 (깬 행성만)"""
    return story_data.stage_stories(stage_of(i)) if cleared(i) else []


def make_story_button(i):
    """이름표·별 아래에 두고, 화면 아래로 넘치면 이름표 오른쪽(오른쪽 끝이면 왼쪽)에 둔다"""
    if not replay_ids(i):
        return None
    cx, cy = NODES[i]
    name = img('maps/space/stage_name_%d' % (i + 1))
    button = TextButton('스토리 보기', cx, cy + 28 + name.h + 40)
    if button.top + button.h > 640:
        label_left = min(max(8, cx - name.w // 2), 1272 - name.w)
        button.top = cy + 40
        button.left = label_left + name.w + 12
        if button.left + button.w > 1272:
            button.left = label_left - 12 - button.w
    return button


def set_focus(i):
    global focus, story_button
    if i != focus or story_button is None:
        focus = i
        story_button = make_story_button(i)


def replay_story(i):
    ids = replay_ids(i)
    import opening_mode
    import stage_select_mode
    opening_mode.play([scene for story_id in ids for scene in story_data.story_scenes(story_id)],
                      lambda: stage_select_mode.enter(REGION))


def go_back():
    import region_select_mode
    game_framework.change_mode(region_select_mode)


def open_editor():
    import stage_edit_mode
    stage_edit_mode.stage = stage_of(hover if hover is not None else focus)
    game_framework.change_mode(stage_edit_mode)


def init():
    global back_button, mascot, hover, progress, edited, timer, notice_timer, focus, story_button
    sound.music('bgm_title')
    back_button = Button('buttons/icon_back', 1192, 16, hit_h=64)
    progress = stage_data.load_progress()
    edited = set(stage_data.load_all())
    cx, cy = NODES[current()]
    mascot = Mascot(cx, cy - 60, 128)
    hover = None
    timer = notice_timer = 0.0
    focus, story_button = current(), None
    set_focus(focus)


def finish():
    pass


def pause():
    pass


def resume():
    pass


def handle_events(events):
    global hover
    for event in events:
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            import options_mode
            options_mode.open_options()
            return
        if event.type == SDL_KEYDOWN and event.key == SDLK_F1:
            open_editor()
            return
        if event.type == SDL_KEYDOWN and event.key == SDLK_RETURN:
            play(current())
            return
        if back_button.handle_event(event):
            go_back()
            return
        if story_button and story_button.handle_event(event):
            replay_story(focus)
            return
        if event.type == SDL_MOUSEMOTION:
            hover = node_at(event.x, event.y)
            if hover is not None:
                set_focus(hover)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            i = node_at(event.x, event.y)
            if i is not None:
                play(i)
                if game_framework.stack[-1] is not sys.modules[__name__]:
                    return


def update(dt):
    global timer, notice_timer
    timer += dt
    notice_timer = max(0.0, notice_timer - dt)
    mascot.update(dt)


def draw_label(i):
    """행성 이름표 (발판 아래 가운데) + 별 3개"""
    cx, cy = NODES[i]
    name = img('maps/space/stage_name_%d' % (i + 1))
    left = min(max(8, cx - name.w // 2), 1272 - name.w)
    draw_tl(name, left, cy + 28)
    stars = progress.get(stage_of(i), {}).get('stars', 0)
    for k in range(3):
        star = img('windows/star_small_full' if k < stars else 'windows/star_small_empty')
        draw_tl(star, cx - 49 + 34 * k, cy + 28 + name.h + 4)


def draw():
    draw_tl(img('maps/space/map_bg'), 0, 0)
    draw_tl(img('maps/space/map_title'), 16, 16)
    back_button.draw()
    now = current()
    for i, (cx, cy) in enumerate(NODES):
        if cleared(i):
            node = 'node_cleared'
        elif i == now:
            node = 'node_current_%d' % (int(timer / BLINK) % 2)
        elif unlocked(i):
            node = 'node_open'
        else:
            node = 'node_locked'
        draw_tl(img('maps/space/' + node), cx - NODE_W // 2, cy - 76)
    mascot.draw()
    draw_label(focus)
    if story_button:
        story_button.draw()
    if notice_timer > 0:
        draw_hint_bar(notice, 640 - (text_width(notice, 24) + 24) // 2, 196, 24)
    draw_hint_bar('행성을 누르면 출발! (앞 행성을 깨야 다음 행성이 열려요)   F1: 편집 모드', 24, 672)
