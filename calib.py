import sys
import os

# Ensure mecademic_demo_app is in the Python path for standalone execution
app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'mecademic_demo_app'))
if app_path not in sys.path:
    sys.path.insert(0, app_path)

from devices import Device
from devices import MecaRobot, AsyrilEyePlus
from typing import Dict

def calib(devices: Dict[str, Device]) -> None:
    """Run the 4-point camera-to-robot calibration routine."""
    calib_poses_x = [180, 180, 125, 125]
    calib_poses_y = [-90, 55, -90, 55]
    
    # Required device keys from config.
    scara: MecaRobot = devices["scara"]
    asyril: AsyrilEyePlus = devices["asyril_1"]

    # Enter calibration mode from a known production state.
    asyril.api.stop_production()
    asyril.api.start_calibration()

    if not asyril.api._in_calib:
        raise Exception("Failed to start calibration")

    scara.api.StartProgram("calib_pick_part")
    scara.api.WaitIdle()

    # For each pose: place part, capture image, then pick again for next pose.
    for i, (pose_x, pose_y) in enumerate(zip(calib_poses_x, calib_poses_y)):
        scara.api.SetVariable("CalibPoses.x", pose_x)
        scara.api.SetVariable("CalibPoses.y", pose_y)
        asyril.api.set_calibration_pose(pose_x, pose_y)
        scara.api.StartProgram("calib_place")
        scara.api.WaitIdle()
        asyril.api.take_calibration_image()
        if i < len(calib_poses_x) - 1:
            scara.api.StartProgram("calib_pick")
            scara.api.WaitIdle()

    asyril.api.calibrate()
    asyril.api.start_production()
    return

if __name__ == '__main__':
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
