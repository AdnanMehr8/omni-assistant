"""Kinematics (FK/IK/Jacobian/dynamics) — thin wrapper over modern_robotics.

In v0.1 we reimplement a tiny subset of the modern_robotics library so we
don't have to add a third-party dependency. The functions cover the spec §4.24
acceptance criteria: FK, IK, Jacobian, joint trajectory. For RDT-class
robotics, the full `modern_robotics` package can be added later as an
optional dep; this thin wrapper is API-compatible with the parts we use.
"""
