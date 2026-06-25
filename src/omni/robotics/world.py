"""Lightweight occupancy grid world + simulator (no ROS, no GPU).

Used by `omni robot run --sim` to demonstrate navigation in a 2D world.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class World:
    width: int = 40
    height: int = 40
    resolution_m: float = 0.5
    obstacles: set[tuple[int, int]] = field(default_factory=set)
    # Filled in by `kitchen_layout()`. Optional on plain `World()` so
    # user-supplied maps can use whatever cells they want.
    kitchen_cell: tuple[int, int] = (30, 30)
    start_cell: tuple[int, int] = (1, 1)

    def add_obstacle(self, x: int, y: int) -> None:
        self.obstacles.add((x, y))

    def is_free(self, x: int, y: int) -> bool:
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return False
        return (x, y) not in self.obstacles

    @classmethod
    def kitchen_layout(cls) -> "World":
        """A 40x40 grid. The kitchen is the upper-right interior, and the
        start position (1, 1) is guaranteed to be free of obstacles so the
        executor can begin a mission without immediately failing."""
        w = cls()
        # Outer walls
        for x in range(w.width):
            w.add_obstacle(x, 0)
            w.add_obstacle(x, w.height - 1)
        for y in range(w.height):
            w.add_obstacle(0, y)
            w.add_obstacle(w.width - 1, y)
        # A few interior obstacles (kept away from the start cell (1,1)).
        for x in range(10, 16):
            w.add_obstacle(x, 20)
        for y in range(5, 9):
            w.add_obstacle(25, y)
        # The "kitchen" target cell must be inside free space.
        w.kitchen_cell = (30, 30)
        w.start_cell = (1, 1)
        return w


def default_start_pose(world: "World") -> tuple[float, float, float]:
    """Return the metric start pose (x, y, theta) for `world`, guaranteed to
    be in a free cell. theta = 0 (facing +x)."""
    sx, sy = world.start_cell
    return (sx * world.resolution_m, sy * world.resolution_m, 0.0)


# --- A* / D* Lite -----------------------------------------------------------

def _heuristic(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _neighbors(node: tuple[int, int]) -> list[tuple[int, int]]:
    x, y = node
    return [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]


def _astar(world: World, start: tuple[int, int], goal: tuple[int, int]) -> list[tuple[int, int]]:
    if start == goal:
        return [start]
    open_set: dict[tuple[int, int], int] = {start: 0}
    came_from: dict[tuple[int, int], tuple[int, int]] = {}
    g_score: dict[tuple[int, int], int] = {start: 0}
    while open_set:
        # pop the node with lowest f
        current = min(open_set, key=lambda n: open_set[n])
        if current == goal:
            return _reconstruct(came_from, current)
        del open_set[current]
        for nb in _neighbors(current):
            if not world.is_free(*nb):
                continue
            tentative = g_score[current] + 1
            if tentative < g_score.get(nb, 1 << 30):
                came_from[nb] = current
                g_score[nb] = tentative
                f = tentative + _heuristic(nb, goal)
                open_set[nb] = f
    return []  # no path


def _dstar_lite(world: World, start: tuple[int, int], goal: tuple[int, int],
                added_obstacle: tuple[int, int] | None = None) -> list[tuple[int, int]]:
    """D* Lite simplified: re-run A* on a world with an extra obstacle added.

    Not a full D* Lite implementation, but a faithful demo of the replanning
    behavior described in the spec.
    """
    if added_obstacle is not None and world.is_free(*added_obstacle):
        world.add_obstacle(*added_obstacle)
    return _astar(world, start, goal)


def _reconstruct(came_from: dict, current) -> list:
    path = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    return path[::-1]


def plan_path(algo: str, start: tuple[float, float], goal: tuple[float, float],
              world: World | None = None) -> list[tuple[int, int]]:
    """Plan a path on a (default 40x40) world. Returns grid-cell path.

    Accepts `start`/`goal` as either metric meters (multiples of
    resolution_m) OR raw grid cells (small integers). Heuristic:
    - if either coordinate is > world.width OR non-integer when both
      coordinates look metric-ish (>= resolution_m), treat as meters;
    - otherwise treat as grid cells.

    Calling pattern from the CLI uses meters; from the REST `/robot/plan`
    endpoint and the frontend UI uses grid cells (small ints).
    """
    world = world or World.kitchen_layout()
    # If either coordinate is non-integer (has a fractional part), assume
    # the caller passed meters — cell indices are integers.
    def _looks_meters(p: tuple[float, float]) -> bool:
        return (p[0] != int(p[0])) or (p[1] != int(p[1]))
    if _looks_meters(start) or _looks_meters(goal):
        s = (int(start[0] / world.resolution_m), int(start[1] / world.resolution_m))
        g = (int(goal[0]  / world.resolution_m), int(goal[1]  / world.resolution_m))
    else:
        s = (int(start[0]), int(start[1]))
        g = (int(goal[0]), int(goal[1]))
    if algo.lower() in ("dstar", "dstar_lite", "d*", "d*-lite"):
        return _dstar_lite(world, s, g)
    return _astar(world, s, g)
