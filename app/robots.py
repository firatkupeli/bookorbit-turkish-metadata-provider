"""RFC 9309 longest-match rules, including query strings and tied Allow rules."""

import re
from urllib.parse import quote, urlsplit
from urllib.robotparser import RobotFileParser


def encoded(value):
    value = quote(value, safe="/%?=&:;,+$!*'()-._~")

    def normalize(match):
        char = chr(int(match[1], 16))
        return char if char.isascii() and (char.isalnum() or char in "-._~") else match[0].upper()

    return re.sub(r"%([0-9a-fA-F]{2})", normalize, value)


class RobotsPolicy(RobotFileParser):
    def parse(self, lines):
        super().parse(lines)
        self.groups = []
        agents, rules = [], []
        has_directive = False
        for line in [*lines, "User-agent: __end__"]:
            key, sep, value = line.split("#", 1)[0].partition(":")
            if not sep:
                continue
            key, value = key.strip().lower(), value.strip()
            if key == "user-agent":
                if has_directive:
                    self.groups.append((agents, rules))
                    agents, rules, has_directive = [], [], False
                agents.append(value.lower())
            elif agents:
                has_directive = True
                if key in ("allow", "disallow") and value:
                    rules.append((encoded(value), key == "allow"))

    def can_fetch(self, useragent, url):
        agent = useragent.lower()
        scored = [
            (max((len(a) for a in names if a != "*" and a in agent), default=0), names, rules)
            for names, rules in self.groups
        ]
        best = max((score for score, _, _ in scored), default=0)
        parsed = urlsplit(url)
        target = encoded((parsed.path or "/") + ("?" + parsed.query if parsed.query else ""))
        matches = []
        for score, names, rules in scored:
            if (best and score != best) or (not best and "*" not in names):
                continue
            for path, allow in rules:
                pattern = re.escape(path).replace(r"\*", ".*")
                pattern = pattern[:-2] + "$" if path.endswith("$") else pattern
                if re.match("^" + pattern, target):
                    matches.append((len(path.replace("*", "").rstrip("$")), allow))
        return max(matches, default=(0, True))[1]
