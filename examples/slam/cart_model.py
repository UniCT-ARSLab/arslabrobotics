#
# cart model for simulation with godot
#
# TO BE USED WITH godot/TwoDimensionObstacles
#

import arslabrobotics as ar
import threading
import sys
import math
import time
import struct
import copy
import numpy as np

class CartModel:

    def __init__(self, plotting = False):
        self.dds = ar.dds.DDS()
        self.dds.start()
        #dds.subscribe(['tick'])
        self.WB = 0.3
        self.polar_ctrl = ar.control.Polar2DController(10.0,
                                                       5.0,
                                                       2.0,
                                                       math.radians(180)) # 180 deg/s

        self.pos_target = [0, 0]
        self.v = 0
        self.w = 0
        self.pose = None
        self.lidar = None
        self.lidar_mutex = threading.Lock()

        self.dds.subscribe(['X','Y','Theta', 'V', 'W', 'LIDAR'])

        self.t = threading.Thread(target = self.run)
        self.t.daemon = True
        self.t.start()

    def set_pos_target(self, X, Y):
        self.pos_target = [X, Y]

    def get_lidar(self):
        try:
            self.lidar_mutex.acquire()
            if self.lidar is None:
                return None
            else:
                return copy.copy(self.lidar)
        finally:
            self.lidar = None
            self.lidar_mutex.release()

    def get_pose(self):
        return self.pose

    def get_pose_rt(self):
        if self.pose is None:
            return None
        p = self.pose
        ct = np.cos(self.pose[2])
        st = np.sin(self.pose[2])
        rt = np.array( [ [ ct, -st, self.pose[0]],
                         [ st, ct, self.pose[1]],
                         [ 0, 0, 1] ])
        return rt

    def get_vw(self):
        return self.v, self.w

    def run(self):
        t = ar.utils.Time()
        t.start()
        self.running = True
        while self.running:
            #dds.wait('tick')
            t.sleep(0.05)
            delta_t = t.elapsed()

            x = self.dds.read('X')
            y = self.dds.read('Y')
            theta = self.dds.read('Theta')
            self.v = self.dds.read('V')
            self.w = self.dds.read('W')
            if (x is None)or(y is None)or(theta is None):
                continue
            self.pose = (x, y, theta)
            #print(pose)
            # polar control
            (v, w) = self.polar_ctrl.evaluate(delta_t,
                                              self.pos_target[0], self.pos_target[1],
                                              self.pose)

            vl = v - w / self.WB
            vr = v + w / self.WB
            self.dds.publish('VL', vl, ar.dds.DDS_TYPE_FLOAT)
            self.dds.publish('VR', vr, ar.dds.DDS_TYPE_FLOAT)

            if self.dds.is_new('LIDAR'):
                lidar_data = self.dds.read('LIDAR')
                if lidar_data is not None:
                    num_floats = len(lidar_data) // 4
                    self.lidar_mutex.acquire()
                    self.lidar = struct.unpack(f"<{num_floats}f", lidar_data)
                    self.lidar_mutex.release()

        self.dds.stop()



if __name__ == "__main__":
    m = CartModel(plotting = True)
    #m.set_wheel_targets(1.2,1.2)
    m.set_pos_target(1.0,1.2)
    while True:
        time.sleep(100)
