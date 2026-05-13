import random
import sys
import os

# Ensure mecademic_demo_app is in the Python path for standalone execution
app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'mecademic_demo_app'))
if app_path not in sys.path:
    sys.path.insert(0, app_path)

from devices import Device
from devices.MecaRobot import MecaRobot
from devices.AsyrilEyePlus import AsyrilEyePlus
from typing import Dict
from core.ProductionContext import ProductionContext
import time
from threading import Thread

JOINT_VEL = 15
CARTLIN_VEL = 100
CARTANG_VEL = 45

PARTS_PER_tray = [5, 6, 9, 10]
# PARTS_PER_tray = range(16)
trayS_OFFSET = 20

def prod_cycle(devices: Dict[str, Device], context: ProductionContext = None):
    
    scara:MecaRobot = devices["scara"]
    tray:MecaRobot = devices["meca_tray"]
    dispenser:MecaRobot = devices["meca_dispenser"]
    asyril:AsyrilEyePlus = devices["asyril_1"]
    
    scara_tray = None
    scara_capture = None
    
    if not scara_tray:
        def scara_tray(tray_id:int, scara:MecaRobot, asyril:AsyrilEyePlus, context: ProductionContext = context) -> None:
            try:
                asyril.logger.info("force taking image for pick")
                asyril.api.force_take_image()
                for i in PARTS_PER_tray:
                    # asyril.force_take_image()
                    asyril.logger.info("getting part pose for pick")
                    pose = asyril.api.get_part()
                    asyril.logger.info(f"pose response: {pose}")
                    if pose['resp'] == 200:
                        # print(f"Part detected at position X: {pose['x']}, Y: {pose['y']}")
                        context.set_variable("pick_position_x", pose['x'], force=True)
                        context.set_variable("pick_position_y", pose['y'], force=True)
                        scara.api.SetVariable(name='PickPose.x', value=pose['x'])
                        scara.api.SetVariable(name='PickPose.y', value=pose['y'])
                    else:
                        asyril.logger.warning("Failed to get part pose (timeout)")
                        scara.logger.warning("Failed to get part pose (timeout) - skiping pick")

                    pose_x = (i // 4) * trayS_OFFSET
                    pose_y = (i % 4) * trayS_OFFSET

                    scara.logger.info(f"Setting place pose for part {i} to X: {pose_x}, Y: {pose_y}")
                    scara.api.SetVariable(name='PlacePose.x', value=pose_x)
                    scara.api.SetVariable(name='PlacePose.y', value=pose_y)

                    scara.logger.info(f"waiting for scara to be IDLE (no timeout) before starting pick_place_{tray_id} program")
                    scara.api.WaitIdle()
                    scara.logger.info(f"scara IDLE")
                    # scara.StartProgram('pick')

                    # scara.WaitIdle()
                    # scara.StartProgram('place' + str(tray_id))

                    scara.logger.info(f"starting pick_place_{tray_id} program")
                    scara.api.ExpectExternalCheckpoint(1)
                    scara.api.StartProgram(f'pick_place_{tray_id}')
                    scara.logger.info(f"waiting for scara checkpoint (no timeout)")
                    scara.api.WaitForAnyCheckpoint()

                scara.logger.info(f"waiting for IDLE (no timeout)")
                scara.api.WaitIdle()
                scara.logger.info(f"scara IDLE")
            except Exception as e:
                scara.logger.error(f"Exception while handling scara vision pick: {e}")
                asyril.logger.error(f"Exception while handling scara vision pick: {e}")

    if not scara_capture:
        def scara_capture(scara:MecaRobot) -> None:
            scara.logger.info("Capturing image with scara IO")
            data = scara.api.GetRtOutputState().data
            data[4] = 1
            scara.api.SetOutputState_Immediate(1, *data[:])
            time.sleep(0.1)
            data = scara.api.GetRtOutputState().data
            data[4] = 0
            scara.api.SetOutputState_Immediate(1, *data[:])
            time.sleep(0.1)
    
    scara.logger.info("Waiting IDLE (no timeout)")
    scara.api.WaitIdle()
    scara.logger.info("Idle")
    tray.logger.info("Waiting IDLE (no timeout)")
    tray.api.WaitIdle()
    tray.logger.info("Idle")
    
    tray.api.ExpectExternalCheckpoint(11)
    tray_id = context.get_variable("tray_id", 0)%2 if context else 1
    tray.api.StartProgram(f"pick{tray_id}")
    tray.api.StartProgram("place_exchange")
    tray.logger.info("Waiting for any checkpoint (no timeout)")
    tray.api.WaitForAnyCheckpoint()
    tray.logger.info("Checkpoint reached, waiting for IDLE (no timeout)")
    tray.logger.info("Waiting IDLE (no timeout)")
    tray.api.WaitIdle()
    tray.logger.info("Idle")

    vision_pick_thread = Thread(target=scara_tray, args=(tray_id, scara, asyril))
    vision_pick_thread.start()
    
    tray.logger.info("Waiting IDLE (no timeout)")
    tray.api.WaitIdle()
    tray.logger.info("Idle")
    dispenser.logger.info("Waiting IDLE (no timeout)")
    dispenser.api.WaitIdle()
    dispenser.logger.info("Idle")
    
    dispenser.api.GripperClose()
    tray.api.Delay(0.5)
    tray.api.GripperOpen()
    tray.api.Delay(1)
    dispenser.api.Delay(1)
    
    tray.api.ExpectExternalCheckpoint(1)
    tray.logger.info("Starting change program")
    tray.api.StartProgram("change")
    dispenser.logger.info("Starting dispense program")
    dispenser.api.StartProgram("Dispense")
    
    tray.api.ExpectExternalCheckpoint(1)
    tray.api.ExpectExternalCheckpoint(2)
    tray.api.ExpectExternalCheckpoint(3)
    tray.api.ExpectExternalCheckpoint(4)
    tray.api.ExpectExternalCheckpoint(5)
    tray.api.ExpectExternalCheckpoint(6)
    tray.logger.info("Starting scan program")
    tray.api.StartProgram("scan")
    
    tray.logger.info("Waiting for any checkpoint (no timeout)")
    tray.api.WaitForAnyCheckpoint()
    tray.logger.info("Checkpoint reached")
    scara_capture(scara)
    tray.logger.info("Waiting for any checkpoint (no timeout)")
    tray.api.WaitForAnyCheckpoint()
    tray.logger.info("Checkpoint reached")
    scara_capture(scara)
    tray.logger.info("Waiting for any checkpoint (no timeout)")
    tray.api.WaitForAnyCheckpoint()
    tray.logger.info("Checkpoint reached")
    scara_capture(scara)
    tray.logger.info("Waiting for any checkpoint (no timeout)")
    tray.api.WaitForAnyCheckpoint()
    tray.logger.info("Checkpoint reached")
    scara_capture(scara)
    tray.logger.info("Waiting for any checkpoint (no timeout)")
    tray.api.WaitForAnyCheckpoint()
    tray.logger.info("Checkpoint reached")
    scara_capture(scara)
    tray.logger.info("Waiting for any checkpoint (no timeout)")
    tray.api.WaitForAnyCheckpoint()
    tray.logger.info("Checkpoint reached")
    scara_capture(scara)
    inspection_result = random.choice(["OK", "NOK"])
    context.set_variable("inspection_result", inspection_result, force=True)
    # 
    vision_pick_thread.join()
    scara.logger.info("Waiting for scara to be IDLE (no timeout)")
    scara.api.WaitIdle()

    # tray.api.StartProgram(f"pick{index}")
    # tray.api.StartProgram("dump")
    # tray.api.StartProgram(f"drop{index}")
    #
    # tray.api.WaitIdle()

    tray.logger.info("Starting pick and place programs")
    tray.api.StartProgram("dump")
    tray.api.StartProgram(f"drop{tray_id}")
    
    context.set_variable("tray_id", tray_id + 1, force=True)

    if context:
        part_count = context.get_variable("part_count", 0)
        context.set_variable("part_count", part_count + 1, force=True)
    return

if __name__ == '__main__':
    import os
    from core.ApplicationController import ApplicationController

    print("Running standalone test for prod_cycle...")
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(script_dir, "config.yaml")
    context_path = os.path.join(script_dir, "production_context.yaml")

    # 1. Initialize ApplicationController to parse real configs and create device objects
    app_ctrl = ApplicationController(
        config_path=config_path,
        production_context_path=context_path
    )

    try:
        # Optional: uncomment to actually communicate with hardware
        app_ctrl.initialize()

        # Execute the cycle using the loaded devices and production context
        prod_cycle(app_ctrl.devices, context=app_ctrl.production_context)
        
    finally:
        # Ensure to cleanly shut down any background thread created by the controller
        app_ctrl.shutdown()

    print("prod_cycle executed successfully.")

