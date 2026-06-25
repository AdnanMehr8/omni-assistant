"""`omni robot` — robotics control center.

  omni robot parse  "go to the kitchen and find the red cup"
  omni robot run    "..." --sim
  omni robot plan   --from 0,0 --to 10,10 --algo astar
  omni robot fk     --arm two_link --joints 0.1,0.2
  omni robot ik     --arm two_link --target 0.5,0.5,0
  omni robot ros-check      # prints "ROS disabled" or "ROS found: ..."
  omni robot rdt-check      # prints "RDT disabled" or "RDT loaded: ..."
"""
from __future__ import annotations

import typer
from rich.console import Console

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.command("parse")
def parse_cmd(text: str = typer.Argument(..., help="Natural-language command")) -> None:
    from omni.robotics.command_parser import CommandParser
    plan = CommandParser().parse(text)
    console.print(plan.model_dump_json(indent=2))


@app.command("run")
def run_cmd(
    text: str = typer.Argument(..., help="Natural-language mission command"),
    sim: bool = typer.Option(True, "--sim", help="Use 2D simulator (default)"),
) -> None:
    from omni.robotics.executor import run_mission
    log = run_mission(text, sim=sim)
    for line in log:
        console.print(line)


@app.command("plan")
def plan_cmd(
    frm: str   = typer.Option(..., "--from", help="start as x,y"),
    to:  str   = typer.Option(..., "--to",   help="goal as x,y"),
    algo: str  = typer.Option("astar", "--algo", help="astar or dstar_lite"),
) -> None:
    from omni.robotics.world import plan_path
    sx, sy = map(float, frm.split(","))
    gx, gy = map(float, to.split(","))
    path = plan_path(algo, (sx, sy), (gx, gy))
    console.print(f"path ({len(path)} steps): {path[:10]}{' …' if len(path) > 10 else ''}")


@app.command("fk")
def fk_cmd(
    arm:    str = typer.Option("two_link", "--arm", help="arm model name"),
    joints: str = typer.Option("0,0", "--joints", help="comma-separated joint angles"),
) -> None:
    from omni.robotics.kinematics.math_lib import MathLib
    thetalist = [float(x) for x in joints.split(",")]
    M = MathLib(arm)
    T = M.fk(thetalist)
    console.print(f"FK({arm}, joints={thetalist}):\n{T}")


@app.command("ik")
def ik_cmd(
    arm:    str = typer.Option("two_link", "--arm"),
    target: str = typer.Option(..., "--target", help="x,y,z for end-effector position"),
) -> None:
    from omni.robotics.kinematics.math_lib import MathLib
    M = MathLib(arm)
    x, y, z = map(float, target.split(","))
    T_goal = M.translation_target(x, y, z)
    sol, ok = M.ik(T_goal, thetalist0=[0.1, 0.1])
    console.print(f"IK success={ok}: {sol}")


@app.command("ros-check")
def ros_check_cmd() -> None:
    from omni.robotics.ros_bridge import status as ros_status
    console.print(ros_status())


@app.command("rdt-check")
def rdt_check_cmd() -> None:
    from omni.robotics.rdt_policy import status as rdt_status
    console.print(rdt_status())
