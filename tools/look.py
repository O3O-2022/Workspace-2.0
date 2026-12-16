"""One look for every README picture: the icon, the colours and the fonts. Nothing else is allowed to add a colour."""

FONT = "-apple-system,'Segoe UI','Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR',sans-serif"
MONO = "Consolas,Menlo,'DejaVu Sans Mono',monospace"

# page: what the picture sits on. The three colours always mean the three models.
THEMES = {
    "light": dict(page="#ffffff", ink="#1f2328", soft="#59636e", line="#d1d9e0", opus="#d9480f", sonnet="#0a7c74", haiku="#3b5bdb"),
    "dark": dict(page="#0d1117", ink="#f0f6fc", soft="#9da7b3", line="#3d444d", opus="#ff8a4c", sonnet="#3fc7ba", haiku="#8da2fb"),
}

# The icon on a 100 x 100 grid: a W whose three tips are the three models.
TIPS = {"opus": (19, 29), "sonnet": (50, 29), "haiku": (81, 29)}
W = [(19, 29), (34.5, 73), (50, 29), (65.5, 73), (81, 29)]
STROKE, DOT = 9, 10.5
