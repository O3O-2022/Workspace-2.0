"""python -m unittest discover tests"""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "skill", "workspace-2", "scripts")
sys.path.insert(0, SCRIPTS)
import guard  # noqa: E402
import longfiles  # noqa: E402
import route  # noqa: E402
import usage  # noqa: E402

# task -> (job, tier)
CASES = {
    "Plan the save system and write the brief": ("plan", "deep"),
    "Find the root cause of the login crash": ("plan", "deep"),
    "Fix the crash, root cause unknown": ("plan", "deep"),
    "Investigate slow page loads": ("plan", "deep"),
    "Pick the best take from the video": ("judge", "deep"),
    "Review the diff before commit": ("judge", "deep"),
    "Implement the settings page from the design": ("code", "standard"),
    "Fix the date format in the latest report": ("code", "standard"),
    "Add AI opponents to the menu": ("code", "standard"),
    "Fix NPCs sliding when physics and multiplayer replication disagree": ("hard-code", "deep"),
    "Write and run tests for the parser": ("test", "standard"),
    "Measure load time and check the numbers": ("test", "standard"),
    "Check the screenshot looks right": ("judge", "deep"),
    "Final check of the trailer video": ("judge", "deep"),
    "Make the button bigger": ("code", "standard"),
    "Delete temp files": ("repeat", "light"),
    "프레임 수치 재기": ("test", "standard"),
    "버튼 색 바꾸기": ("code", "standard"),
    "Code review of the branch": ("judge", "deep"),
    "Add a status bar to the page": ("code", "standard"),
    "Improve loading progress bar": ("code", "standard"),
    "Status of the login fix?": ("repeat", "light"),
    "Bug: ragdoll desync when bots push each other in multiplayer": ("hard-code", "deep"),
    "Test NPC physics": ("test", "standard"),
    "진행 상황 표시줄 추가": ("code", "standard"),
    "로그인 수정 어디까지 했어": ("repeat", "light"),
    "Run the test plan": ("test", "standard"),
    "Translate the menu into five languages": ("routine", "standard"),
    "Collect the build logs": ("repeat", "light"),
    "Make a plan for the migration": ("plan", "deep"),
    "Change nothing, just review the code": ("judge", "deep"),
    "Sort out the failing tests": ("test", "standard"),
    "Write a script that collects logs": ("code", "standard"),
    "저장 기능이 안 돼": ("code", "standard"),
    "Tidy up the downloads folder": ("repeat", "light"),
    "How far along is the trailer?": ("repeat", "light"),
    "저장 기능 설계하고 브리프 쓰기": ("plan", "deep"),
    "로그인 튕김 원인 찾아서 고치기": ("plan", "deep"),
    "고친 코드 커밋 전 검토": ("judge", "deep"),
    "영상에서 제일 좋은 장면 고르기": ("judge", "deep"),
    "설계대로 설정 화면 구현": ("code", "standard"),
    "멀티플레이에서 물리랑 길찾기 꼬인 버그 고치기": ("hard-code", "deep"),
    "파서 테스트 쓰고 돌리기": ("test", "standard"),
    "로그 모으기": ("repeat", "light"),
    "임시 파일 정리": ("repeat", "light"),
    "트레일러 어디까지함": ("repeat", "light"),
}


