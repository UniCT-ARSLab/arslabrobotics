#!/usr/bin/env python3

import copy
import numpy as np
import arslabrobotics as ar


# --------------------------------------------------
# Landmark EKF
# --------------------------------------------------

class Landmark:

    def __init__(self):
        self.initialized = False
        self.mu = np.zeros(2)
        self.P = np.eye(2)


# --------------------------------------------------
# Particle
# --------------------------------------------------

class Particle:

    def __init__(self, num_landmarks):
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0
        self.weight = 1.0
        self.landmarks = [ Landmark() for _ in range(num_landmarks) ]


# --------------------------------------------------
# FastSLAM
# --------------------------------------------------

class FastSLAM:

    def __init__(self, num_particles, num_landmarks):
        self.num_particles = num_particles
        self.particles = [ Particle(num_landmarks) for _ in range(num_particles) ]

    def predict(self, v, omega, dt, motion_noise):
        sigma_v = motion_noise[0]
        sigma_w = motion_noise[1]

        for p in self.particles:
            v_hat = v + np.random.normal(0, sigma_v)
            w_hat = omega + np.random.normal(0, sigma_w)
            p.x += v_hat * dt * np.cos(p.theta)
            p.y += v_hat * dt * np.sin(p.theta)
            p.theta += w_hat * dt
            p.theta = ar.utils.normalize_angle(p.theta)
            #print(p.x, p.y, p.theta)

    def update(self, observations, R):
        for p in self.particles:
            particle_weight = 1.0
            for lm_id, rng, bearing in observations:
                lm = p.landmarks[lm_id]
                # Landmark never seen
                if not lm.initialized:
                    lx = p.x + rng * np.cos(p.theta + bearing)
                    ly = p.y + rng * np.sin(p.theta + bearing)
                    lm.mu = np.array([lx, ly])
                    lm.P = np.eye(2)
                    lm.initialized = True
                    continue

                # Landmark known
                dx = lm.mu[0] - p.x
                dy = lm.mu[1] - p.y
                q = dx * dx + dy * dy
                if q < 1e-9:
                    continue

                r_pred = np.sqrt(q)
                b_pred = ar.utils.normalize_angle( np.arctan2(dy, dx) - p.theta )

                #
                # Jacobian
                #
                H = np.array([ [ dx / r_pred, dy / r_pred ],
                               [ -dy / q, dx / q ] ])
                z = np.array([ rng, bearing ])
                zhat = np.array([ r_pred, b_pred ])

                # error
                error = z - zhat
                error[1] = ar.utils.normalize_angle(arror[1])

                #
                # EKF update
                #
                S = H @ lm.P @ H.T + R
                K = lm.P @ H.T @ np.linalg.inv(S)

                lm.mu = lm.mu + K @ error
                lm.P = ( np.eye(2) - K @ H) @ lm.P

                #
                # likelihood
                #
                detS = np.linalg.det(S)
                invS = np.linalg.inv(S)
                exponent = ( -0.5 * error.T @ invS @ error )
                likelihood = np.exp(exponent) / np.sqrt( (2 * np.pi) ** 2 * detS)
                particle_weight *= likelihood + 1e-12

            p.weight *= particle_weight

    # ----------------------------------------------

    def normalize_weights(self):
        weights = np.array([ p.weight for p in self.particles ])
        total = np.sum(weights)
        if total < 1e-12:
            for p in self.particles:
                p.weight = 1.0 / self.num_particles
            return

        for p in self.particles:
            p.weight /= total

    # ----------------------------------------------

    def resample(self):
        self.normalize_weights()
        weights = np.array( [p.weight for p in self.particles] )
        indices = np.random.choice( len(self.particles),
                                    size = len(self.particles),
                                    p = weights )
        new_particles = []
        for idx in indices:
            p = copy.deepcopy( self.particles[idx] )
            p.weight = 1.0 / self.num_particles
            new_particles.append(p)

        self.particles = new_particles

    # ----------------------------------------------

    def estimate(self):
        self.normalize_weights()
        weights = np.array([ p.weight for p in self.particles ])

        x = np.average( [p.x for p in self.particles],
                        weights=weights )
        y = np.average( [p.y for p in self.particles],
                        weights=weights )

        theta = np.average( [p.theta for p in self.particles],
                            weights=weights )

        return x, y, theta


if __name__ == "__main__":
    from lidar_utils import *
    from cart_model import *
    import time

    np.random.seed(1)

    landmarks = np.array([ [-2.0, 0.0],
                           [0.0, 2.5],
                           [1.0, -1.5] ])
    slam = FastSLAM(num_particles=100, num_landmarks=len(landmarks))
    R = np.diag([ 0.20 ** 2, np.radians(3) ** 2 ])

    m = CartModel()
    m.set_pos_target(2.0,2.0)

    t = ar.utils.Time()
    t.start()

    while True:
        dist = m.get_lidar()
        pose = m.get_pose_rt()
        (v, omega) = m.get_vw()
        if (dist is None)or(pose is None)or(len(dist) == 0):
            time.sleep(0.01)
            continue

        dt = t.elapsed()
        #print(dt)
        slam.predict(v, omega, dt,
                     motion_noise=[ 0.02, 0.01 ])

        # add measurement noise to (X,Y)
        #pose[0,2] += np.random.normal(scale = 0.01)
        #pose[1,2] += np.random.normal(scale = 0.01)

        landmark_observations = []
        size = len(dist)
        step = np.radians(360/size)
        for i in range(size):
            d = dist[i]
            if d >= 0:
                d = d + 0.05 # landmark cylinder radius
                alpha = step * i - np.pi
                xp = d * np.cos(alpha)
                yp = d * np.sin(alpha)
                global_point = (pose[:2, :2] @ [ [xp], [yp] ] ).T + pose[:2, 2]
                for lm_id in range(3):
                    lm = landmarks[lm_id]
                    if np.linalg.norm(lm - global_point) < 0.1:
                        #print(f"Landmark {lm_id}, Expected {lm}, Got {global_point}")
                        landmark_observations.append( (lm_id, d, alpha) )

            #print(landmark_observations)
        slam.update(landmark_observations, R)
        slam.resample()
        est = slam.estimate()

        p = pose[:2,2].tolist()
        print(f"ODO=({p[0]:.2f},{p[1]:.2f}), EST=({est[0]:.2f},{est[1]:.2f})")

    """
    gt_x = 0.0
    gt_y = 0.0
    gt_theta = 0.0

    dt = 0.1

    for step in range(100):
        v = 0.20
        omega = 0.05
        #
        # Ground truth
        #
        gt_x += v * dt * np.cos(gt_theta)
        gt_y += v * dt * np.sin(gt_theta)
        gt_theta += omega * dt

        #
        # Prediction
        #
        slam.predict(v, omega, dt,
                     motion_noise=[ 0.02, 0.01 ])

        #
        # Observations
        #
        observations = []
        for lm_id, lm in enumerate(landmarks):
            dx = lm[0] - gt_x
            dy = lm[1] - gt_y
            rng = np.sqrt( dx * dx + dy * dy )
            bearing = np.arctan2(dy, dx) - gt_theta
            bearing = ar.utils.normalize_angle(bearing)

            rng += np.random.normal(0, 0.05)
            bearing += np.random.normal(0,np.radians(1))

            observations.append( (lm_id,rng,bearing) )

        slam.update(observations, R)
        slam.resample()
        est = slam.estimate()

        print(f"{step:03d} "
              f"GT=({gt_x:.2f},{gt_y:.2f}) "
              f"EST=({est[0]:.2f},{est[1]:.2f})")
    """

