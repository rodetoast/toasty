"""Display detected structure failures without expanding the accepted format."""


def inspection_reason(result):
    d = result.details
    msg = result.message
    if result.status == "no_tags":
        return "애니메이션 태그가 없습니다. Aseprite에서 태그 범위를 지정한 뒤 다시 검사하세요."
    if msg == "Cannot determine original tag order safely":
        return "파일의 태그 목록을 Aseprite가 읽은 목록과 안전하게 대응할 수 없어 분할하지 않습니다."
    if result.status != "unsupported_structure":
        return ""

    def span(values):
        return "~".join(map(str, values))

    if d.get("reason") in ("tag_overlap", "tag_order"):
        title = "태그 범위가 서로 겹칩니다." if d["reason"] == "tag_overlap" else "태그가 프레임 순서와 다릅니다."
        reason = (f"{title} {d['previous_tag']} ({span(d['previous_range'])}프레임) / "
                  f"{d['tag_name']} ({span(d['frame_range'])}프레임).")
        hint = "원본 태그를 지우지 마세요. 태그 구조 변경이 필요한 경우 별도 복사본에서 확인하세요."
    elif "missing_range" in d:
        reason = f"태그에 포함되지 않은 프레임이 있습니다: {span(d['missing_range'])}."
        hint = "Aseprite에서 태그가 필요한 프레임 범위를 확인하세요."
    elif msg == "Invalid tag frame range":
        reason = f"태그 범위가 파일 프레임과 맞지 않습니다: {d.get('tag_name')} ({span(d.get('frame_range', []))})."
        hint = "Aseprite에서 해당 태그의 시작과 끝을 확인하세요."
    elif "cel_type" in d:
        kind = {1:"연결 셀",3:"타일맵 셀"}.get(d["cel_type"], f"미확인 셀 형식 {d['cel_type']}")
        reason = f"{kind}이 있습니다. 프레임 {d['frame']}, 레이어 순번 {d['layer']+1}."
        hint = "현재 분할은 일반 이미지 셀만 검증합니다."
    elif "layer_type" in d:
        kind = {1:"그룹 레이어",2:"타일맵 레이어"}.get(d["layer_type"],
                "참조 레이어" if d.get("layer_flags",0) & 64 else "그룹 내부 또는 특수 레이어")
        reason = f"{kind}이 있습니다: {d.get('layer_name') or '(이름 없음)'}."
        hint = "현재 분할은 그룹 없는 일반 이미지 레이어만 검증합니다."
    elif "depth" in d:
        reason = f"색상 형식이 32비트 RGBA가 아닙니다 ({d['depth']}비트)."
        hint = "색상 변환이 필요하다면 원본 대신 별도 복사본을 검토하세요."
    elif "api" in d:
        found = []
        if d["api"] < 41:
            found.append(f"Aseprite API {d['api']} (41 이상 필요)")
        if d["slices"]:
            found.append("슬라이스")
        if d["tilesets"]:
            found.append("타일셋")
        if d["palettes"] > 1:
            found.append(f"팔레트 {d['palettes']}개")
        reason = "현재 검증 범위 밖의 요소: " + ", ".join(found) + "."
        hint = "파일의 특수 데이터를 보존하기 위해 자동 분할하지 않습니다."
    elif "chunk" in d:
        kind = {"2006":"셀 추가 정보", "2022":"슬라이스", "2023":"타일셋"}.get(d["chunk"],"미검증 데이터 블록")
        reason = f"{kind}이 있습니다 (0x{d['chunk']}, 프레임 {d.get('frame','?')})."
        hint = "지원 여부를 확인할 때 검사 상세의 블록 번호를 함께 전달하세요."
    else:
        reason = {
            "Animated palettes are unsupported":"프레임에 따라 바뀌는 팔레트가 있습니다.",
            "Multiple tag, palette or profile chunks are unsupported":"태그·팔레트·색상 프로필 블록 중 중복된 항목이 있습니다.",
            "Extended user properties are unsupported":"확장 사용자 속성이 있습니다.",
            "Unverified header flags or extensions":"현재 검증 범위 밖의 파일 헤더 설정이 있습니다.",
            "Unverified Cel extensions":"현재 검증 범위 밖의 셀 확장 정보가 있습니다.",
            "Only flat image layers are supported":"그룹 또는 타일맵 레이어가 있습니다.",
        }.get(msg, "현재 분할 도구가 파일 구조를 검증할 수 없습니다.")
        if "frame" in d:
            reason += f" 프레임 {d['frame']}."
        hint = "Aseprite에서 파일을 열어 구조를 확인하거나 검사 상세를 전달하세요."
    return f"{reason}\n{hint}" + (" 원본 변경 없음." if result.original_unchanged else "")
