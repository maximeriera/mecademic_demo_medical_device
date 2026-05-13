import sys
import os
import time

# Ensure mecademic_demo_app is in the Python path for standalone execution
app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'mecademic_demo_app'))
if app_path not in sys.path:
    sys.path.insert(0, app_path)

from devices import Device
from devices import MecaRobot, AsyrilEyePlus
from typing import Dict

def calib(devices: Dict[str, Device]):
    CalibPoses_x = [180, 180, 125, 125]
    CalibPoses_y =[-90, 55, -90, 55]
    
    scara:MecaRobot = devices["scara"]
    asyril:AsyrilEyePlus = devices["asyril_1"]

    asyril.api.stop_production()
    asyril.api.start_calibration()

    if not asyril.api._in_calib:
        raise Exception("Failed to start calibration")

    scara.api.StartProgram("calib_pick_part")
    scara.api.WaitIdle()

    for i in range(4):
        scara.api.SetVariable("CalibPoses.x", CalibPoses_x[i])
        scara.api.SetVariable("CalibPoses.y", CalibPoses_y[i])
        asyril.api.set_calibration_pose(CalibPoses_x[i], CalibPoses_y[i])
        scara.api.StartProgram("calib_place")
        scara.api.WaitIdle()
        asyril.api.take_calibration_image()
        if i < 3:
            scara.api.StartProgram("calib_pick")
            scara.api.WaitIdle()

    asyril.api.calibrate()

    asyril.api.start_production()
    return

if __name__ == '__main__':
    import os
    import logging
    from core.ApplicationController import ApplicationController

    logging.basicConfig(level=logging.INFO)
    print("Running standalone test for calib...")

    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(script_dir, "config.yaml")

    # Load actual device configurations
    app_ctrl = ApplicationController(config_path=config_path)

    try:
        # Optional: uncomment to actually communicate with hardware
        app_ctrl.initialize()

        calib(app_ctrl.devices)
    finally:
        app_ctrl.shutdown()

    print("Test completed successfully.")
