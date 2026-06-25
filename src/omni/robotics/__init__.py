"""OMNI robotics control center.

Submodules:
  command_parser   - NL command → structured MissionPlan (LLM or heuristic)
  mission          - MissionStateMachine (idle→nav→arrive→manipulate→done)
  world            - OccupancyGrid + 2D simulator
  planning/global_planner - A* / D* Lite adapters
  planning/local_planner  - DWA adapter
  planning/tracker        - Move-to-Pose / Pure Pursuit adapters
  kinematics/math_lib     - FK/IK/Jacobian via modern_robotics
  kinematics/dynamics     - Newton-Euler + ComputedTorque
  localization/ekf        - EKF adapter (PythonRobotics)
  ros_bridge      - OMNI_ROS-gated ROS2 publisher/subscriber
  rdt_policy      - OMNI_RDT-gated RDT-1B manipulation policy
  simulator       - 2D grid sim for nav demos (no ROS/GPU)
  executor        - wires mission→planning→(ros|sim) end-to-end
"""
