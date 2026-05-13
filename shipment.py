import sys
import os
import time

# Ensure mecademic_demo_app is in the Python path for standalone execution
app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'mecademic_demo_app'))
if app_path not in sys.path:
    sys.path.insert(0, app_path)
    
from devices.MecaRobot import MecaRobot
from devices import Device
from typing import Dict

def shipment(devices: Dict[str, Device]):
    """Logic for SHIPMENT task."""
    scara:MecaRobot = devices["scara"]
    trail:MecaRobot = devices["meca_trail"]
    dispenser:MecaRobot = devices["meca_dispenser"]

    scara.logger.info("Moving to shipment position...")
    trail.logger.info("Moving to shipment position...")
    dispenser.logger.info("Moving to shipment position...")
    
    scara.api.SetJointVel(40)
    trail.api.SetJointVel(40)
    dispenser.api.SetJointVel(40)

    dispenser.api.GripperClose()
    dispenser.api.Delay(1)

    scara.api.MoveJoints(65, -145, -33, 80)
    trail.api.MoveJoints(0, 30, 60, 0, 0, 0)
    dispenser.api.MoveJoints(0, -60, 60, 0, 30, 0)
    
    scara.logger.info("Robot waiting for completion...")
    trail.logger.info("Robot waiting for completion...")
    dispenser.logger.info("Robot waiting for completion...")

    scara.api.WaitIdle()
    trail.api.WaitIdle()
    dispenser.api.WaitIdle()
    
    scara.logger.info("Moving to shipment position complete.")
    trail.logger.info("Moving to shipment position complete.")
    dispenser.logger.info("Moving to shipment position complete.")
    
    return

if __name__ == '__main__':
    import os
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
