"""python -m unittest discover tests"""
import os
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "skill", "workspace-2", "scripts")
sys.path.insert(0, SCRIPTS)
import longfiles  # noqa: E402
import route  # noqa: E402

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
