import sys
import os
import shutil
import json
import re
import subprocess
import tempfile
import traceback
from pathlib import Path
from datetime import datetime
import wordninja
from thefuzz import process, fuzz
from PyQt6.QtWidgets import (QApplication, QMainWindow, QLabel, QVBoxLayout, 
                             QWidget, QPushButton, QFileDialog, QTextEdit, QMessageBox,
                             QListWidget, QHBoxLayout, QLineEdit, QDialog, QTableWidget,
                             QTableWidgetItem, QHeaderView, QGroupBox, QGridLayout,
                             QCheckBox, QScrollArea)
from PyQt6.QtCore import Qt, QThread, QUrl, pyqtSignal, QTimer
from PyQt6.QtGui import QColor, QDesktopServices, QShortcut, QKeySequence
from PyQt6.QtWidgets import QGridLayout, QAbstractItemView, QMenu
from dictionary_rules import WordDictionary, validate_typo_rules
from split_dialog import SplitDialog
from split_engine import collect_input_files

APP_NAME = "Aseprite Tag Tools"
APP_VERSION = "0.5.0"
APP_BUILD = "dev"
APP_COMMIT = "unknown"
APP_BUILD_DATE = "unknown"

try:
    from _build_info import BUILD_HASH, FULL_COMMIT, BUILD_DATE
    APP_BUILD = BUILD_HASH
    APP_COMMIT = FULL_COMMIT
    APP_BUILD_DATE = BUILD_DATE
except Exception:
    pass

APP_RELEASE_NAME = f"{APP_NAME} v{APP_VERSION}"
APP_FULL_VERSION = f"v{APP_VERSION} ({APP_BUILD})"

# --- Global Dictionary Configuration ---
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
DICT_FILE_PATH = os.path.join(APP_DIR, "custom_dictionary.json")
SETTINGS_FILE_PATH = os.path.join(APP_DIR, "settings.json")
LOG_FILE_PATH = os.path.join(APP_DIR, "aseprite_tag_master_error.log")
DEFAULT_ASEPRITE_PATH = r"C:\Program Files (x86)\Steam\steamapps\common\Aseprite\aseprite.exe"
ASEPRITE_TIMEOUT_SECONDS = 60
COLLISION_ISSUE = "이름 충돌 위험"
EXPLICIT_TYPO_ISSUE = "명시적 오타 교정"
FUZZY_SUGGESTION_ISSUE = "스펠링 제안"
NAMING_ISSUE = "네이밍 규칙 위반"
REPLACE_ISSUE = "일괄 단어 치환"
LOOP_REPEAT_ISSUE = "Loop 속성(Repeat) 누락"
CORRECTION_NONE = "none"
CORRECTION_EXPLICIT_TYPO = "explicit_typo"
CORRECTION_FUZZY_SUGGESTION = "fuzzy_suggestion"
AMBIGUOUS_ISSUE = "표기 확인 필요"
LEGACY_TYPO_WORDS = {"backt", "mutantl"}
AMBIGUOUS_SPELLINGS = {
    "colorchange": ("복합어 표기를 확인하세요.", ("ColorChange",)),
    "ultskill": ("축약어와 단어의 경계를 확인하세요.", ("UltSkill",)),
    "deactive": ("비활성 상태는 Inactive, 비활성화 동작은 Deactivate입니다.", ("Inactive", "Deactivate")),
}
DEFAULT_DICTIONARY = [
    # 기존 추출된 핵심 단어들
    "Attack", "Ready", "Groggy", "End", "(Loop)", "Channeling", "Break", "Idle", "Walk", "Run", 
    "Jump", "Fall", "Hit", "Dead", "Skill", "Ultimate", "Phase", "Start", "Intro", "Outro", 
    "Chase", "Dash", "Active", "Combo", "Recovery", "Swap", "Action", "Trait", "Charging", 
    "Finish", "Turn", "Axe", "Swing", "Front", "Back", "Power", "Wave", "Heft",
    "Grind", "Stomp", "First", "Second", "Overdrive", "Lightning", "Orb",
    "Thunder", "Riding", "Flip", "Loop", "Scratch", "Aerial", "Down", "Raise", "Move", 
    "Smash", "Fire", "Ball", "Crush", "Slough", "Vomit", "Deactive", "Land", "Airborne", 
    "Rise", "Teleport", "Soul", "Guard", "Bomb", "Rush", "Final", "Full", "Double", "Slash", 
    "Repeat", "Default", "Activate", "Deactivate", "Crystal", "Shoot", "Pounce", "Bedivere", 
    "Expose", "Enhanced", "Last", "Talk", "Tag", "Change", "Pierce", "Vertical", "Javelin", 
    "Dive", "Throw", "Punish", "Thrust", "Counter", "Landing", "Stand", "Cloak", "Off", 
    "Ascend", "Gather", "Casting", "Get", "Weapon", "Human", "Rising", "Call", "Horse", 
    "Chopping", "Tackle", "Uppercut", "Roar", "Mob", "Grab", "Success", "Fail", "Drop", 
    "Explosion", "Destroyed", "Normal", "Mutant", "Shop", "Boss", "Gate",
    "Bloodlust", "Calm", "Enter", "Main", "Exit",
    
    # [새롭게 대량 추가된 게임 개발용 단어 사전]
    # 애니메이션 상태 / 전환 / 기본 행동
    "Transition", "Blend", "Wait", "Cancel", "Interrupt", "Stun", "Knockback", "Knockdown", 
    "Flinch", "Parry", "Dodge", "Evade", "Roll", "Slide", "Hover", "Fly", "Crouch", "Crawl", 
    "Climb", "Swim", "Spawn", "Despawn", "Die", "Revive", "Resurrect", "Sleep", "Wake",
    "Stop", "Go", "Play", "Pause", "Resume", "Skip", "Next", "Prev", "Previous", "Clear",
    "Block", "Avoid", "Escape", "Catch", "Hold", "Pull", "Push", "Lift",
    
    # 신체 부위 / 방향 / 위치
    "Head", "Body", "Arm", "Leg", "Hand", "Foot", "Left", "Right", "Top", "Bottom", 
    "Upper", "Lower", "Forward", "Backward", "Center", "Core", "Tail", "Wing", "Horn",
    "Eye", "Mouth", "Face", "Neck", "Chest", "Shoulder", "Knee", "Toe",
    "Up", "Mid", "Middle", "Side", "Edge", "Corner", "Inside", "Outside",
    
    # 무기 / 장비 / 도구
    "Sword", "Shield", "Bow", "Arrow", "Gun", "Rifle", "Spear", "Dagger", "Staff", 
    "Wand", "Hammer", "Whip", "Blade", "Cannon", "Bullet", "Missile", "Projectile",
    "Armor", "Helmet", "Gloves", "Boots", "Ring", "Amulet", "Cape", "Belt", "Bag", "Potion",
    
    # 속성 / 마법 / 이펙트
    "Ice", "Water", "Wind", "Earth", "Nature", "Poison", "Toxic", "Venom", "Light", "Holy",
    "Dark", "Shadow", "Magic", "Spell", "Aura", "Barrier", "Heal", "Buff", "Debuff",
    "Burst", "Spark", "Smoke", "Dust", "Blood", "Gore", "Impact", "Hitbox", "Hurtbox",
    "Fireball", "Frost", "Flame", "Shock", "Burn", "Freeze", "Slow", "Haste",
    
    # UI 및 시스템 / 기타
    "Icon", "Cursor", "Select", "Click", "Press", "Release", "Drag", 
    "Open", "Close", "Show", "Hide", "Fade", "Zoom", "Pan", "Scroll", "Alert", "Warning",
    "Base", "Effect", "FX", "VFX", "SFX", "Particle", "Spine", "Skeletal", "Sprite",
    "Menu", "Button", "Text", "Font", "Label", "Title", "Window", "Panel", "Tab", "Slot",
    "Level", "Stage", "Room", "Area", "Zone", "Map", "World", "Quest", "Task", "Mission",
    "Assist", "Dual", "Extra", "Leader", "Chivalry", "Just", "Strike", "Diagonal", "Horizontal",
    "Leftward", "Rightward", "Rotate", "Rotation", "Spin", "Clockwise", "Counterclockwise",
    "Sprint", "Retreat", "Advance", "Strafe", "Leap", "Animation", "Motion", "Frame", "Pose", "Keyframe",
    "Charge", "Charged", "Kick", "Punch", "Bash", "Damage", "Damaged", "Injured", "Death", "Hurt",
    "Inactive", "Defense", "Defence", "Defend", "Reflect", "Absorb", "Scythe", "Katana", "Rapier",
    "Greatsword", "Crossbow", "Electric", "Blizzard", "Tornado", "Earthquake", "Shockwave",
    "Cyclone", "Eruption", "Transform", "Transformation", "Awaken", "Awakening", "Finger", "Palm",
    "Fist", "Elbow", "Heel", "Claw", "Jaw", "Prepare", "Preparation", "Recoil", "Ult",
    "HP", "MP", "UI", "NPC", "AoE", "ATK", "DEF", "ColorChange", "UltSkill",
]
DEFAULT_TYPO_CORRECTIONS = {
    "attck": "Attack",
    "recovry": "Recovery",
    "chanelling": "Channeling",
    "backt": "Back",
    "mutantl": "Mutant",
}

