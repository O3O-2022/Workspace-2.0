<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.png">
  <img src="docs/hero-light.png" alt="Workspace 2.0: 계획과 판정은 Opus, 코딩과 시험은 Sonnet, 단순 반복은 Haiku" width="100%">
</picture>

# Workspace 2.0

[![Discord](https://img.shields.io/badge/Discord-%EC%B0%B8%EC%97%AC%ED%95%98%EA%B8%B0-5865F2?style=flat-square&logo=discord&logoColor=white)](https://discord.gg/fQasmAYw9D) [![Ko-fi](https://img.shields.io/badge/Ko--fi-%ED%9B%84%EC%9B%90%ED%95%98%EA%B8%B0-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/zip_yogurt)

**Claude Code에서 서브 세션과 서브 에이전트를 알뜰하게 쓰는 스킬이다.**
일의 종류를 보고 모델을 고르고, 세션 이름을 알아보기 쉽게 짓고, 짧은 브리프를 써 준다. 슬래시 명령 한 줄이면 된다.

[English](#english)

## 왜 필요한가

새 세션은 **부모와 같은 모델로 시작한다.** 총괄 세션이 가장 비싼 모델이면 파일을 올리거나 로그만 모으는 세션도 그 모델로 돈다. 이름은 `session-15`, `fork-2`로 남아서 나중에 보면 무슨 일을 하던 세션인지 알 수 없다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/sidebar-dark.png">
  <img src="docs/sidebar-light.png" alt="전: 이름이 흐리고 모두 같은 모델. 후: 일에 맞는 이름과 모델" width="100%">
</picture>

<sub>세션 이름은 이해를 돕는 예시다.</sub>

## 모델 나누기

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/models-dark.svg">
  <img src="docs/models-light.svg" alt="계획과 판정은 Opus, 코딩과 시험은 Sonnet, 단순 반복은 Haiku" width="100%">
</picture>

| 하는 일 | 모델 | `job` |
| --- | --- | --- |
| 계획, 원인 찾기, 브리프 쓰기 | Opus 5.5 | `plan` |
| 그림·영상·결과 최종 판정, 커밋 전 코드 리뷰 | Opus 5.5 | `judge` |
| 코딩 | Sonnet 5.5 | `code` |
| 멀티플레이 복제·물리·AI 판단 중 둘 이상이 섞인 버그 | Opus 5.5 | `hard-code` |
| 시험을 쓰고 돌리기, 수치 확인 | Sonnet 5.5 | `test` |
| 번역, 업로드, 내보내기 | Sonnet 5.5 | `routine` |
| 로그 모으기, 파일 정리, 상태 묻기 | Haiku 5.5 | `repeat` |

- **두 번 실패하면 올린다.** Sonnet이 같은 문제로 두 번 실패하면 Opus가 맡는다. 어려워 보인다고 미리 올리지는 않는다.
- **원인을 모르면 계획부터.** Opus가 원인을 찾고, 고치는 일은 Sonnet에 넘긴다.
- **모델은 시작할 때 바꾼다.** 프롬프트 캐시는 모델마다 따로라서, 일하는 중에 바꾸면 대화 전체를 제값에 다시 읽는다.

### 더 싼 모델, 노력 수준 정하기

[`models.json`](skill/workspace-2/scripts/models.json) 하나에 다 들어 있고, `/ws-model`로 바꾸면 된다.

| 바꾸는 것 | 예 | 뜻 |
| --- | --- | --- |
| 일마다 모델 단계 | `/ws-model code=light` | 코딩을 Haiku에 맡긴다 |
| 일마다 노력 수준 | `/ws-model effort.test=low` | 시험은 `low`로 생각한다 (`low` `medium` `high` `xhigh` `max`, 빼려면 `none`) |
| 한꺼번에 내리기 | `/ws-model shift=-1` | Opus 일은 Sonnet, Sonnet 일은 Haiku로. Haiku 밑으로는 안 내려간다. `+1`로 올려도 Fable까지는 안 간다 |
| 단계에 쓸 모델 | `/ws-model light=claude-haiku-4-5` | 모델 선택 창에 있는 다른 모델(옛 모델 포함) |

노력은 평소 `medium`(계획·판정·코딩)이나 `low`(시험·번역·단순 일)로 둔다. 노력을 올려도 코딩 결과는 별로 달라지지 않아서다. 한 번 실패하면 모델은 그대로 두고 노력만 한 단계 올리고, 두 번 실패하면 모델을 한 단계 올리고 노력은 `high`로 한다. 저절로는 `high`까지만 오르고, `xhigh`·`max`는 직접 시킬 때만 쓴다. 인자 없이 `/ws-model`을 치면 지금 설정이 표로 나온다. 틀린 값은 아무것도 바꾸지 않고 거절한다. 모델과 노력을 낮추면 싸지지만 놓치는 것도 늘어난다. 계획·판정은 낮추지 않는 편이 좋다.

## 맡기고, 재고, 판정하기

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/flow-dark.svg">
  <img src="docs/flow-light.svg" alt="계획, 코딩, 시험, 판정 순서로 가고 기준에 못 미치면 코딩으로 되돌아간다" width="100%">
</picture>

- **통과 기준을 먼저 쓴다.** 계획한 쪽이 코딩 전에 숫자나 시험으로 브리프에 적는다. "더 좋아 보이게"는 기준이 아니다.
- **만든 쪽은 판정하지 않는다.** 코드를 쓴 세션은 잰 값만 보고하고, 최종 판정은 다른 쪽이 기준과 견줘서 내린다. `/ws-judge`가 이 일을 한다.
- **작은 수정은 가볍게 판정한다.** 50줄 안팎이고 시험을 통과했으면 총괄이 바뀐 부분만 읽고 끝낸다. 큰 수정, 그림·영상·소리, 로그인·결제·삭제·공개처럼 위험한 일만 판정 에이전트를 따로 띄운다.

## 긴 파일 나누기

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/split-dark.svg">
  <img src="docs/split-light.svg" alt="4,400줄짜리 예시 파일을 역할별 파일 네 개로 나누고 헤더로만 잇는다" width="100%">
</picture>

코드 파일이 **3,000줄**을 넘으면 역할별로 나눈다. Claude가 한 번에 읽는 양이 줄고, 고칠 곳도 찾기 쉬워진다.

1. 무엇을 어느 파일로 옮길지 계획부터 세운다.
2. 동작은 그대로 두고 코드만 옮긴다. 이 단계에서는 버그도 고치지 않는다.
3. 옮긴 뒤 바로 빌드하고, 나누기 전과 같은 시험을 돌려 결과를 견준다.
4. 파일끼리는 선언과 함수 호출로만 잇는다. 파일 전역 변수를 나눠 쓰지 않는다.

```bash
python skill/workspace-2/scripts/longfiles.py <프로젝트 폴더>   # 기준을 넘는 파일 찾기
```

기준은 `models.json`의 `split_lines`에서 바꾼다.

## 설치

```bash
git clone https://github.com/O3O-2022/Workspace-2.0.git
sh Workspace-2.0/install.sh
```

윈도 PowerShell:

```powershell
git clone https://github.com/O3O-2022/Workspace-2.0.git
powershell -ExecutionPolicy Bypass -File Workspace-2.0\install.ps1
```

스킬, 슬래시 명령, 출력 스타일을 `~/.claude`에 복사한다. 업데이트할 때는 `git pull` 하고 다시 설치하면 된다. 고쳐 둔 `models.json`은 그대로 남는다.

## 쓰는 법

서브 세션을 만들거나 토큰·한도 이야기가 나오면 스킬이 저절로 켜진다. 직접 말해도 된다.

```text
세션마다 맞는 모델로 바꿔 줘
이 일을 서브 세션으로 넘겨 줘: 메뉴 문구를 다섯 언어로 번역
```

| 명령 | 하는 일 |
| --- | --- |
| `/ws` | 명령 목록 |
| `/ws-spawn <일>` | 서브 세션 시작: 모델, 이름, 브리프를 한 번에 |
| `/ws-route <일; 일>` | 일의 종류, 모델, 이름만 표로 보기 |
| `/ws-plan <일>` | 기획 먼저: 만들 것 · 순서 · 통과 기준을 10줄 안으로 보여 주고 허락을 기다림 |
| `/ws-brief <일>` | 통과 기준이 든 브리프만 쓰기 |
| `/ws-judge <결과물>` | 만든 쪽이 아닌 세션이 기준대로 판정 |
| `/ws-audit` | 연결된 세션의 모델·노력과 흐린 이름을 한 번에 정리 |
| `/ws-model [키=값…]` | 일마다 모델·노력 보기와 바꾸기 (`code=light`, `effort.test=low`, `shift=-1`) |
| `/ws-lighten` | 총괄 점검: 컨텍스트 크기, 5시간 한도, 모델별 사용량, 보관할 세션 |
| `/ws-handoff` | 새 세션에 넘길 인계 메모 |
| `/ws-split [파일]` | 긴 파일 찾기, 역할별로 나누기 |
| `/ws-terse [on\|off]` | 이 세션만 짧고 정확하게 말하기 |

모델 고르는 도구만 따로 써도 된다. 설치할 것은 없고 한국어와 영어를 알아듣는다.

```bash
python skill/workspace-2/scripts/route.py --table "로그인 튕김 원인 찾기" "설정 화면 구현" "빌드 로그 모으기"
```

| Session name | Job | Tier | Model | Why |
| --- | --- | --- | --- | --- |
| [Bug] 로그인 튕김 원인 찾기 | plan | deep | `claude-opus-5-5` | cause unknown: 원인 |
| [Feature] 설정 화면 구현 | code | standard | `claude-sonnet-5-5` | 구현 |
| [Ops] 빌드 로그 모으기 | repeat | light | `claude-haiku-5-5` | 모으 |

키워드로 고르는 도구라 틀릴 수 있다. 말이 애매하면 `unsure`라고 알려 주고, 그때는 Claude가 위의 표를 보고 정한다.

## 잊지 않게 막아 두기

규칙은 잊을 수 있다. 훅을 켜 두면 모델을 정하지 않고 시작한 서브 에이전트와 서브 세션을 막고, 어울리는 모델을 알려 준다. Claude가 모델을 넣어 다시 보내면 통과한다.

```bash
python ~/.claude/skills/workspace-2/scripts/guard.py --on    # 켜기
python ~/.claude/skills/workspace-2/scripts/guard.py --off   # 끄기
```

윈도 PowerShell에서는 `~` 대신 `$HOME`을 쓴다: `python $HOME\.claude\skills\workspace-2\scripts\guard.py --on`

처음에는 꺼져 있다. 직접 만든 에이전트는 자기 파일에 모델을 적으므로 막지 않는다. 켜면 `~/.claude/settings.json`에 훅 하나가 들어가고, 고치기 전 파일은 `settings.json.before-guard`로 남는다.

## 얼마나 쓰는지 재기

```bash
python ~/.claude/skills/workspace-2/scripts/usage.py --days 7
```

이 컴퓨터에 남은 Claude Code 기록을 읽어 모델마다 쓴 토큰과 정가 기준 비용을 보여 준다. 같은 토큰을 전부 Opus로 썼을 때와도 견줘 준다. 기록은 밖으로 나가지 않는다. 정가로 셈한 값이라 구독 요금과는 다르다.

## 짧고 정확하게 말하기

늘 켜 두려면 출력 스타일 **Workspace Terse**를 고른다(`/output-style` 또는 앱 설정). 한 세션만이면 `/ws-terse`.

| 뺀다 | 절대 안 뺀다 |
| --- | --- |
| 인사말, 요청 되풀이, "이제 ~하겠습니다" 같은 예고, 안 쓸 선택지 | 숫자, 경로, 이름, 명령, 오류 문구, 위험, 확인 안 된 것, "안 됨 / ~일 때만 / ~ 빼고" |

일이 끝나면 늘 `결과 / 바꾼 것 / 안 한 것 / 다음` 순서로 보고한다. 줄어드는 것은 **출력** 토큰이다. 비용 대부분은 매번 다시 읽는 입력이라 아끼는 폭은 크지 않다.

## 알아 둘 것

- 얼마나 아끼는지는 요금제와 일에 따라 다르다. 설치 전후에 `usage.py`로 직접 재 보는 것이 가장 정확하다.
- 세션은 자기 모델을 바꿀 수 없다. 총괄 세션의 모델은 앱 메뉴에서 직접 고른다.
- 자동 권한 모드에서 모델 바꾸기가 한 번 거절될 수 있다. 오류에 나온 입력 그대로 한 번만 다시 보내면 된다.
- 이 스킬은 권한 설정을 바꾸거나, 푸시하거나, 무언가를 공개하지 않는다. `settings.json`은 훅을 직접 켜거나 끌 때만 고친다.

<details>
<summary>그림 다시 만들기, 시험 돌리기</summary>

```bash
python tools/make_svgs.py        # 아이콘과 움직이는 SVG
python tools/make_pictures.py    # PhotoCraft로 그리는 PNG
python -m unittest discover tests
```

색, 글꼴, 아이콘 모양은 `tools/look.py` 한 곳에서 정한다. 아이콘 파일은 [`icon.png`](docs/icon.png), [`icon-light.svg`](docs/icon-light.svg), [`icon-dark.svg`](docs/icon-dark.svg).

</details>

---

## English

**Workspace 2.0** is a Claude Code skill that keeps sub-sessions and sub-agents cheap. New sessions inherit the parent's model, so a hub on the top model runs even uploads and log collecting on it. This skill picks the model by job, names the session `[Category] verb + object`, and writes a short brief.

- **Model split:** planning, root causes, briefs, final verdicts and code review on Opus 5.5; coding and testing on Sonnet 5.5; simple repetition on Haiku 5.5. Coding moves up to Opus when a bug mixes two or more of multiplayer replication, physics and AI decisions, or after two failures on the same problem.
- **Lower models and effort:** `/ws-model` shows or changes `models.json`: `code=light` puts a job on another tier, `effort.test=low` sets its effort (`low` … `max`, `none` to unset), `shift=-1` moves every job one tier down (never below Haiku; `+1` never reaches Fable), `light=claude-haiku-4-5` swaps the model a tier uses. Effort defaults to `medium` (plan, judge, hard-code, code) or `low` (test, routine, repeat). One failure raises effort a step on the same model; two failures move one tier up with effort `high`. On its own it never goes past `high`; `xhigh` and `max` only when you ask (`--effort max`). Bad values change nothing.
- **Criteria first, separate judge:** the planner writes checkable pass criteria into the brief, and whoever wrote the code does not give the final verdict (`/ws-judge`). Small tested changes are judged by the hub from the diff alone; a separate judge is kept for big, visual or risky ones.
- **Long files:** over 3,000 lines, split by role. Plan first, behaviour unchanged, build and the same test right after, files joined only by declarations and calls, no shared file-level globals. `longfiles.py` finds them.
- **Guard (off by default):** `guard.py --on` adds a hook that refuses a sub-agent or sub-session started without a model and answers with the suggested one. Agent types you wrote yourself are left alone. `--off` removes it. In Windows PowerShell write `$HOME` instead of `~`.
- **Usage:** `usage.py --days 7` reads Claude Code's local transcripts and shows tokens and list-price cost per model, next to the same tokens on Opus. Nothing leaves your computer.
- **Commands:** `/ws`, `/ws-spawn`, `/ws-route`, `/ws-brief`, `/ws-plan`, `/ws-judge`, `/ws-audit`, `/ws-model`, `/ws-lighten`, `/ws-handoff`, `/ws-split`, `/ws-terse`. `/ws-name` and `/ws-idle` are now part of `/ws-audit`.
- **Workspace Terse** output style: short, exact replies that never drop numbers, paths or negations. It saves output tokens only, so expect a small saving.

Install: `git clone https://github.com/O3O-2022/Workspace-2.0.git`, then `sh Workspace-2.0/install.sh` (or `install.ps1` on Windows). Your existing `models.json` is kept. Change model ids, the job split, effort and the line limit there. `route.py` has no dependencies, understands English and Korean, and matches keywords, so it can be wrong; ambiguous text is marked `unsure`.

Names and line counts in the pictures are examples. Savings depend on your work: measure before and after with `usage.py`.

## License

MIT
