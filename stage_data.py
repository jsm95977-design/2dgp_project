"""스테이지 맵 저장/불러오기 (로직 전용, pico2d 없음)

stages.json 한 파일에 스테이지 번호별로 저장한다. 게임을 껐다 켜도 남는다.
{
  "1": {"turns": 10, "goal_type": "lines", "goal": 3, "goal_color": "red", "message": "말풍선 대사",
        "cells": [[null, ["block", "red"], ["obstacle", 2], ...], ...]   # 8x8, [0]이 맨 위 줄
  },
  ...
}
칸 값은 board.Board와 같다: None(빈칸) / ["block", 색] / ["obstacle", 내구도]
특수 블록: ["steel", 0] / ["bomb", 1~3] / ["sun", 0] / ["moon", 0]

목표 (goal_type → goal의 뜻):
  lines  줄 goal개 지우기          score  점수 goal점 모으기
  color  goal_color 블록 goal개 부수기 (줄 삭제로)
  stones 돌(방해) 블록 goal개 부수기 (내구도가 다 닳아 사라진 것)
예전 파일의 goal_lines는 lines 목표로 읽는다. 맵의 해·달은 목표와 상관없이 모두 획득해야 한다.
"""
import json
import os

from config import BOARD_SIZE, COLORS

STAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stages.json')
PROGRESS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stage_progress.json')   # 클리어 기록
# 시연용 스테이지: 지역 번호와 상관없이 지역 선택에서 F2로 들어간다. 맵은 따로 저장하고 기록도 남기지 않는다.
DEMO_STAGE = 1000
DEMO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'demo_stage.json')
DEFAULT_TURNS = 10
DEFAULT_GOAL_LINES = 3
TURNS_RANGE = (1, 99)
GOAL_TYPES = ('lines', 'score', 'color', 'stones')
GOAL_NAMES = {'lines': '줄 지우기', 'score': '점수 모으기', 'color': '색 블록 부수기', 'stones': '돌 블록 부수기'}
GOAL_RANGES = {'lines': (1, 99), 'score': (100, 99900), 'color': (1, 99), 'stones': (1, 99)}
GOAL_STEPS = {'lines': 1, 'score': 100, 'color': 1, 'stones': 1}       # 편집 모드 화살표 한 번
GOAL_DEFAULTS = {'lines': 3, 'score': 1000, 'color': 10, 'stones': 3}
COLOR_NAMES = {'red': '빨강', 'orange': '주황', 'yellow': '노랑', 'green': '초록', 'blue': '파랑', 'white': '흰색'}
MESSAGE_MAX = 40          # 말풍선 대사 최대 글자 수 (말풍선 3줄)


def empty_stage():
    return {'turns': DEFAULT_TURNS, 'goal_type': 'lines', 'goal': DEFAULT_GOAL_LINES, 'goal_color': COLORS[0],
            'message': '',
            'cells': [[None] * BOARD_SIZE for _ in range(BOARD_SIZE)]}


def load_all():
    try:
        with open(STAGE_FILE, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return {int(k): normalize(v) for k, v in data.items()}


def normalize(stage):
    """파일에서 읽은 값을 검사해 빠진 값은 기본값으로 채운다 (손으로 고친 파일 대비)"""
    result = empty_stage()
    result['turns'] = clamp(int(stage.get('turns', DEFAULT_TURNS)), *TURNS_RANGE)
    goal_type = stage.get('goal_type', 'lines')
    if goal_type not in GOAL_TYPES:
        goal_type = 'lines'
    goal = stage.get('goal', stage.get('goal_lines', GOAL_DEFAULTS[goal_type]))   # 예전 파일은 goal_lines
    result['goal_type'] = goal_type
    result['goal'] = clamp(int(goal), *GOAL_RANGES[goal_type])
    color = stage.get('goal_color', COLORS[0])
    result['goal_color'] = color if color in COLORS else COLORS[0]
    message = stage.get('message', '')
    result['message'] = message[:MESSAGE_MAX] if isinstance(message, str) else ''
    cells = stage.get('cells') or []
    for r, row in enumerate(cells[:BOARD_SIZE]):
        for c, cell in enumerate(row[:BOARD_SIZE]):
            if not (isinstance(cell, list) and len(cell) == 2):
                continue
            kind, value = cell
            if valid_cell(kind, value):
                result['cells'][r][c] = (kind, value)
    return result


VALID_VALUES = {
    'obstacle': (1, 2, 3),
    'steel': (0,),
    'bomb': (1, 2, 3),       # 남은 턴
    'sun': (0,),             # 맵에서는 항상 활성화 전
    'moon': (0, 1, 2, 3),    # 편집 모드는 빈 달만 놓는다. 시연 맵은 반달부터 시작
}


def valid_cell(kind, value):
    if kind == 'block':
        return value in COLORS
    return value in VALID_VALUES.get(kind, ())


def clamp(value, low, high):
    return max(low, min(high, value))


def load(stage):
    if stage == DEMO_STAGE:
        return load_demo()
    return load_all().get(stage, empty_stage())


def load_demo():
    try:
        with open(DEMO_FILE, encoding='utf-8') as f:
            return normalize(json.load(f))
    except (OSError, ValueError):
        return empty_stage()


def has_map(stage):
    return stage in load_all()


def load_progress():
    """클리어 기록 {스테이지: {'stars': 0~3, 'best': 최고 점수}}"""
    try:
        with open(PROGRESS_FILE, encoding='utf-8') as f:
            raw = json.load(f)
        return {int(k): {'stars': int(v.get('stars', 0)), 'best': int(v.get('best', 0))} for k, v in raw.items()}
    except (OSError, ValueError, AttributeError):
        return {}


def record_result(stage, stars, score):
    """별과 점수는 더 좋을 때만 덮어쓴다 (실패는 stars=0). 시연 스테이지는 남기지 않는다"""
    if stage == DEMO_STAGE:
        return
    progress = load_progress()
    old = progress.get(stage, {'stars': 0, 'best': 0})
    progress[stage] = {'stars': max(old['stars'], stars), 'best': max(old['best'], score)}
    write_json(PROGRESS_FILE, {str(k): v for k, v in sorted(progress.items())})


def write_json(path, value):
    """임시 파일에 쓰고 바꿔치기해서, 쓰다가 꺼져도 기존 파일이 깨지지 않게 한다"""
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def save(stage, data):
    """한 스테이지를 저장한다. 임시 파일에 쓰고 바꿔치기해서, 쓰다가 꺼져도 기존 파일이 깨지지 않는다."""
    all_stages = load_all()
    all_stages[stage] = data
    serializable = {str(k): {'turns': v['turns'], 'goal_type': v['goal_type'], 'goal': v['goal'],
                             'goal_color': v['goal_color'], 'message': v.get('message', ''),
                             'cells': [[list(cell) if cell else None for cell in row] for row in v['cells']]}
                    for k, v in sorted(all_stages.items())}
    write_json(STAGE_FILE, serializable)
