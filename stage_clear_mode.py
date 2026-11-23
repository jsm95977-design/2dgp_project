"""스테이지 클리어 창: 플레이 화면 위에 push_mode로 띄운다 (배치는 UI_GUIDE.md의 클리어 창)

이야기 지점(지역의 1/3·2/3·마지막 스테이지)을 처음 깼으면, 다음·뒤로 어느 쪽을 눌러도
그 이야기를 먼저 보여 주고 간다. 다음 스테이지가 새 지역이면 그 지역의 시작 이야기도 이어서 보여 준다."""
from pico2d import SDL_KEYDOWN, SDLK_ESCAPE, SDLK_RETURN, SDLK_SPACE

import game_framework
import play_mode
import stage_data
import story_data
from ui import img, draw_tl, draw_number, Button

WINDOW = (288, 120)
next_button = back_button = None
stars = score = 0
next_stage = None
pending = []          # 이번 클리어로 보여 줄 이야기 id


def find_next_stage(stage):
    """다음 번호 중 맵이 있는 첫 스테이지 (없으면 None)"""
    stages = stage_data.load_all()
    later = [s for s in stages if s > stage]
    return min(later) if later else None


def init():
    global next_button, back_button, stars, score, next_stage, pending
    game = play_mode.game
    stars, score = game.stars, game.score
    next_stage = find_next_stage(game.stage)
    pending = story_data.stories_after_clear(game.stage)
    next_button = Button('buttons/btn_next', WINDOW[0] + 144, WINDOW[1] + 336)
    next_button.enabled = next_stage is not None
    back_button = Button('buttons/icon_back', WINDOW[0] + 40, WINDOW[1] + 348, hit_h=64)


def finish():
    pass


def pause():
    pass


def resume():
    pass


def run_stories(ids, then):
    """이야기가 있으면 보여 주고 then(), 없으면 바로 then()"""
    if not ids:
        then()
        return
    import opening_mode
    opening_mode.play([scene for story_id in ids for scene in story_data.story_scenes(story_id)], then, ids)


def go_stage_select():
    import stage_select_mode
    stage = play_mode.game.stage
    run_stories(pending, lambda: stage_select_mode.show(stage))     # 그 스테이지가 든 지역의 선택 화면


def go_next_stage():
    stage = next_stage
    ids = list(pending)
    region = story_data.region_of(stage)[0]
    if region != story_data.region_of(play_mode.game.stage)[0]:     # 새 지역으로 넘어간다
        intro = story_data.intro_to_show(region)
        if intro:
            ids.append(intro)

    def start():
        play_mode.stage = stage
        game_framework.change_mode(play_mode)
    run_stories(ids, start)


def handle_events(events):
    for event in events:
        go_next = next_button.handle_event(event) or \
            (event.type == SDL_KEYDOWN and event.key in (SDLK_RETURN, SDLK_SPACE) and next_stage)
        if go_next:
            go_next_stage()
            return
        if back_button.handle_event(event) or (event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE):
            go_stage_select()
            return


def update(dt):
    play_mode.game.mascot.update(dt)


def draw():
    left, top = WINDOW
    draw_tl(img('windows/dim'), 0, 0)
    draw_tl(img('windows/clear_window'), left, top)
    for i in range(3):
        draw_tl(img('windows/star_full' if i < stars else 'windows/star_empty'), left + 208 + 76 * i, top + 136)
    draw_number('%06d' % min(score, 999999), left + 344, top + 244)
    if next_button.enabled:   # 다음 스테이지 맵이 없으면 버튼을 숨긴다
        next_button.draw()
    back_button.draw()