class Route(unittest.TestCase):
    def test_each_kind_of_job(self):
        for task, (job, tier) in CASES.items():
            with self.subTest(task):
                r = route.route(task)
                self.assertEqual((r["job"], r["tier"]), (job, tier), r["reason"])

    def test_two_failures_move_up_one_tier(self):
        self.assertEqual(route.route("Fix the date format", fails=1)["tier"], "standard")
        self.assertEqual(route.route("Fix the date format", fails=2)["tier"], "deep")
        self.assertEqual(route.route("Fix the date format, it failed twice")["tier"], "deep")
        self.assertEqual(route.route("날짜 표시 고치기, 두 번 실패")["tier"], "deep")

    def test_idle_moves_down_and_stops_at_light(self):
        self.assertEqual(route.route("Review the diff", idle=True)["tier"], "standard")
        self.assertEqual(route.route("Collect logs", idle=True)["tier"], "light")

    def test_author_does_not_judge(self):
        self.assertIn("not the author", route.route("Fix the date format")["verdict_by"])
        self.assertNotIn("verdict_by", route.route("Review the diff"))

    def test_names_fit(self):
        for task in CASES:
            self.assertLessEqual(len(route.make_name(task * 3)), 45)


    def test_effort_and_shift_come_from_models_json(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(route, "CONFIG", os.path.join(d, "models.json")):
            self.assertNotIn("effort", route.route("Fix the date format"))  # old models.json: no effort
            route.set_config(["effort.code=low", "shift=-1"])
            r = route.route("Fix the date format")
            self.assertEqual((r["tier"], r["effort"]), ("light", "low"))
            self.assertEqual(route.route("Collect logs")["tier"], "light")       # stops at light
            self.assertEqual(route.route("Plan the migration")["tier"], "standard")
            route.set_config(["shift=1"])
            self.assertEqual(route.route("Collect logs")["tier"], "standard")
            self.assertEqual(route.route("Plan the migration")["tier"], "deep")  # never up to frontier
            self.assertEqual(route.route("Fix the date format", fails=2)["tier"], "frontier")  # failures still can

    def test_failures_raise_effort_but_only_to_high(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(route, "CONFIG", os.path.join(d, "models.json")):
            route.set_config(["effort.test=low", "effort.code=medium"])
            task = "Write and run tests for the parser"
            self.assertEqual(route.route(task)["effort"], "low")
            once = route.route(task, fails=1)
            self.assertEqual((once["tier"], once["effort"]), ("standard", "medium"))  # model stays
            twice = route.route(task, fails=2)
            self.assertEqual((twice["tier"], twice["effort"]), ("deep", "high"))
            self.assertEqual(route.route(task, fails=6)["effort"], "high")           # never past high on its own
            self.assertEqual(route.route("Fix the date format, it failed twice")["effort"], "high")
            self.assertNotIn("effort", route.route("Collect logs"))                  # none set, no failure: none

    def test_the_users_effort_wins(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(route, "CONFIG", os.path.join(d, "models.json")):
            self.assertEqual(route.route("Fix the date format", effort="max")["effort"], "max")
            self.assertEqual(route.route("Fix the date format", fails=2, effort="low")["effort"], "low")
            route.set_config(["effort.code=xhigh"])                                  # set on purpose: kept
            self.assertEqual(route.route("Fix the date format", fails=1)["effort"], "xhigh")
            with self.assertRaises(SystemExit):
                route.route("Fix the date format", effort="huge")

    def test_set_changes_only_what_it_names(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(route, "CONFIG", os.path.join(d, "models.json")):
            with open(route.CONFIG, "w", encoding="utf-8-sig") as f:  # a BOM, as Windows tools write
                json.dump({"deep": "my-opus", "split_lines": 2000, "prices": {"x": [1, 2, 3]}}, f)
            route.set_config(["code=light", "light=claude-haiku-4-5", "effort.test=high"])
            with open(route.CONFIG, encoding="utf-8") as f:
                data = json.load(f)  # written back without a BOM
            self.assertEqual(data["deep"], "my-opus")
            self.assertEqual(data["split_lines"], 2000)
            self.assertEqual(data["prices"], {"x": [1, 2, 3]})
            self.assertEqual(data["jobs"], {"code": "light"})
            r = route.route("Fix the date format")
            self.assertEqual(r["model"], "claude-haiku-4-5")
            route.set_config(["effort.test=none"])
            self.assertNotIn("effort", route.read_config())

    def test_bad_set_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(route, "CONFIG", os.path.join(d, "models.json")):
            route.set_config(["code=light"])
            before = route.read_config()
            for bad in (["effort.code=extreme"], ["code=tiny"], ["shift=-9"], ["shift=two"], ["colour=red"],
                        ["nokey"], ["deep="], ["code=deep", "effort.nope=low"]):
                with self.assertRaises(SystemExit, msg=bad):
                    route.set_config(bad)
                self.assertEqual(route.read_config(), before, bad)

    def test_show_and_set_from_the_command_line(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(route, "CONFIG", os.path.join(d, "models.json")):
            out = io.StringIO()
            with mock.patch("sys.stdout", out):
                route.main(["--set", "effort.repeat=low", "--show"])
            self.assertIn("| repeat | light | `light` | low |", out.getvalue())

    def test_says_when_it_is_unsure(self):
        for task in ("Look into the thing", "Trailer review and upload", "메뉴 화면 좀", "최종 영상 검토하고 업로드해 줘", "Make a status page"):
            self.assertIn("unsure", route.route(task), task)
        for task in ("Fix the date format", "Please review the diff", "설정 화면 구현", "Find the root cause of the crash"):
            self.assertNotIn("unsure", route.route(task), task)


class Guard(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.dict(os.environ)
        patch.start()
        self.addCleanup(patch.stop)
        os.environ.pop("CLAUDE_CODE_SUBAGENT_MODEL", None)

    def ask(self, tool, **args):
        return guard.check({"tool_name": tool, "tool_input": args})

    def test_stops_only_calls_that_inherit_the_model(self):
        start = "mcp__ccd_session__start_session"
        for tool, args in [("Agent", {"prompt": "x"}), ("Agent", {"prompt": "x", "subagent_type": "Explore"}), (start, {"prompt": "x", "title": "y"})]:
            self.assertTrue(self.ask(tool, **args), (tool, args))
        for tool, args in [("Agent", {"prompt": "x", "model": "haiku"}), ("Agent", {"prompt": "x", "subagent_type": "fork"}),
                           ("Agent", {"prompt": "x", "subagent_type": "my-reviewer"}), (start, {"title": "offer"}), (start, {"proposal_id": "1"}),
                           (start, {"prompt": "x", "context": "fork"}), (start, {"prompt": "x", "target": "cloud"}), ("Bash", {"command": "ls"})]:
            self.assertIsNone(self.ask(tool, **args), (tool, args))

    def test_answer_names_a_model_the_tool_accepts(self):
        why = self.ask("Agent", description="Collect the build logs", prompt="x")["hookSpecificOutput"]
        self.assertEqual(why["permissionDecision"], "deny")
        self.assertIn('"haiku"', why["permissionDecisionReason"])
        why = self.ask("mcp__ccd_session__start_session", title="Fix the date format", prompt="x")["hookSpecificOutput"]
        self.assertIn('"claude-sonnet-5-5"', why["permissionDecisionReason"])

    def test_answer_names_the_effort_when_one_is_set(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(route, "CONFIG", os.path.join(d, "models.json")):
            route.set_config(["effort.repeat=low", "effort.code=medium"])
            why = self.ask("Agent", description="Collect the build logs", prompt="x")["hookSpecificOutput"]
            self.assertIn('and effort "low"', why["permissionDecisionReason"])
            why = self.ask("mcp__ccd_session__start_session", title="Fix the date format", prompt="x")["hookSpecificOutput"]
            self.assertIn('set effort "medium" with set_session_effort', why["permissionDecisionReason"])

    def test_on_and_off_keep_the_other_settings(self):
        mine = {"theme": "dark", "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "mine"}]}]}}
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, CLAUDE_CONFIG_DIR=d), mock.patch("sys.stdout", io.StringIO()):
            path = os.path.join(d, "settings.json")

            def read():
                with open(path, encoding="utf-8") as f:
                    return json.load(f)
            guard.switch(True)  # no settings file yet
            guard.switch(False)
            self.assertEqual(read(), {})
            with open(path, "w", encoding="utf-8") as f:
                json.dump(mine, f)
            guard.switch(True)
            guard.switch(True)
            self.assertEqual(len(read()["hooks"]["PreToolUse"]), 2)
            with open(path + ".before-guard", encoding="utf-8") as f:
                self.assertEqual(json.load(f), mine)
            guard.switch(False)
            self.assertEqual(read(), mine)
            for odd in ({"hooks": None}, {"hooks": {"PreToolUse": None}}):
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(odd, f)
                guard.switch(True)
                self.assertEqual(len(read()["hooks"]["PreToolUse"]), 1)
            for broken in ("{", "[1]"):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(broken)
                with self.assertRaises(SystemExit):
                    guard.switch(True)
                with open(path, encoding="utf-8") as f:
                    self.assertEqual(f.read(), broken)

    def test_hook_command_runs_and_survives_a_deleted_skill(self):
        call = json.dumps({"tool_name": "Agent", "tool_input": {"description": "로그 모으기", "prompt": "x"}}).encode()
        for script, expected in ((guard.__file__, b'"deny"'), ("gone/guard.py", b"")):
            r = subprocess.run([sys.executable, "-c", guard.RUN, script], input=call, capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(expected, r.stdout)
            self.assertTrue(expected or not r.stdout)


class Usage(unittest.TestCase):
    def test_counts_each_message_once_and_prices_it(self):
        def line(mid, model, out):
            return json.dumps({"type": "assistant", "timestamp": "2026-12-01T00:00:00Z", "message": {"id": mid, "model": model, "usage": {
                "input_tokens": 1_000_000, "cache_creation_input_tokens": 1_000_000, "cache_read_input_tokens": 1_000_000, "output_tokens": out,
                "cache_creation": {"ephemeral_1h_input_tokens": 1_000_000}}}}, separators=(",", ":")) + "\n"
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.jsonl"), "w") as f:
                f.write(line("1", "claude-opus-5-5", 5) + line("1", "claude-opus-5-5", 1_000_000) + "broken\n" + line("2", "mystery", 1))
            import datetime
            rows = list(usage.requests(d, datetime.datetime(2026, 11, 1, tzinfo=datetime.timezone.utc)))
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(usage.cost(*rows[0][:2], usage.PRICES), 4 + 8 + 0.20 + 20)
        self.assertIn("no price", usage.report(rows, usage.PRICES, "claude-opus-5-5"))

    def test_bad_prices_in_models_json_are_skipped(self):
        for prices in ("null", "[1]", '{"a": [4, 20], "b": 4, "c": ["1", "2", "3"], "d": [1, 2, 3]}'):
            with mock.patch("builtins.open", mock.mock_open(read_data='{"deep": ["x"], "prices": %s}' % prices)), mock.patch("sys.stderr", io.StringIO()):
                got, deep = usage.load_prices()
            self.assertEqual(deep, "claude-opus-5-5")
            self.assertEqual(set(got) - set(usage.PRICES), {"d"} if "d" in prices else set())

    def test_long_haiku_prompt_costs_more(self):
        small, big = (usage.cost("claude-haiku-5-5", (n, 0, 0, 0, 0), usage.PRICES) for n in (100_000, 200_000))
        self.assertAlmostEqual(big, small * 10)


class LongFiles(unittest.TestCase):
    def test_limit_is_exclusive_and_only_code_counts(self):
        with tempfile.TemporaryDirectory() as d:
            for name, n in {"ok.py": 10, "long.py": 11, "notes.txt": 99}.items():
                with open(os.path.join(d, name), "w") as f:
                    f.write("x\n" * n)
            self.assertEqual(longfiles.main([d, "--limit", "10"]), 1)
            self.assertEqual(longfiles.main([d, "--limit", "11"]), 0)
            self.assertEqual(sorted(longfiles.code_files(d)), ["long.py", "ok.py"])


if __name__ == "__main__":
    unittest.main()
