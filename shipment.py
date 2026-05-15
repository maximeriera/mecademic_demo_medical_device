import sys
import os

# Ensure mecademic_demo_app is in the Python path for standalone execution
app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'mecademic_demo_app'))
if app_path not in sys.path:
    sys.path.insert(0, app_path)
    
from devices.MecaRobot import MecaRobot
from devices import Device
from typing import Dict

def shipment(devices: Dict[str, Device]) -> None:
    """Logic for SHIPMENT task."""
    # Required device keys from config.
    scara: MecaRobot = devices["scara"]
    tray: MecaRobot = devices["meca_tray"]
    dispenser: MecaRobot = devices["meca_dispenser"]
    robots = [scara, tray, dispenser]

    for robot in robots:
        robot.logger.info("Moving to shipment position...")
    
    for robot in robots:
        robot.api.SetJointVel(40)

    # Ensure dispenser starts from a known gripper state before moving.
    dispenser.api.GripperClose()
    dispenser.api.Delay(1)

    # Move each robot to its validated shipment pose.
    scara.api.MoveJoints(65, -145, -33, 80)
    tray.api.MoveJoints(0, 30, 60, 0, 0, 0)
    dispenser.api.MoveJoints(0, -60, 60, 0, 30, 0)
    
    for robot in robots:
        robot.logger.info("Robot waiting for completion...")

    # Block until all commanded motions are complete.
    for robot in robots:
        robot.api.WaitIdle()
    
    for robot in robots:
        robot.logger.info("Moving to shipment position complete.")

if __name__ == '__main__':
    import logging
    from core.ApplicationController import ApplicationController

    logging.basicConfig(level=logging.INFO)
    print("Running standalone test for shipment...")

    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(script_dir, "config.yaml")

    # Load actual device configurations
    app_ctrl = ApplicationController(config_path=config_path)

    try:
        # Optional: uncomment to actually communicate with hardware
        app_ctrl.initialize()

        shipment(app_ctrl.devices)
    finally:
        app_ctrl.shutdown()

    print("Test completed successfully.")