def get_version_text():
    return f"Version: v{APP_VERSION} | Build: {APP_BUILD}"

def format_about_message():
    return (
        f"{APP_NAME}\n"
        f"Version: v{APP_VERSION}\n"
        f"Build: {APP_BUILD}\n\n"
        "주요 변경:\n"
        "- 저장 안정성 강화\n"
        "- 백업 및 저장 후 검증\n"
        "- 태그명 충돌 차단\n"
        "- 명시적 오타 교정 / 스펠링 제안 분리\n"
        "- 리포트 요약\n"
        "- 문제 없음 / 분석 실패 상태 분리\n"
        "- 저장 완료 요약"
    )

def merge_dictionary(words):
    return normalize_words(DEFAULT_DICTIONARY + [
        word for word in words if str(word).strip().casefold() not in LEGACY_TYPO_WORDS])


def load_dictionary():
    if os.path.exists(DICT_FILE_PATH):
        try:
            with open(DICT_FILE_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return dictionary_with_rules(merge_dictionary(data))
        except Exception as e:
            write_error_log("Failed to load custom dictionary; using defaults.", e)
    return dictionary_with_rules(merge_dictionary([]))


def dictionary_with_rules(words):
    raw = load_settings().get("typo_corrections", {})
    try:
        dormant = dormant_typo_rules(raw, words)
        rules = validate_typo_rules([(key, value) for key, value in raw.items() if key not in dormant],
                                    words, DEFAULT_TYPO_CORRECTIONS) if isinstance(raw, dict) else {}
    except ValueError as exc:
        write_error_log("Invalid user typo rules; rules ignored.", exc)
        rules = {}
    return WordDictionary(words, rules)


def dormant_typo_rules(raw, words):
    """Keep saved rules that are shadowed by the updated vocabulary on disk."""
    if not isinstance(raw, dict):
        return {}
    normal = {word.casefold() for word in words}
    return {key: value for key, value in raw.items()
            if key.casefold() in normal or (key.casefold() in LEGACY_TYPO_WORDS and
               isinstance(value, str) and value.casefold() != DEFAULT_TYPO_CORRECTIONS[key.casefold()].casefold())}


def save_lexicon(words, rules):
    words = merge_dictionary(words)
    rules = validate_typo_rules(list(rules.items()), words, DEFAULT_TYPO_CORRECTIONS)
    settings = load_settings()
    settings["typo_corrections"] = {**dormant_typo_rules(settings.get("typo_corrections"), words), **rules}
    paths = [DICT_FILE_PATH, SETTINGS_FILE_PATH]
    originals = {p: Path(p).read_bytes() if os.path.exists(p) else None for p in paths}
    staged = []
    replaced = []
    try:
        for path, value in zip(paths, (words, settings)):
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=os.path.dirname(path),
                                             delete=False, suffix=".tmp") as stream:
                staged.append(stream.name)
                json.dump(value, stream, indent=4, ensure_ascii=False)
        for path, temp in zip(paths, staged):
            os.replace(temp, path)
            replaced.append(path)
    except OSError:
        for path in replaced:
            original = originals[path]
            if original is None:
                os.unlink(path)
            else:
                with open(path, "wb") as stream:
                    stream.write(original)
        raise
    finally:
        for temp in staged:
            if os.path.exists(temp):
                os.unlink(temp)

def save_dictionary(words_list):
    normalized_words = normalize_words(w for w in words_list
                                       if str(w).strip().casefold() not in LEGACY_TYPO_WORDS)
    with open(DICT_FILE_PATH, 'w', encoding='utf-8') as f:
        json.dump(normalized_words, f, indent=4, ensure_ascii=False)

def normalize_words(words_list):
    normalized = []
    seen = set()
    for word in words_list:
        clean_word = str(word).strip()
        if not clean_word:
            continue
        key = clean_word.lower()
        if key in seen:
            continue
        seen.add(key)
        normalized.append(clean_word)
    return normalized

