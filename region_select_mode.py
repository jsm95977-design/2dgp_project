"""지역 선택: 큐브마을 / 지구 / 우주 (UI_GUIDE.md의 '지역 선택')

- 잠긴 지역은 회색 아이콘·흐린 이름표이고 클릭해도 반응하지 않는다.
  앞 지역의 스테이지를 모두 깨면 다음 지역이 열린다 (story_data.is_unlocked).
- 마우스를 올리면 _hover 아이콘. 이름표 아래에 깬 스테이지 수 (★ 12/30).
- F1: 마우스가 올라간 지역은 잠겨 있어도 스테이지 선택으로 들어간다 (맵 편집용).
- 지구·우주에 처음 들어갈 때는 그 지역의 시작 이야기를 먼저 보여 준다.
- 아이콘 위 '스토리 보기' 버튼: 큐브마을은 오프닝, 지구·우주는 시작 이야기 + 지금까지 본 이야기를 다시 보여 준다.
  잠긴 지역은 아직 볼 수 없다고 안내한다.
"""
import sys

from pico2d import SDL_KEYDOWN, SDLK_ESCAPE, SDLK_F1, SDLK_F2, SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_BUTTON_LEFT

import game_framework
import sound
import stage_data
import story_data
from settings import HEIGHT
from ui import img, draw_tl, draw_hint_bar, text_width, inside, Button, TextButton

ICON = 192
ICON_POS = {'village': (144, 256), 'earth': (544, 224), 'space': (944, 256)}
NAME_POS = {'village': (114, 460), 'earth': (560, 428), 'space': (960, 460)}
TITLE_POS = (432, 40)
DIGIT_W, DIGIT_H = 28, 36
DIGITS = '0123456789+x/'
STORY_BUTTON_GAP = 60     # 아이콘 위쪽에서 버튼 위쪽까지
NOTICE_TIME = 1.6

back_button = None
hover = None          # 마우스가 올라간 지역 번호
cleared = []
story_buttons = []    # 지역마다 '스토리 보기' 버튼
notice, notice_timer = '', 0.0   # '준비 중' 같은 잠깐 뜨는 안내


def region_at(x, y):
    for i, region in enumerate(story_data.REGIONS):
        if inside(x, y, *ICON_POS[region['key']], ICON, ICON):
            return i
    return None


def unlocked(i):
    return story_data.is_unlocked(i, cleared)


def open_region(i, story=True):
    """지역의 스테이지 선택으로. 처음 들어가는 지역이면 시작 이야기부터 (story=False면 건너뜀, F1 편집용)"""
    import stage_select_mode
    intro = story_data.intro_to_show(i) if story else None
    if intro:
        import opening_mode
        opening_mode.play(story_data.story_scenes(intro), lambda: stage_select_mode.enter(i), ids=[intro])
        return
    stage_select_mode.enter(i)


def show_story(i):
    """그 지역 이야기를 보여 준다. 아직 없으면 준비 중 안내"""
    global notice, notice_timer
    region = story_data.REGIONS[i]
    import opening_mode
    if i == 0:
        opening_mode.play(story_data.OPENING)
        return
    if not unlocked(i):
        notice, notice_timer = '%s에 가면 이야기를 볼 수 있어요!' % region['name'], NOTICE_TIME
        return
    scenes = [scene for story_id in story_data.replay_ids(i) for scene in story_data.story_scenes(story_id)]
    opening_mode.play(scenes, lambda: game_framework.change_mode(sys.modules[__name__]))


def start_demo():
    import play_mode
    play_mode.stage = stage_data.DEMO_STAGE
    game_framework.change_mode(play_mode)


def go_back():
    import mode_select_mode
    game_framework.change_mode(mode_select_mode)


def init():
    global back_button, hover, cleared, story_buttons, notice_timer
    sound.music('bgm_title')
    back_button = Button('buttons/icon_back', 16, 16, hit_h=64)
    story_buttons = [TextButton('스토리 보기', ICON_POS[r['key']][0] + ICON // 2,
                                ICON_POS[r['key']][1] - STORY_BUTTON_GAP)
                     for r in story_data.REGIONS]
    notice_timer = 0.0
    hover = None
    cleared = story_data.cleared_counts(stage_data.load_progress())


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
            options_mode.open_options()      # 설정 창 (뒤로가기는 왼쪽 위 버튼)
            return
        if event.type == SDL_KEYDOWN and event.key == SDLK_F1 and hover is not None:
            open_region(hover, story=False)       # 편집용: 잠긴 지역도 들어간다 (이야기 없이)
            return
        if event.type == SDL_KEYDOWN and event.key == SDLK_F2:
            start_demo()                          # 시연용 스테이지 (번호·기록과 상관없음)
            return
        if back_button.handle_event(event):
            go_back()
            return
        clicked_story = None
        for i, button in enumerate(story_buttons):
            if button.handle_event(event):
                clicked_story = i
        if clicked_story is not None:
            show_story(clicked_story)
            return
        if event.type == SDL_MOUSEMOTION:
            hover = region_at(event.x, event.y)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            i = region_at(event.x, event.y)
            if i is not None and unlocked(i):
                open_region(i)
                return


def update(dt):
    global notice_timer
    notice_timer = max(0.0, notice_timer - dt)


def draw_small_number(text, left, top):
    digits = img('region/digits_small')
    for n, ch in enumerate(text):
        k = DIGITS.index(ch)
        digits.clip_draw(k * DIGIT_W, 0, DIGIT_W, DIGIT_H, left + n * DIGIT_W + DIGIT_W / 2, HEIGHT - top - DIGIT_H / 2)


def draw():
    draw_tl(img('region/region_select_bg'), 0, 0)
    draw_tl(img('region/title_region_select'), *TITLE_POS)
    back_button.draw()
    for i, region in enumerate(story_data.REGIONS):
        key = region['key']
        files = {k: v[:-4] for k, v in story_data.region_files(key).items()}
        open_ = unlocked(i)
        if not open_:
            icon = files['icon_locked']
        else:
            icon = files['icon_hover'] if hover == i else files['icon']
        draw_tl(img(icon), *ICON_POS[key])
        name_left, name_top = NAME_POS[key]
        draw_tl(img(files['name'] if open_ else files['name_locked']), name_left, name_top)
        if open_:   # 진행도: ★ 깬 수/전체
            text = '%d/%d' % (cleared[i], region['stages'])
            x0 = ICON_POS[key][0] + ICON // 2 - (DIGIT_W * len(text) + 36) // 2
            draw_tl(img('windows/star_small_full'), x0, name_top + 94)
            draw_small_number(text, x0 + 36, name_top + 94)
    for button in story_buttons:
        button.draw()
    if notice_timer > 0:
        draw_hint_bar(notice, 640 - (text_width(notice, 24) + 24) // 2, 600, 24)