def load_settings():
    if os.path.exists(SETTINGS_FILE_PATH):
        try:
            with open(SETTINGS_FILE_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception as e:
            write_error_log("Failed to load settings.", e)
    return {}

def save_settings(settings):
    with open(SETTINGS_FILE_PATH, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)

def write_error_log(message, exc=None):
    try:
        with open(LOG_FILE_PATH, 'a', encoding='utf-8') as f:
            f.write(f"\n=== {message} ===\n")
            if exc is not None:
                f.write("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    except Exception:
        pass

def lua_quote(value):
    return json.dumps(str(value), ensure_ascii=False)

def lua_path_quote(path):
    return lua_quote(str(path).replace("\\", "/"))

def run_aseprite_command(cmd, file_path=None, timeout=ASEPRITE_TIMEOUT_SECONDS):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        lines = [
            "Aseprite command timed out.",
            f"File: {file_path or '(none)'}",
            f"Timeout: {timeout} seconds",
            "Command:",
            " ".join(f'"{part}"' if " " in str(part) else str(part) for part in cmd),
            "stdout:",
            (e.stdout or "").strip() or "(empty)",
            "stderr:",
            (e.stderr or "").strip() or "(empty)",
        ]
        raise Exception("\n".join(lines)) from e

def describe_subprocess_failure(cmd, result, file_path=None):
    lines = [
        "Aseprite command failed.",
        f"File: {file_path or '(none)'}",
        f"Return code: {result.returncode}",
        "Command:",
        " ".join(f'"{part}"' if " " in str(part) else str(part) for part in cmd),
        "stdout:",
        result.stdout.strip() or "(empty)",
        "stderr:",
        result.stderr.strip() or "(empty)",
    ]
    return "\n".join(lines)

def correct_spelling_detailed(word, custom_dict, threshold=85, margin=8, *, allow_fuzzy=True, lookup=None):
    word_lower = word.lower()
    dict_lower = lookup if lookup is not None else {w.lower(): w for w in custom_dict if w.lower() not in LEGACY_TYPO_WORDS}
    
    if word_lower in dict_lower:
        return dict_lower[word_lower], CORRECTION_NONE

    if word_lower in getattr(custom_dict, "ignored_words", set()):
        return word.capitalize(), CORRECTION_NONE

    user_rules = getattr(custom_dict, "typo_rules", {})
    typo_target = user_rules.get(word_lower, DEFAULT_TYPO_CORRECTIONS.get(word_lower))
    if typo_target:
        typo_lower = typo_target.lower()
        if typo_lower in dict_lower:
            return dict_lower[typo_lower], CORRECTION_EXPLICIT_TYPO
        if word_lower in user_rules:
            return typo_target, CORRECTION_EXPLICIT_TYPO

    if not allow_fuzzy or word.isupper() or len(word) <= 2:
        return word[:1].upper() + word[1:], CORRECTION_NONE

    choices = list(dict_lower.keys())
    matches = process.extract(word_lower, choices, scorer=fuzz.ratio, limit=2)
    
    if matches and matches[0][1] >= threshold:
        best_match = matches[0]
        corrected_lower = best_match[0]
        second_score = matches[1][1] if len(matches) > 1 else 0

        if word_lower[0] != corrected_lower[0]:
            return word.capitalize(), CORRECTION_NONE
        if corrected_lower.endswith(word_lower) and corrected_lower != word_lower:
            return word.capitalize(), CORRECTION_NONE
        if abs(len(word_lower) - len(corrected_lower)) > 1:
            return word.capitalize(), CORRECTION_NONE
        if best_match[1] - second_score < margin:
            return word.capitalize(), CORRECTION_NONE
        
        corrected_word = dict_lower[corrected_lower]
        return corrected_word, CORRECTION_FUZZY_SUGGESTION
        
    return word.capitalize(), CORRECTION_NONE

def correct_spelling(word, custom_dict, threshold=85, margin=8):
    corrected_word, correction_type = correct_spelling_detailed(word, custom_dict, threshold, margin)
    return corrected_word, correction_type != CORRECTION_NONE

def format_tag_name(name, custom_dict):
    details = format_tag_name_details(name, custom_dict)
    return details['name'], details['is_loop'], bool(details['correction_types'])

def format_tag_name_details(name, custom_dict, review_choices=None, *, fuzzy_choices=None):
    is_loop = False
    correction_types = set()
    suggestions = []
    reviews = {}
    lookup = {w.lower(): w for w in custom_dict if w.lower() not in LEGACY_TYPO_WORDS}
    review_choices = review_choices or {}

    def fix(word, *, simple=False):
        key = word.lower()
        if key in AMBIGUOUS_SPELLINGS:
            reason, alternatives = AMBIGUOUS_SPELLINGS[key]
            if key == 'deactive' or word not in alternatives:
                reviews[key] = dict(word=word, reason=reason, alternatives=alternatives)
                choice = review_choices.get(key)
                return choice if choice in alternatives else word
        corrected, kind = correct_spelling_detailed(word, custom_dict, allow_fuzzy=simple, lookup=lookup)
        if kind != CORRECTION_NONE:
            correction_types.add(kind)
            if kind == CORRECTION_FUZZY_SUGGESTION:
                suggestions.append(dict(word=word, replacement=corrected))
                if fuzzy_choices is not None:
                    return corrected if fuzzy_choices.get(fuzzy_term_key(word)) == corrected else word
            return corrected
        if key in lookup:
            return corrected
        if simple and word.islower() and len(word) >= 6 and key not in getattr(custom_dict, 'ignored_words', ()):
            pieces = wordninja.split(word)
            if len(pieces) > 1 and ''.join(pieces) == word and all(len(p) >= 3 and p in lookup and
                                                                   p not in AMBIGUOUS_SPELLINGS for p in pieces):
                return ''.join(lookup[p] for p in pieces)
        return word[:1].upper() + word[1:]
    
    if "_(Loop)" in name:
        is_loop = True
        name = name.replace("_(Loop)", "")
    elif "(Loop)" in name:
        is_loop = True
        name = name.replace("(Loop)", "")
        
    def format_part(part):
        if not re.fullmatch(r'[A-Za-z0-9]+', part):
            return part  # Do not guess the meaning of punctuation or non-ASCII names.
        key = part.lower()
        if key in lookup or key in AMBIGUOUS_SPELLINGS:
            return fix(part)
        if not part.isalpha():
            # Preserve the identifier from the first digit, including suffix casing.
            leading = re.match(r'[A-Za-z]+', part)
            return fix(leading[0]) + part[leading.end():] if leading else part
        words = re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|$)', part)
        if len(words) > 1 and ''.join(words) == part:
            return ''.join(fix(word) for word in words)
        return fix(part, simple=True)

    final_name = "_".join(map(format_part, name.split('_')))
    if is_loop:
        final_name += "_(Loop)"
        
    return {
        'name': final_name,
        'is_loop': is_loop,
        'correction_types': correction_types,
        'suggestions': suggestions,
        'reviews': reviews,
    }

class AnalysisThread(QThread):
    log_signal = pyqtSignal(str)
    result_signal = pyqtSignal(dict)
    error_signal = pyqtSignal(str)

    def __init__(self, files, aseprite_path):
        super().__init__()
        self.files = files
        self.aseprite_path = aseprite_path

    def run(self):
        results = {}
        for file_path in self.files:
            try:
                tags = self.get_tags_from_file(file_path)
                results[file_path] = tags
            except Exception as e:
                write_error_log(f"Error reading {file_path}", e)
                self.error_signal.emit(f"Error reading {os.path.basename(file_path)}: {str(e)}")
        self.result_signal.emit(results)

    def get_tags_from_file(self, file_path):
        json_fd, json_path = tempfile.mkstemp(suffix=".json")
        os.close(json_fd)
        
        lua_script = r"""
local sprite = app.sprite
if not sprite then return end
local file = io.open(app.params["out_json"], "w")
local function json_escape(value)
    value = string.gsub(value, "\\", "\\\\")
    value = string.gsub(value, '"', '\\"')
    value = string.gsub(value, "\n", "\\n")
    value = string.gsub(value, "\r", "\\r")
    value = string.gsub(value, "\t", "\\t")
    return value
end
file:write("[")
for i, tag in ipairs(sprite.tags) do
    local name = json_escape(tag.name)
    file:write('{"name":"' .. name .. '", "repeats":' .. tostring(tag.repeats) .. '}')
    if i < #sprite.tags then file:write(",") end
end
file:write("]")
file:close()
"""
        lua_fd, lua_path = tempfile.mkstemp(suffix=".lua")
        with os.fdopen(lua_fd, 'w', encoding='utf-8') as f:
            f.write(lua_script)

        cmd = [
            self.aseprite_path, "-b", file_path,
            "--script-param", f"out_json={json_path}",
            "--script", lua_path
        ]
        
        try:
            result = run_aseprite_command(cmd, file_path)
            if result.returncode != 0:
                raise Exception(describe_subprocess_failure(cmd, result, file_path))

            with open(json_path, 'r', encoding='utf-8') as f:
                data = f.read()
                tags = json.loads(data) if data else []
            return tags
        finally:
            for temp_path in (json_path, lua_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass

class ApplyThread(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(dict)
    error_signal = pyqtSignal(str)

    def __init__(self, file_modifications, aseprite_path, backup_settings=None):
        super().__init__()
        self.file_modifications = file_modifications 
        self.aseprite_path = aseprite_path
        self.backup_settings = dict(backup_settings if backup_settings is not None else load_settings())

    def run(self):
        summary = {
            'success_files': [],
            'failed_files': [],
            'changed_tags': 0,
            'backup_verified_files': [],
            'save_verified_files': [],
        }
        for file_path, mods in self.file_modifications.items():
            if not mods:
                continue
            try:
                result = self.apply_to_file(file_path, mods)
                summary['success_files'].append(file_path)
                summary['changed_tags'] += result['changed_tags']
                if result.get('backup_verified'):
                    summary['backup_verified_files'].append(file_path)
                if result.get('save_verified'):
                    summary['save_verified_files'].append(file_path)
            except Exception as e:
                write_error_log(f"Error modifying {file_path}", e)
                summary['failed_files'].append({'file_path': file_path, 'reason': str(e)})
                self.error_signal.emit(f"Error modifying {os.path.basename(file_path)}: {str(e)}")
        self.finished_signal.emit(summary)

    def apply_to_file(self, file_path, mods):
        if not os.path.exists(file_path):
            raise Exception(f"원본 파일을 찾을 수 없습니다: {file_path}")
        if not os.path.isfile(file_path):
            raise Exception(f"파일이 아닙니다: {file_path}")
        before_size = os.path.getsize(file_path)
        if before_size <= 0:
            raise Exception(f"원본 파일 크기가 0입니다. 저장을 중단합니다: {file_path}")
        if not os.access(file_path, os.W_OK):
            raise Exception(f"원본 파일에 쓰기 권한이 없습니다: {file_path}")

        # Backups are verified before Lua is allowed to save the original.
        try:
            from backup_policy import create_backup
            backup_path = create_backup(file_path, self.backup_settings)
            self.log_signal.emit(f"백업 SHA-256 검증 완료: {backup_path}")
            backup_verified = True
        except Exception as e:
            raise Exception(f"백업 실패로 저장을 중단합니다: {e}") from e

        # 2. 기존 Lua 스크립트 실행 로직
        lua_script = """
local sprite = app.sprite
if not sprite then return end
local function set_tag(old_name, new_name, set_repeat)
    for i, tag in ipairs(sprite.tags) do
        if tag.name == old_name then
            tag.name = new_name
            if set_repeat then
                tag.repeats = 1
            end
        end
    end
end
"""
        for old_name, new_name, set_repeat in mods:
            set_repeat_str = "true" if set_repeat else "false"
            lua_script += f'\nset_tag({lua_quote(old_name)}, {lua_quote(new_name)}, {set_repeat_str})'
            self.log_signal.emit(f"[{os.path.basename(file_path)}] {old_name} => {new_name}")

        lua_script += f'\nsprite:saveAs({lua_path_quote(file_path)})\n'

        lua_fd, lua_path = tempfile.mkstemp(suffix=".lua")
        with os.fdopen(lua_fd, 'w', encoding='utf-8') as f:
            f.write(lua_script)

        cmd = [self.aseprite_path, "-b", file_path, "--script", lua_path]
        try:
            result = run_aseprite_command(cmd, file_path)
            if result.returncode != 0:
                raise Exception(describe_subprocess_failure(cmd, result, file_path))
            after_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
            if after_size <= 0:
                raise Exception("저장 후 파일이 없거나 크기가 0입니다.")
            self.verify_saved_tags(file_path, mods)
            return {
                'changed_tags': len(mods),
                'backup_verified': backup_verified,
                'save_verified': True,
                'backup_path': backup_path,
            }
        finally:
            try:
                os.remove(lua_path)
            except OSError:
                pass

    def verify_saved_tags(self, file_path, mods):
        tags = AnalysisThread([], self.aseprite_path).get_tags_from_file(file_path)
        for _, new_name, set_repeat in mods:
            matches = [tag for tag in tags if tag.get('name') == new_name]
            if not matches:
                raise Exception(f"저장 후 검증 실패: 태그를 찾을 수 없습니다: {new_name}")
            if set_repeat and not any(tag.get('repeats') == 1 for tag in matches):
                raise Exception(f"저장 후 검증 실패: Repeat=1이 반영되지 않았습니다: {new_name}")
        self.log_signal.emit(f"저장 후 검증 완료: {os.path.basename(file_path)}")

from ui_workspace import DictionaryDialog as DictEditorDialog

def fuzzy_term_key(word):
    return 'fuzzy:' + word.casefold()


def build_report_entries(analysis_data, custom_dict, replace_pairs=None, review_choices=None, skipped=None,
                         *, decide_fuzzy=False):
    replace_pairs = replace_pairs or []
    entries = []
    review_choices = review_choices or {}
    skipped = skipped or set()

    for file_path, tags in analysis_data.items():
        file_entries = []
        final_names = []

        for index, tag in enumerate(tags):
            entry_key = (file_path, index)
            original_name = tag['name']
            intermediate_name = original_name
            for f_str, r_str in replace_pairs:
                intermediate_name = intermediate_name.replace(f_str, r_str)

            decisions = review_choices.get(entry_key, {})
            details = format_tag_name_details(intermediate_name, custom_dict)
            terms = {key: dict(info, kind='name') for key, info in details['reviews'].items()}
            if decide_fuzzy:
                for suggestion in details['suggestions']:
                    word = suggestion['word']
                    terms[fuzzy_term_key(word)] = dict(
                        word=word, alternatives=(suggestion['replacement'],), kind='fuzzy',
                        reason="사전에서 철자가 비슷한 단어를 찾았습니다. 고유 이름이나 의도한 표기라면 유지하세요.")
            decisions = {key: value for key, value in decisions.items() if key in terms
                         and (value == "" or value in terms[key]['alternatives'])}
            new_name = details['name']
            if (decide_fuzzy and details['suggestions']) or any(decisions.values()):
                new_name = format_tag_name_details(intermediate_name, custom_dict, decisions,
                    fuzzy_choices=decisions if decide_fuzzy else None)['name']
            is_loop = details['is_loop']
            correction_types = details['correction_types']
            set_repeat = is_loop and tag.get('repeats') != 1
            reviews = details['reviews']
            pending_terms = [key for key in terms if key not in decisions]
            pending = bool(pending_terms)
            if entry_key in skipped:
                new_name, set_repeat = original_name, False
            final_name = new_name if (original_name != new_name or set_repeat) else original_name
            final_names.append(final_name)

            issues = []
            if original_name != intermediate_name:
                issues.append(REPLACE_ISSUE)
            if CORRECTION_EXPLICIT_TYPO in correction_types:
                issues.append(EXPLICIT_TYPO_ISSUE)
            if CORRECTION_FUZZY_SUGGESTION in correction_types:
                issues.append(FUZZY_SUGGESTION_ISSUE)
            if not correction_types and intermediate_name != details['name']:
                issues.append(NAMING_ISSUE)
            if set_repeat:
                issues.append(LOOP_REPEAT_ISSUE)
            if reviews:
                issues.append(AMBIGUOUS_ISSUE)
            has_changes = original_name != new_name or set_repeat

            file_entries.append({
                'file_path': file_path,
                'old_name': original_name,
                'new_name': new_name,
                'set_repeat': set_repeat,
                'issues': issues,
                'checked': has_changes and not pending and (decide_fuzzy or FUZZY_SUGGESTION_ISSUE not in issues),
                'suggestions': details['suggestions'],
                'repeat_before': tag.get('repeats'),
                'key': entry_key,
                'reviews': reviews,
                'decision_terms': terms,
                'pending_terms': pending_terms,
                'intermediate_name': intermediate_name,
                'pending': pending,
                'skipped': entry_key in skipped,
                'review_changed': any(decisions.values()),
                'has_changes': has_changes,
            })

        duplicate_names = {
            name for name in final_names
            if name and final_names.count(name) > 1
        }

        for entry in file_entries:
            if entry['new_name'] in duplicate_names and entry['old_name'] != entry['new_name']:
                entry['issues'].append(COLLISION_ISSUE)
                entry['checked'] = False
            if entry['issues']:
                entries.append(entry)

    return entries

def count_tags(analysis_data):
    return sum(len(tags) for tags in analysis_data.values())

def count_report_issues(entries):
    issue_counts = {}
    for entry in entries:
        for issue in entry['issues']:
            issue_counts[issue] = issue_counts.get(issue, 0) + 1
    return issue_counts

def can_apply_entry(entry):
    return (COLLISION_ISSUE not in entry['issues'] and not entry.get('pending')
            and not entry.get('skipped') and entry.get('has_changes', True))


def build_report_summary(analysis_data, entries, analysis_failures=None):
    analysis_failures = analysis_failures or []
    applicable_entries = [entry for entry in entries if can_apply_entry(entry)]
    return {
        'file_count': len(analysis_data),
        'tag_count': count_tags(analysis_data),
        'entry_count': len(entries),
        'applicable_count': len(applicable_entries),
        'checked_count': sum(1 for entry in applicable_entries if entry.get('checked')),
        'unchecked_suggestion_count': sum(
            1 for entry in applicable_entries
            if FUZZY_SUGGESTION_ISSUE in entry['issues'] and not entry.get('checked')
        ),
        'collision_count': sum(1 for entry in entries if COLLISION_ISSUE in entry['issues']),
        'issue_counts': count_report_issues(entries),
        'analysis_failure_count': len(analysis_failures),
    }

def format_report_summary_text(summary):
    issue_order = [
        NAMING_ISSUE,
        EXPLICIT_TYPO_ISSUE,
        FUZZY_SUGGESTION_ISSUE,
        AMBIGUOUS_ISSUE,
        LOOP_REPEAT_ISSUE,
        COLLISION_ISSUE,
        REPLACE_ISSUE,
    ]
    issue_counts = summary['issue_counts']
    issue_parts = [f"{'표기 판단 대상' if issue == AMBIGUOUS_ISSUE else issue}: {issue_counts.get(issue, 0)}"
                   for issue in issue_order]
    return (
        f"분석 파일 수: {summary['file_count']}  |  "
        f"분석 태그 수: {summary['tag_count']}  |  "
        f"수정 후보 수: {summary['entry_count']}  |  "
        f"적용 가능 항목 수: {summary['applicable_count']}  |  "
        f"기본 체크된 항목 수: {summary['checked_count']}  |  "
        f"체크 해제된 제안 수: {summary['unchecked_suggestion_count']}  |  "
        f"차단된 충돌 위험 수: {summary['collision_count']}  |  "
        f"분석 실패 파일 수: {summary['analysis_failure_count']}\n"
        + "  /  ".join(issue_parts)
    )

def format_no_issues_message(analysis_data):
    file_count = len(analysis_data)
    tag_count = count_tags(analysis_data)
    return (
        "검수 완료\n\n"
        "문제가 발견되지 않았습니다.\n\n"
        f"분석 파일 수: {file_count}\n"
        f"분석 태그 수: {tag_count}\n"
        "발견된 문제 수: 0\n\n"
        "네이밍 규칙 위반, 명시적 오타 교정, 스펠링 제안, Loop repeat 누락, 이름 충돌 위험 항목이 없습니다."
    )

def format_analysis_incomplete_message(analysis_data, analysis_failures):
    file_count = len(analysis_data)
    tag_count = count_tags(analysis_data)
    lines = [
        "검수 완료",
        "",
        "수정 후보는 없지만, 분석 실패 파일이 있어 전체를 문제 없음으로 볼 수 없습니다.",
        "",
        f"분석 성공 파일 수: {file_count}",
        f"분석 태그 수: {tag_count}",
        f"분석 실패 파일 수: {len(analysis_failures)}",
        "",
        "실패 파일:",
    ]
    lines.extend(f"- {failure}" for failure in analysis_failures)
    return "\n".join(lines)

def format_apply_summary_message(summary):
    lines = [
        "저장 완료 요약",
        "",
        f"성공 파일 수: {len(summary.get('success_files', []))}",
        f"실패 파일 수: {len(summary.get('failed_files', []))}",
        f"변경 태그 수: {summary.get('changed_tags', 0)}",
        f"백업 생성/검증 성공 파일 수: {len(summary.get('backup_verified_files', []))}",
        f"저장 후 검증 성공 파일 수: {len(summary.get('save_verified_files', []))}",
    ]
    failed_files = summary.get('failed_files', [])
    if failed_files:
        lines.extend(["", "실패 파일:"])
        for failure in failed_files:
            lines.append(f"- {os.path.basename(failure['file_path'])}: {failure['reason']}")
    return "\n".join(lines)

def detect_modification_collisions(analysis_data, file_modifications):
    collisions = []

    for file_path, mods in file_modifications.items():
        tags = analysis_data.get(file_path, [])
        selected_by_old_name = {}
        for old_name, new_name, _ in mods:
            selected_by_old_name[old_name] = new_name

        final_name_sources = {}
        changed_old_names = set(selected_by_old_name.keys())

        for tag in tags:
            original_name = tag['name']
            final_name = selected_by_old_name.get(original_name, original_name)
            final_name_sources.setdefault(final_name, []).append(original_name)

        for final_name, old_names in final_name_sources.items():
            unique_old_names = list(dict.fromkeys(old_names))
            if len(old_names) > 1 and any(old_name in changed_old_names for old_name in old_names):
                collisions.append({
                    'file_path': file_path,
                    'new_name': final_name,
                    'old_names': unique_old_names,
                })

    return collisions

def format_collision_message(collisions, max_items=10):
    lines = ["같은 파일 안에 중복 태그명이 생길 수 있어 저장을 시작하지 않았습니다.", ""]
    for collision in collisions[:max_items]:
        lines.append(f"파일: {os.path.basename(collision['file_path'])}")
        lines.append(f"충돌 결과 태그명: {collision['new_name']}")
        lines.append(f"관련 original tag: {', '.join(collision['old_names'])}")
        lines.append("")
    if len(collisions) > max_items:
        lines.append(f"...외 {len(collisions) - max_items}개 충돌")
    lines.append("충돌 항목을 체크 해제하거나 이름 규칙/치환 규칙을 조정한 뒤 다시 시도하세요.")
    return "\n".join(lines)

class ReportDialog(QDialog):
    def __init__(self, parent, analysis_data, custom_dict, replace_pairs=None, entries=None, analysis_failures=None):
        super().__init__(parent)
        from ui_theme import apply_theme, fit_window
        apply_theme()
        self.setWindowTitle("검수 리포트 (Check Report) - 체크 해제 시 적용 안됨")
        fit_window(self, 1200, 800)
        self.analysis_data = analysis_data
        self.custom_dict = custom_dict
        self.replace_pairs = replace_pairs or []
        self.entries = entries if entries is not None else build_report_entries(
            analysis_data, custom_dict, self.replace_pairs, decide_fuzzy=True)
        self.analysis_failures = analysis_failures or []
        self.modifications_to_apply = {} 
        self.review_choices = {}
        self.skipped_review = set()
        self.checkboxes = []
        self.issue_types_found = set()

        layout = QVBoxLayout(self)

        summary = build_report_summary(self.analysis_data, self.entries, self.analysis_failures)
        from ui_theme import button
        from ui_workspace import label
        layout.addWidget(label("태그 검수 결과", "title"))
        self.metric_label = label("", "metric")
        layout.addWidget(self.metric_label)
        self.metric_detail = label("", "muted")
        layout.addWidget(self.metric_detail)
        self.decision_notice = QWidget()
        self.decision_notice.setObjectName("decisionNotice")
        self.decision_notice.setStyleSheet("QWidget#decisionNotice { background: #302A23; border-radius: 6px; }")
        notice_row = QHBoxLayout(self.decision_notice)
        notice_row.setContentsMargins(8, 4, 8, 4)
        self.notice_text = label("", "warning")
        notice_row.addWidget(self.notice_text, 1)
        self.first_decision = button("첫 미확인 항목", self.open_first_decision, icon="circle-question-mark")
        notice_row.addWidget(self.first_decision)
        layout.addWidget(self.decision_notice)
        self.detail_toggle = button("세부 통계", self.toggle_statistics, icon="chevron-right")
        layout.addWidget(self.detail_toggle)
        self.summary_label = QLabel(format_report_summary_text(summary))
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet("font-weight: 600; padding: 6px;")
        layout.addWidget(self.summary_label)
        self.summary_label.hide()
        self.update_summary()
        
        filter_group = QGroupBox("이슈별 일괄 선택 / 해제")
        self.filter_layout = QGridLayout()
        filter_group.setLayout(self.filter_layout)
        layout.addWidget(filter_group)
        
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["적용", "파일", "기존 태그", "변경 태그", "이슈", "검수 상태"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.open_tag_menu)
        self.copy_shortcut = QShortcut(QKeySequence.StandardKey.Copy, self.table)
        self.copy_shortcut.activated.connect(self.copy_selection)
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(1, 138)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(4, 166)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(5, 174)
        
        # 행 높이를 넉넉하게 설정하여 텍스트가 잘리지 않게 함
        self.table.verticalHeader().setDefaultSectionSize(35)
        
        layout.addWidget(self.table)

        self.populate_table()
        self.table.resizeRowsToContents() # 내용에 맞춰 다시 한번 행 높이 조절
        self.create_filter_checkboxes()
        self.table.itemDoubleClicked.connect(lambda item: self.open_decision(item.row()))
        layout.addWidget(label("판단을 확정해도 파일은 저장되지 않습니다. 적용 체크와 저장 확인은 별도입니다.", "muted"))


        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("선택 항목 저장")
        self.btn_cancel = QPushButton("취소")
        self.btn_apply.setProperty("role", "primary")
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)

        self.btn_cancel.clicked.connect(self.reject)
        self.btn_apply.clicked.connect(self.confirm_and_accept)
        self.selection_label = QLabel()
        self.selection_label.setWordWrap(True)
        layout.insertWidget(layout.count() - 1, self.selection_label)
        for item in self.checkboxes:
            item['checkbox'].toggled.connect(self.sync_selection)
        self.sync_selection()

    def populate_table(self):
        from ui_theme import button, line_icon
        self.decision_buttons = {}
        row_idx = 0
        for entry in self.entries:
            self.table.insertRow(row_idx)

            chk_widget = QWidget()
            chk_layout = QHBoxLayout(chk_widget)
            chk_box = QCheckBox()
            chk_box.setAccessibleName(f"{os.path.basename(entry['file_path'])}: {entry['old_name']} → {entry['new_name']} 적용")
            applicable = can_apply_entry(entry)
            chk_box.setChecked(entry['checked'] and applicable)
            is_collision = COLLISION_ISSUE in entry['issues']
            chk_box.setEnabled(applicable)
            if is_collision:
                chk_box.setEnabled(False)
                chk_box.setToolTip("이름 충돌 위험 항목은 안전을 위해 적용할 수 없습니다.")
            elif entry.get('pending'):
                chk_box.setToolTip("표기 확인을 마치면 적용 여부를 선택할 수 있습니다.")
            chk_layout.addWidget(chk_box)
            chk_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chk_layout.setContentsMargins(0,0,0,0)
            self.table.setCellWidget(row_idx, 0, chk_widget)

            issue_text = ", ".join(entry['issues'])
            visible_issues = [i for i in entry['issues'] if i not in
                              {AMBIGUOUS_ISSUE, FUZZY_SUGGESTION_ISSUE, COLLISION_ISSUE}]
            for issue in entry['issues']:
                self.issue_types_found.add(issue)

            self.checkboxes.append({
                'checkbox': chk_box,
                'file_path': entry['file_path'],
                'old_name': entry['old_name'],
                'new_name': entry['new_name'],
                'set_repeat': entry['set_repeat'],
                'issues': issue_text,
                'is_collision': is_collision,
                'applicable': applicable,
            })

            self.table.setItem(row_idx, 1, QTableWidgetItem(os.path.basename(entry['file_path'])))
            self.table.item(row_idx, 1).setToolTip(entry['file_path'])
            self.table.setItem(row_idx, 2, QTableWidgetItem(entry['old_name']))

            repeat_text = ""
            if entry['set_repeat']:
                before = entry.get('repeat_before')
                repeat_text = f"\nRepeat: {before if before is not None else '미확인'} → 1"
            new_item = QTableWidgetItem(entry['new_name'] + repeat_text)
            new_item.setForeground(QColor("#C5B6FF"))
            self.table.setItem(row_idx, 3, new_item)

            if is_collision:
                visible_issues.append("결과 태그명 중복")
            issue_item = QTableWidgetItem(", ".join(visible_issues))
            issue_item.setForeground(QColor("#F29A9A" if is_collision else "#B7B9CB"))
            self.table.setItem(row_idx, 4, issue_item)
            caption, state, icon = self.decision_state(entry)
            if caption and entry.get('decision_terms'):
                action = button(caption, lambda checked=False, row=row_idx: self.open_decision(row), icon=icon)
                action.setProperty("decisionState", state)
                action.setToolTip("판단을 열거나 변경합니다. 아직 원본에 저장하지 않았습니다.")
                self.table.setCellWidget(row_idx, 5, action)
                self.decision_buttons[row_idx] = action
            elif caption:
                status_item = QTableWidgetItem(line_icon(icon), caption)
                status_item.setForeground(QColor("#F29A9A"))
                self.table.setItem(row_idx, 5, status_item)
            for col in (2, 3, 4):
                self.table.item(row_idx, col).setToolTip(self.table.item(row_idx, col).text())

            row_idx += 1

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'table'):
            tight = event.size().width() < 850
            self.table.setColumnWidth(1, 108 if tight else 138)
            self.table.setColumnWidth(4, 124 if tight else 166)

    def create_filter_checkboxes(self):
        self.chk_all = QCheckBox("전체")
        enabled_items = [item for item in self.checkboxes if item['applicable']]
        self.chk_all.setChecked(bool(enabled_items) and all(item['checkbox'].isChecked() for item in enabled_items))
        self.chk_all.setStyleSheet("font-weight: bold;")
        self.chk_all.stateChanged.connect(self.toggle_all)
        self.filter_layout.addWidget(self.chk_all, 0, 0)
        
        self.issue_filter_boxes = {}
        for index, issue_type in enumerate(sorted(list(self.issue_types_found)), 1):
            short_names = {NAMING_ISSUE: "이름 규칙", EXPLICIT_TYPO_ISSUE: "오타 교정",
                           LOOP_REPEAT_ISSUE: "Repeat", FUZZY_SUGGESTION_ISSUE: "스펠링 제안",
                           COLLISION_ISSUE: "충돌 · 차단", REPLACE_ISSUE: "단어 치환",
                           AMBIGUOUS_ISSUE: "표기 선택"}
            chk = QCheckBox(short_names.get(issue_type, issue_type))
            chk.setToolTip("표기 판단으로 추가된 항목" if issue_type == AMBIGUOUS_ISSUE else issue_type)
            chk.setChecked(issue_type != FUZZY_SUGGESTION_ISSUE)
            chk.stateChanged.connect(lambda state, itype=issue_type: self.toggle_by_issue(itype, state))
            self.filter_layout.addWidget(chk, index // 3, index % 3)
            self.issue_filter_boxes[issue_type] = chk

    def update_summary(self):
        summary = build_report_summary(self.analysis_data, self.entries, self.analysis_failures)
        pending = sum(bool(e.get('pending_terms')) and not e.get('skipped') for e in self.entries)
        reviewed = sum(bool(e.get('decision_terms')) and (not e.get('pending_terms') or e.get('skipped')) for e in self.entries)
        self.metric_label.setText(f"검수 항목 {summary['entry_count']} · 선택 필요 {pending} · 판단 완료 {reviewed} · 충돌 차단 {summary['collision_count']}")
        self.notice_text.setText(f"직접 확인할 태그가 {pending}개 있습니다. 행의 이름 선택하기 또는 오타인지 확인하기를 누르세요.")
        self.decision_notice.setVisible(bool(pending))
        self.metric_detail.setText(f"분석 파일 {summary['file_count']}개 · 태그 {summary['tag_count']}개 · 분석 실패 {summary['analysis_failure_count']}개")
        self.summary_label.setText(format_report_summary_text(summary))

    def toggle_statistics(self):
        from ui_theme import line_icon
        self.summary_label.setVisible(not self.summary_label.isVisible())
        self.detail_toggle.setIcon(line_icon('chevron-down' if self.summary_label.isVisible() else 'chevron-right'))

    def open_first_decision(self):
        row = next((i for i, e in enumerate(self.entries)
                    if e.get('pending_terms') and not e.get('skipped')), None)
        if row is not None:
            self.open_decision(row)

    def decision_state(self, entry):
        if COLLISION_ISSUE in entry['issues']:
            return "충돌 · 적용 불가", "blocked", "lock"
        if entry.get('skipped'):
            return "이번 작업에서 제외", "skip", "minus"
        terms = entry.get('decision_terms', {})
        pending = entry.get('pending_terms', ())
        if pending:
            if terms[pending[0]]['kind'] == 'fuzzy':
                return "오타인지 확인하기", "pending", "circle-question-mark"
            return "이름 선택하기", "pending", "circle-question-mark"
        if entry.get('review_changed'):
            return "변경 선택 · 다시 보기", "change", "check"
        if terms:
            return "기존 표기 유지", "keep", "check"
        return "", "", None

    def matching_pending(self, entry, term):
        info = entry['decision_terms'][term]
        return [candidate for candidate in self.entries
                if candidate['key'] != entry['key'] and not candidate.get('skipped')
                and COLLISION_ISSUE not in candidate['issues']
                and term in candidate.get('pending_terms', ())
                and candidate['decision_terms'][term]['alternatives'] == info['alternatives']
                and candidate['decision_terms'][term]['kind'] == info['kind']]

    def open_decision(self, row):
        if not 0 <= row < len(self.entries):
            return
        entry = self.entries[row]
        if not entry.get('decision_terms'):
            return
        self.table.setCurrentCell(row, 5)
        self.table.scrollToItem(self.table.item(row, 2))
        from ui_review_decision import DecisionDialog
        popup = DecisionDialog(self, entry)
        if popup.exec() != QDialog.DialogCode.Accepted:
            return
        term, choice, bulk, lexicon_action = popup.selection
        if lexicon_action:
            if self.apply_lexicon_decision(entry['decision_terms'][term]['word'], lexicon_action):
                self.refresh_entries()
            return
        self.commit_decision(entry, term, choice, bulk)

    def preview_decision(self, entry, term, choice):
        if choice == 'skip':
            return entry['old_name']
        decisions = {**self.review_choices.get(entry['key'], {}), term: choice}
        return format_tag_name_details(entry['intermediate_name'], self.custom_dict,
                                       decisions, fuzzy_choices=decisions)['name']

    def commit_decision(self, entry, term, choice, bulk=False):
        info = entry['decision_terms'].get(term)
        if not info or choice not in ('', 'skip', *info['alternatives']):
            return
        key = entry['key']
        targets = {key}
        if choice == 'skip':
            self.skipped_review.add(key)
        else:
            self.skipped_review.discard(key)
            if bulk:
                targets.update(candidate['key'] for candidate in self.matching_pending(entry, term))
            for target in targets:
                self.review_choices.setdefault(target, {})[term] = choice
        self.refresh_entries(edited_review=key, reset_keys=targets)

    def apply_lexicon_decision(self, word, action):
        ignored = getattr(self.custom_dict, 'ignored_words', set())
        if action == 'register':
            reply = QMessageBox.question(self, "정상 단어 등록",
                f"'{word}'를 사전에 저장하고 다시 검수할까요?\\n적용 체크는 기본값으로 다시 계산됩니다.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return False
            try:
                save_lexicon(list(self.custom_dict) + [word], getattr(self.custom_dict, 'typo_rules', {}))
            except (ValueError, OSError) as exc:
                QMessageBox.critical(self, "사전 저장 실패", str(exc))
                return False
            words = load_dictionary()
            owner = self.parent()
            if owner is not None and hasattr(owner, 'custom_dict'):
                owner.custom_dict = words
            self.custom_dict = WordDictionary(words, words.typo_rules, ignored)
        else:
            self.custom_dict = WordDictionary(self.custom_dict, getattr(self.custom_dict, 'typo_rules', {}),
                                              ignored | {word.casefold()})
        return True



    def sync_selection(self, *args):
        enabled = [item for item in self.checkboxes if item['applicable']]
        selected = [item for item in enabled if item['checkbox'].isChecked()]
        self.selection_label.setText(f"적용 예정: {len({item['file_path'] for item in selected})}개 파일 · {len(selected)}개 태그\n"
                                     "검증된 백업 후 원본 저장 · 저장 확인에서 실제 위치 확인/변경")
        self.btn_apply.setEnabled(bool(selected))
        for box, items in [(self.chk_all, enabled)] + [
                (box, [item for item in enabled if issue in item['issues']])
                for issue, box in self.issue_filter_boxes.items()]:
            count = sum(item['checkbox'].isChecked() for item in items)
            box.blockSignals(True)
            box.setTristate(True)
            box.setCheckState(Qt.CheckState.Checked if items and count == len(items) else
                              Qt.CheckState.PartiallyChecked if count else Qt.CheckState.Unchecked)
            box.setEnabled(bool(items))
            box.blockSignals(False)

    def open_tag_menu(self, position):
        row = self.table.rowAt(position.y())
        if row < 0:
            return
        menu = QMenu(self)
        menu.addAction("선택 텍스트 복사", self.copy_selection)
        menu.addAction("기존 태그 이름 복사", lambda: QApplication.clipboard().setText(self.entries[row]['old_name']))
        menu.addAction("변경 태그 이름 복사", lambda: QApplication.clipboard().setText(self.entries[row]['new_name']))
        menu.addAction("원본 폴더 열기", lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(os.path.dirname(self.entries[row]['file_path']))))
        if self.entries[row].get('decision_terms'):
            menu.addAction("판단 열기…", lambda: self.open_decision(row))
        menu.exec(self.table.viewport().mapToGlobal(position))

    def copy_selection(self):
        cells = sorted(self.table.selectedIndexes(), key=lambda i: (i.row(), i.column()))
        rows = {}
        for index in cells:
            rows.setdefault(index.row(), []).append(index.data() or "")
        QApplication.clipboard().setText("\n".join("\t".join(row) for row in rows.values()))



    def refresh_entries(self, edited_review=None, reset_keys=()):
        prior = {e.get('key'): (e['new_name'], item['checkbox'].isChecked())
                 for e, item in zip(self.entries, self.checkboxes)}
        self.entries = build_report_entries(self.analysis_data, self.custom_dict, self.replace_pairs,
                                            self.review_choices, self.skipped_review, decide_fuzzy=True)
        selected_row = None
        if edited_review is not None:
            for row, entry in enumerate(self.entries):
                if entry['key'] == edited_review:
                    selected_row = row
                elif entry['key'] not in reset_keys and entry['key'] in prior and prior[entry['key']][0] == entry['new_name']:
                    entry['checked'] = prior[entry['key']][1]
        self.table.setRowCount(0)
        self.checkboxes = []
        self.issue_types_found = set()
        while self.filter_layout.count():
            item = self.filter_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.populate_table()
        self.create_filter_checkboxes()
        for item in self.checkboxes:
            item['checkbox'].toggled.connect(self.sync_selection)
        self.update_summary()
        self.table.resizeRowsToContents()
        if selected_row is not None:
            self.table.setCurrentCell(selected_row, 2)
        self.sync_selection()

    def toggle_all(self, state):
        is_checked = state != Qt.CheckState.Unchecked.value
        for chk in self.issue_filter_boxes.values():
            chk.blockSignals(True)
            chk.setChecked(is_checked)
            chk.blockSignals(False)
            
        for item in self.checkboxes:
            if not item['applicable']:
                item['checkbox'].setChecked(False)
            else:
                item['checkbox'].setChecked(is_checked)
        self.sync_selection()

    def toggle_by_issue(self, issue_type, state):
        is_checked = state != Qt.CheckState.Unchecked.value
        for item in self.checkboxes:
            if not item['applicable']:
                item['checkbox'].setChecked(False)
            elif issue_type in item['issues']:
                item['checkbox'].setChecked(is_checked)
        self.sync_selection()

    def confirm_and_accept(self):
        self.modifications_to_apply = {}
        for item in self.checkboxes:
            if item['applicable'] and item['checkbox'].isChecked():
                path = item['file_path']
                if path not in self.modifications_to_apply:
                    self.modifications_to_apply[path] = []
                self.modifications_to_apply[path].append((item['old_name'], item['new_name'], item['set_repeat']))

        if not self.modifications_to_apply:
            QMessageBox.information(self, "알림", "선택된 항목이 없습니다.")
            self.reject()
            return

        collisions = detect_modification_collisions(self.analysis_data, self.modifications_to_apply)
        if collisions:
            QMessageBox.critical(self, "이름 충돌 위험", format_collision_message(collisions))
            self.modifications_to_apply = {}
            return

        from ui_feedback import SaveConfirmationDialog
        confirmation = SaveConfirmationDialog(self, self.modifications_to_apply)
        if confirmation.exec() == QDialog.DialogCode.Accepted:
            self.backup_settings = confirmation.selected_settings
            self.accept()

class DropListWidget(QListWidget):
    files_dropped = pyqtSignal(list)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.drag_active = False
        self.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)

    def set_drag_active(self, active):
        self.drag_active = active
        if hasattr(self, 'empty_hint'):
            self.empty_hint.setStyleSheet('background: #302743; border: 1px dashed #C5B6FF;' if active else '')
        self.viewport().update()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            self.set_drag_active(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.set_drag_active(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self.set_drag_active(False)
        files = collect_input_files(url.toLocalFile() for url in event.mimeData().urls())
        if files:
            self.files_dropped.emit(files)
            event.acceptProposedAction()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'empty_hint'):
            self.empty_hint.setGeometry(self.viewport().rect())

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        from ui_theme import apply_theme, fit_window
        from ui_workspace import build_workspace
        apply_theme()
        self.setWindowTitle(APP_RELEASE_NAME)
        fit_window(self, 440, 760)
        self.settings = load_settings()
        self.aseprite_path = self.settings.get("aseprite_path", DEFAULT_ASEPRITE_PATH)
        self.loaded_files = set()
        self.custom_dict = load_dictionary()
        self.analysis_failures = []
        build_workspace(self)

    def update_host_status(self):
        from host_status import status_for_path
        self._host_state = status_for_path(self.aseprite_path, getattr(self, '_host_state', None))
        self.host_status.setText(self._host_state.text)
        self.host_status.setProperty('role', self._host_state.role)
        self.host_status.style().unpolish(self.host_status)
        self.host_status.style().polish(self.host_status)
        self.host_status.setToolTip(self.aseprite_path)

    def open_settings(self):
        from ui_workspace import SettingsDialog
        SettingsDialog(self).exec()

    def show_introduction(self):
        from ui_workspace import IntroductionDialog
        if IntroductionDialog(self).exec() == QDialog.DialogCode.Accepted:
            try:
                settings = load_settings()
                settings['introduction_seen'] = True
                save_settings(settings)
                self.settings = settings
            except OSError as exc:
                self.log_box.append(f"소개 확인 상태를 저장하지 못했습니다: {exc}")

    def show_help(self):
        from ui_feedback import RulesDialog
        RulesDialog(self).exec()

    def choose_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "작업 파일 추가", "", "Aseprite (*.ase *.aseprite)")
        self.add_files(collect_input_files(files))

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "작업 폴더 추가")
        if folder:
            self.add_files(collect_input_files([folder]))

    def update_counts(self):
        total, selected = self.file_list.count(), len(self.file_list.selectedItems())
        self.file_counts.setText(f"전체 {total}개 · 선택 {selected}개")
        self.btn_analyze.setText(f"태그 검수 시작 · 전체 {total}개")
        self.btn_analyze.setEnabled(total > 0)
        self.btn_split.setEnabled(selected > 0)
        self.btn_split.setText(f"애니메이션 파일 분할 · 선택 {selected}개")
        self.empty_hint.setVisible(total == 0)
        self.remove_files_button.setEnabled(selected > 0)

    def toggle_replace(self):
        from ui_theme import line_icon
        expanded = self.replace_panel.isHidden()
        self.replace_panel.setVisible(expanded)
        self.replace_toggle.setIcon(line_icon("chevron-down" if expanded else "chevron-right"))
        if expanded:
            QTimer.singleShot(0, lambda: self.workspace_scroll.ensureWidgetVisible(self.replace_panel, 0, 8)
                              if not self.replace_panel.isHidden() else None)

    def toggle_log(self):
        from ui_theme import line_icon
        self.log_box.setVisible(not self.log_box.isVisible())
        self.log_toggle.setIcon(line_icon("chevron-down" if self.log_box.isVisible() else "chevron-right"))

    def update_recent_status(self):
        lines = self.log_box.toPlainText().strip().splitlines()
        if lines:
            current = getattr(self, '_operation_status', None)
            self.recent_status.setText(current[0] if current else lines[-1])
            self.recent_status.setToolTip(lines[-1])
            role = current[1] if current else "warning" if any(w in lines[-1] for w in ("실패", "중단", "오류")) else "success" if "완료" in lines[-1] else "muted"
            self.recent_status.setProperty("role", role)
            self.recent_status.style().unpolish(self.recent_status)
            self.recent_status.style().polish(self.recent_status)

    def set_work_status(self, text, role="muted"):
        self._operation_status = (text, role)
        self.recent_status.setText(text)
        self.recent_status.setProperty("role", role)
        self.recent_status.style().unpolish(self.recent_status)
        self.recent_status.style().polish(self.recent_status)

    def update_replace_preview(self, *args):
        if not hasattr(self, "replace_preview"):
            return
        pairs = self.get_replace_pairs()
        self.replace_toggle.setText(f"태그 단어 바꾸기 · {len(pairs)}개")
        seen = set()
        notices = []
        for row in range(self.replace_table.rowCount()):
            item = self.replace_table.item(row, 0)
            source = item.text().strip() if item else ""
            if not source:
                target = self.replace_table.item(row, 1)
                if target and target.text().strip():
                    notices.append("찾을 단어가 빈 행은 사용하지 않음")
                continue
            if source in seen:
                notices.append("중복 찾기 규칙은 첫 행만 사용")
            seen.add(source)
        if any(target and any(target == other for other, _ in pairs) for _, target in pairs):
            notices.append("연쇄 치환: 위에서 아래 순서로 적용")
        self.replace_preview.setText(" · ".join(dict.fromkeys(notices)))
        self.replace_preview.setVisible(bool(notices))

    def change_aseprite_path(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select aseprite.exe", "", "Executable (*.exe)")
        if path:
            self.aseprite_path = path
            self.path_label.setText(f"Aseprite Path: {self.aseprite_path}")
            self.settings["aseprite_path"] = self.aseprite_path
            save_settings(self.settings)
            self.log_box.append("Aseprite 경로가 저장되었습니다.")

    def open_dict_editor(self, parent=None):
        from ui_workspace import DictionaryDialog
        dialog = DictionaryDialog(parent or self, self.custom_dict)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.custom_dict = load_dictionary()
            self.settings = load_settings()
            self.update_replace_preview()
            self.log_box.append("정상 단어 및 오타 규칙 저장 완료 · 다음 검수부터 반영")

    def add_files(self, files):
        self._operation_status = None
        added = 0
        for f in files:
            f = os.path.abspath(f)
            if f not in self.loaded_files:
                self.loaded_files.add(f)
                self.file_list.addItem(f)
                item = self.file_list.item(self.file_list.count() - 1)
                item.setToolTip(f)
                added += 1
        self.update_counts()
        self.log_box.append(f"{added}개 파일이 목록에 추가되었습니다.")

    def remove_selected_files(self):
        for item in self.file_list.selectedItems():
            self.loaded_files.remove(item.text())
            self.file_list.takeItem(self.file_list.row(item))
        self.update_counts()

    def add_replace_row(self):
        row = self.replace_table.rowCount()
        self.replace_table.insertRow(row)
        self.replace_table.setItem(row, 0, QTableWidgetItem(""))
        self.replace_table.setItem(row, 1, QTableWidgetItem(""))
        self.update_replace_preview()

    def del_replace_row(self):
        current_row = self.replace_table.currentRow()
        if current_row >= 0:
            self.replace_table.removeRow(current_row)
        self.update_replace_preview()

    def get_replace_pairs(self):
        pairs = []
        seen_find = set()
        for i in range(self.replace_table.rowCount()):
            find_item = self.replace_table.item(i, 0)
            rep_item = self.replace_table.item(i, 1)
            f_str = find_item.text().strip() if find_item else ""
            r_str = rep_item.text().strip() if rep_item else ""
            if f_str and f_str not in seen_find:
                seen_find.add(f_str)
                pairs.append((f_str, r_str))
        return pairs

    def show_about(self):
        QMessageBox.information(self, "버전 정보", format_about_message())

    def open_split_dialog(self):
        files = [item.text() for item in self.file_list.selectedItems()]
        if not files:
            QMessageBox.information(self, "파일 선택", "파일 목록에서 분할 검사할 파일을 선택해 주세요.")
            return
        if not os.path.isfile(self.aseprite_path):
            QMessageBox.critical(self, "Aseprite 경로", "Aseprite 실행 파일을 찾을 수 없습니다.")
            return
        self.split_dialog = SplitDialog(self, files, self.aseprite_path)
        self.split_dialog.log_signal.connect(self.log_box.append)
        self.split_dialog.exec()

    def closeEvent(self, event):
        dialog = getattr(self, "split_dialog", None)
        if dialog is not None and dialog.busy:
            dialog.notify_busy_close()
            event.ignore()
            return
        for name in ("analysis_thread", "apply_thread"):
            worker = getattr(self, name, None)
            if worker is not None and worker.isRunning():
                self.log_box.append("검수/저장 중에는 종료할 수 없습니다. 작업 완료 후 닫아 주세요.")
                event.ignore()
                return
        super().closeEvent(event)

    def start_analysis(self):
        if not self.loaded_files:
            QMessageBox.warning(self, "경고", "먼저 파일을 드래그 앤 드롭으로 추가해주세요.")
            return
        if not os.path.exists(self.aseprite_path):
            QMessageBox.critical(self, "에러", "Aseprite 실행 파일을 찾을 수 없습니다.")
            return

        self.set_work_status(f"검수 진행 중 · 전체 {len(self.loaded_files)}개 파일")
        self.log_box.append("파일 분석 중... (Aseprite 백그라운드 실행)")
        self.setEnabled(False)

        self.analysis_thread = AnalysisThread(list(self.loaded_files), self.aseprite_path)
        self.analysis_thread.result_signal.connect(self.show_report)
        self.analysis_failures = []
        self.analysis_thread.error_signal.connect(self.record_analysis_failure)
        self.analysis_thread.start()

    def record_analysis_failure(self, error_message):
        self.analysis_failures.append(error_message)
        self.set_work_status(f"검수 진행 중 · 분석 실패 {len(self.analysis_failures)}개 · 상세 기록 확인", "warning")
        self.log_box.append(f"<font color='red'>{error_message}</font>")

    def show_report(self, analysis_data):
        self.setEnabled(True)
        self.set_work_status(f"검수 완료 · 성공 {len(analysis_data)}개 / 실패 {len(self.analysis_failures)}개",
                             "warning" if self.analysis_failures else "success")
        pairs = self.get_replace_pairs()
        entries = build_report_entries(analysis_data, self.custom_dict, pairs, decide_fuzzy=True)
        if not entries:
            if self.analysis_failures:
                message = format_analysis_incomplete_message(analysis_data, self.analysis_failures)
                self.log_box.append("검수 완료: 수정 후보 없음, 분석 실패 파일 있음")
                QMessageBox.warning(self, "검수 완료 - 분석 실패 있음", message)
                return
            message = format_no_issues_message(analysis_data)
            self.log_box.append("검수 완료: 문제 없음")
            QMessageBox.information(self, "검수 완료", message)
            return
        if self.analysis_failures:
            self.log_box.append(f"<font color='orange'>분석 실패 파일 수: {len(self.analysis_failures)}</font>")

        dialog = ReportDialog(self, analysis_data, self.custom_dict, pairs, entries, self.analysis_failures)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.apply_modifications(dialog.modifications_to_apply, dialog.backup_settings)
        else:
            self.log_box.append("작업이 취소되었습니다.")

    def apply_modifications(self, mods, backup_settings=None):
        self.set_work_status(f"백업 및 저장 검증 중 · {len(mods)}개 파일")
        self.log_box.append("파일 수정 및 저장 중...")
        self.setEnabled(False)
        self.apply_thread = ApplyThread(mods, self.aseprite_path, backup_settings)
        self.apply_thread.log_signal.connect(self.log_box.append)
        self.apply_thread.error_signal.connect(lambda e: self.log_box.append(f"<font color='red'>{e}</font>"))
        self.apply_thread.finished_signal.connect(self.on_apply_finished)
        self.apply_thread.start()

    def on_apply_finished(self, summary):
        self.setEnabled(True)
        failed = len(summary.get('failed_files', []))
        success = len(summary.get('success_files', []))
        self.set_work_status(f"{'일부 저장 실패' if failed and success else '저장 실패' if failed else '저장 완료'} · 성공 {success}개 / 실패 {failed}개",
                             "warning" if failed else "success")
        message = format_apply_summary_message(summary)
        self.log_box.append(message.replace("\n", "<br>"))
        if summary.get('failed_files'):
            QMessageBox.warning(self, "저장 완료 - 실패 있음", message)
        else:
            QMessageBox.information(self, "완료", message)

if __name__ == '__main__':
    from native_caption import set_source_taskbar_identity
    set_source_taskbar_identity()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    if not os.path.exists(SETTINGS_FILE_PATH):
        QTimer.singleShot(0, window.show_introduction)
    sys.exit(app.exec())
